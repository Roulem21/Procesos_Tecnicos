import copy
import io
import os
import unicodedata

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from docx import Document
from openpyxl import Workbook, load_workbook

from aplicaciones.adquisiciones.models import RecepcionMaterial
from .forms import CatalogacionForm, ClasificacionForm
from .models import Proceso

TIPOS_TESIS_Q = (
    Q(material__tipo_material__nombre__icontains='tesis digital') |
    Q(material__tipo_material__nombre__icontains='trabajo académico digital') |
    Q(material__tipo_material__nombre__icontains='trabajo de investigación digital') |
    Q(material__tipo_material__nombre__icontains='trabajo de suficiencia profesional digital')
)

UBICACIONES_RFID_MAP = {
    'primer piso': '00001',
    'primer piso abierta': '00001',
    'primer piso estanteria abierta': '00001',
    'planta baja abierta': '00002',
    'planta baja estanteria abierta': '00002',
}

CAMPOS_ETIQUETA = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I']


def _normalizar_texto(valor):
    if not valor:
        return ''
    texto = unicodedata.normalize('NFKD', str(valor))
    texto = ''.join(ch for ch in texto if not unicodedata.combining(ch))
    return ' '.join(texto.lower().strip().split())


def _nombre_corto_coleccion(proceso):
    coleccion = getattr(proceso, 'coleccion', None) if proceso else None
    if not coleccion:
        return ''
    corto = (getattr(coleccion, 'nombre_etiqueta', None) or '').strip()
    return corto or (coleccion.nombre or '').strip()


def _formatear_autor(autor):
    if not autor or getattr(autor, 'pk', None) is None:
        return ''
    apellidos = (getattr(autor, 'apellidos', None) or '').strip()
    nombres = (getattr(autor, 'nombres', None) or '').strip()
    tipo = getattr(autor, 'tipo_autor', None)
    if tipo == 'PER' and nombres:
        return f'{apellidos}, {nombres}' if apellidos else nombres
    return apellidos or nombres


def _obtener_autores_texto(material, separador=' ; '):
    if not material or not hasattr(material, 'autores'):
        return ''
    autores = [
        _formatear_autor(a)
        for a in material.autores.all()
        if a and getattr(a, 'pk', None) is not None
    ]
    return separador.join(nombre for nombre in autores if nombre)


def _es_elegible_rfid(proceso):
    if not proceso or not proceso.ubicacion:
        return False, None
    clave = _normalizar_texto(proceso.ubicacion.nombre)
    codigo = UBICACIONES_RFID_MAP.get(clave)
    return bool(codigo), codigo


def _desglosar_codigo(proceso):
    if not proceso:
        return {k: '' for k in CAMPOS_ETIQUETA}
    base = (proceso.codigo_drive or '').strip()
    if not base:
        base = ' '.join(
            p.strip() for p in (proceso.ps, proceso.dewey, proceso.notacion_interna)
            if p and p.strip()
        )
    partes = base.split()
    return {campo: (partes[i] if i < len(partes) else '') for i, campo in enumerate(CAMPOS_ETIQUETA)}


def _ruta_plantilla_etiquetas():
    base = os.path.join(settings.BASE_DIR, 'media', 'plantillas')
    candidatos = [
        os.path.join(base, 'Etiquetas - 35_2.docx'),
        os.path.join(base, 'Etiquetas.docx'),
        os.path.join(settings.BASE_DIR, 'plantillas', 'Etiquetas - 35_2.docx'),
        os.path.join(settings.BASE_DIR, 'plantillas', 'Etiquetas.docx'),
        os.path.join(settings.BASE_DIR, 'static', 'plantillas', 'Etiquetas.docx'),
    ]
    for ruta in candidatos:
        if os.path.exists(ruta):
            return ruta
    return None


def _ruta_plantilla_excel():
    base = os.path.join(settings.BASE_DIR, 'media', 'plantillas')
    candidatos = [
        os.path.join(base, 'Ingreso y Registro.xlsx'),
        os.path.join(settings.BASE_DIR, 'plantillas', 'Ingreso y Registro.xlsx'),
        os.path.join(settings.BASE_DIR, 'static', 'plantillas', 'Ingreso y Registro.xlsx'),
    ]
    for ruta in candidatos:
        if os.path.exists(ruta):
            return ruta
    return None


def _limpiar_rango_datos(ws, fila_inicio=2, col_fin=14):
    """Limpia valores de filas existentes sin borrar filas estructurales (evita corrupción en Excel)."""
    if ws.max_row < fila_inicio:
        return
    max_col = max(ws.max_column, col_fin)
    for fila in range(fila_inicio, ws.max_row + 1):
        for col in range(1, max_col + 1):
            ws.cell(row=fila, column=col).value = None


def _escribir_fila_en_rango(ws, fila_idx, valores):
    for col_idx, valor in enumerate(valores, start=1):
        ws.cell(row=fila_idx, column=col_idx).value = valor


def _reemplazar_campos_xml_y_runs(parrafo, datos):
    texto_original = ''.join(r.text for r in parrafo.runs) if parrafo.runs else parrafo.text
    nuevo_texto = texto_original
    for clave, valor in datos.items():
        nuevo_texto = nuevo_texto.replace(clave, valor or '')
    if nuevo_texto != texto_original:
        if parrafo.runs:
            parrafo.runs[0].text = nuevo_texto
            for r in parrafo.runs[1:]:
                r.text = ''
        else:
            parrafo.text = nuevo_texto

    for instr in parrafo._p.xpath('.//w:instrText'):
        if instr.text:
            for clave in datos:
                limpio = clave.strip('«»')
                if limpio and limpio in instr.text:
                    instr.text = ''


def _contar_bloques_etiqueta(doc):
    total = 0
    for tabla in doc.tables:
        num_cols = len(tabla.columns)
        for fila in tabla.rows:
            if any('«registro»' in c.text for c in fila.cells):
                total += num_cols
    return total


def _obtener_recepciones_seleccionadas(request):
    ids = request.POST.getlist('seleccionados')
    if not ids:
        return []
    return list(
        RecepcionMaterial.objects
        .select_related('material', 'proceso', 'proceso__ubicacion', 'proceso__coleccion')
        .prefetch_related('material__autores')
        .exclude(TIPOS_TESIS_Q)
        .filter(pk__in=ids, proceso__isnull=False)
        .order_by('registro')
    )


@login_required
def lista_clasificacion(request):
    query = request.GET.get('q', '').strip()
    grupo = request.GET.get('grupo', 'todos').strip().lower()
    if grupo not in ('todos', 'libros', 'tesis'):
        grupo = 'todos'

    base_qs = (
        RecepcionMaterial.objects
        .select_related('material', 'material__tipo_material', 'proceso', 'proceso__clasifica')
        .order_by('-registro')
    )

    if query:
        base_qs = base_qs.filter(
            Q(registro__icontains=query) |
            Q(material__titulo__icontains=query)
        )

    total_todos = base_qs.count()
    total_tesis = base_qs.filter(TIPOS_TESIS_Q).count()
    total_libros = base_qs.exclude(TIPOS_TESIS_Q).count()

    if grupo == 'tesis':
        recepciones = base_qs.filter(TIPOS_TESIS_Q)[:100]
    elif grupo == 'libros':
        recepciones = base_qs.exclude(TIPOS_TESIS_Q)[:100]
    else:
        recepciones = base_qs[:100]

    return render(request, 'procesos/lista_clasificacion.html', {
        'recepciones': recepciones,
        'query': query,
        'grupo': grupo,
        'total_todos': total_todos,
        'total_libros': total_libros,
        'total_tesis': total_tesis,
    })


@login_required
def clasificar_material(request, recepcion_pk):
    recepcion = get_object_or_404(
        RecepcionMaterial.objects.select_related('material', 'material__tipo_material'),
        pk=recepcion_pk
    )
    proceso = Proceso.objects.filter(recepcion=recepcion).first()

    if request.method == 'POST':
        form = ClasificacionForm(request.POST, instance=proceso)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.recepcion = recepcion
            obj.save()
            messages.success(request, f'Clasificación guardada para el Registro {recepcion.registro}.')
            return redirect('procesos:lista_clasificacion')
    else:
        form = ClasificacionForm(instance=proceso)

    return render(request, 'procesos/form_clasificacion.html', {
        'form': form,
        'recepcion': recepcion,
        'proceso': proceso,
        'titulo': f'Clasificación - Registro {recepcion.registro}',
    })


@login_required
def lista_catalogacion(request):
    query = request.GET.get('q', '').strip()
    grupo = request.GET.get('grupo', 'todos').strip().lower()
    if grupo not in ('todos', 'libros', 'tesis'):
        grupo = 'todos'

    base_qs = (
        RecepcionMaterial.objects
        .select_related(
            'material',
            'material__tipo_material',
            'proceso',
            'proceso__clasifica',
            'proceso__cataloga',
            'proceso__idioma',
            'proceso__ubicacion',
            'proceso__coleccion',
        )
        .order_by('-registro')
    )

    if query:
        base_qs = base_qs.filter(
            Q(registro__icontains=query) |
            Q(material__titulo__icontains=query) |
            Q(proceso__codigo_drive__icontains=query)
        )

    total_todos = base_qs.count()
    total_tesis = base_qs.filter(TIPOS_TESIS_Q).count()
    total_libros = base_qs.exclude(TIPOS_TESIS_Q).count()

    if grupo == 'tesis':
        recepciones = base_qs.filter(TIPOS_TESIS_Q)[:100]
    elif grupo == 'libros':
        recepciones = base_qs.exclude(TIPOS_TESIS_Q)[:100]
    else:
        recepciones = base_qs[:100]

    return render(request, 'procesos/lista_catalogacion.html', {
        'recepciones': recepciones,
        'query': query,
        'grupo': grupo,
        'total_todos': total_todos,
        'total_libros': total_libros,
        'total_tesis': total_tesis,
    })


@login_required
def catalogar_material(request, recepcion_pk):
    recepcion = get_object_or_404(
        RecepcionMaterial.objects.select_related('material', 'material__tipo_material'),
        pk=recepcion_pk
    )
    proceso = Proceso.objects.filter(recepcion=recepcion).first()

    if request.method == 'POST':
        form = CatalogacionForm(request.POST, instance=proceso)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.recepcion = recepcion
            try:
                obj.full_clean()
                obj.save()
                messages.success(request, f'Catalogación guardada para el Registro {recepcion.registro}.')
                return redirect('procesos:lista_catalogacion')
            except ValidationError as exc:
                for field, errors in exc.message_dict.items():
                    for err in errors:
                        if field in form.fields:
                            form.add_error(field, err)
                        else:
                            form.add_error(None, err)
    else:
        form = CatalogacionForm(instance=proceso)

    return render(request, 'procesos/form_catalogacion.html', {
        'form': form,
        'recepcion': recepcion,
        'proceso': proceso,
        'titulo': f'Catalogación - Registro {recepcion.registro}',
    })


@login_required
def lista_etiquetas(request):
    query = request.GET.get('q', '').strip()
    estado = request.GET.get('estado', 'pendientes').strip().lower()
    if estado not in ('pendientes', 'etiquetados', 'todos'):
        estado = 'pendientes'

    qs = (
        RecepcionMaterial.objects
        .select_related(
            'material',
            'material__tipo_material',
            'proceso',
            'proceso__ubicacion',
            'proceso__coleccion',
        )
        .exclude(TIPOS_TESIS_Q)
        .filter(proceso__isnull=False)
        .filter(Q(proceso__cataloga__isnull=False) | Q(proceso__fecha_cataloga__isnull=False))
        .order_by('-registro')
    )

    if query:
        qs = qs.filter(
            Q(registro__icontains=query) |
            Q(material__titulo__icontains=query) |
            Q(proceso__codigo_drive__icontains=query)
        )

    if estado == 'pendientes':
        qs = qs.filter(proceso__fecha_etiqueta__isnull=True)
    elif estado == 'etiquetados':
        qs = qs.filter(proceso__fecha_etiqueta__isnull=False)

    items = []
    for r in qs[:200]:
        aplica_rfid, codigo_ubic = _es_elegible_rfid(r.proceso)
        items.append({
            'recepcion': r,
            'proceso': r.proceso,
            'aplica_rfid': aplica_rfid,
            'codigo_ubic_rfid': codigo_ubic,
        })

    return render(request, 'procesos/lista_etiquetas.html', {
        'items': items,
        'query': query,
        'estado': estado,
    })


@login_required
def exportar_etiquetas_xlsx(request):
    recepciones = _obtener_recepciones_seleccionadas(request)
    if not recepciones:
        messages.warning(request, 'Selecciona al menos un registro elegible para generar el Excel.')
        return redirect('procesos:lista_etiquetas')

    hoy = timezone.localdate()
    Proceso.objects.filter(recepcion__in=recepciones, fecha_etiqueta__isnull=True).update(fecha_etiqueta=hoy)

    ruta_xlsx = _ruta_plantilla_excel()
    if ruta_xlsx:
        wb = load_workbook(ruta_xlsx)
        ws_etiq = wb['Etiq-Cod'] if 'Etiq-Cod' in wb.sheetnames else wb.active
        ws_etiq.title = 'Etiq-Cod'
        if ws_etiq.max_row == 0:
            _escribir_fila_en_rango(ws_etiq, 1, [
                'REGISTRO', 'CÓDIGO', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I',
                'COLECCIÓN', 'FECHA ETIQ', 'Izquierda'
            ])
        _limpiar_rango_datos(ws_etiq, fila_inicio=2, col_fin=14)

        ws_tags = wb['TAGS'] if 'TAGS' in wb.sheetnames else wb.create_sheet(title='TAGS')
        if ws_tags.max_row == 0:
            _escribir_fila_en_rango(ws_tags, 1, [
                'CodigoBien', 'CODIGO', 'NUM-TAG', 'CodigoTagRFIDIM',
                'TITULO', 'Autor', 'UBICACIÓN', 'FECHA TAG'
            ])
        _limpiar_rango_datos(ws_tags, fila_inicio=2, col_fin=8)
    else:
        wb = Workbook()
        ws_etiq = wb.active
        ws_etiq.title = 'Etiq-Cod'
        _escribir_fila_en_rango(ws_etiq, 1, [
            'REGISTRO', 'CÓDIGO', 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I',
            'COLECCIÓN', 'FECHA ETIQ', 'Izquierda'
        ])
        ws_tags = wb.create_sheet(title='TAGS')
        _escribir_fila_en_rango(ws_tags, 1, [
            'CodigoBien', 'CODIGO', 'NUM-TAG', 'CodigoTagRFIDIM',
            'TITULO', 'Autor', 'UBICACIÓN', 'FECHA TAG'
        ])

    fila_etiq = 2
    for r in recepciones:
        p = r.proceso
        codigo = (p.codigo_drive or '').strip()
        partes = _desglosar_codigo(p)
        coleccion = _nombre_corto_coleccion(p)
        fecha_etiq = p.fecha_etiqueta or hoy
        _escribir_fila_en_rango(ws_etiq, fila_etiq, [
            r.registro,
            codigo,
            partes['A'], partes['B'], partes['C'], partes['D'], partes['E'],
            partes['F'], partes['G'], partes['H'], partes['I'],
            coleccion,
            fecha_etiq.strftime('%Y-%m-%d'),
            codigo[:1] if codigo else '',
        ])
        fila_etiq += 1

    fila_tags = 2
    for r in recepciones:
        p = r.proceso
        aplica_rfid, _ = _es_elegible_rfid(p)
        if not aplica_rfid:
            continue
        reg_str = str(r.registro).strip()
        num_tag = f'00{reg_str}'
        codigo_rfid = f'{num_tag}{"0" * 16}'
        autores_texto = _obtener_autores_texto(r.material)
        _escribir_fila_en_rango(ws_tags, fila_tags, [
            r.registro,
            (p.codigo_drive or '').strip(),
            num_tag,
            codigo_rfid,
            r.material.titulo,
            autores_texto,
            p.ubicacion.nombre,
            (p.fecha_etiqueta or hoy).strftime('%Y-%m-%d'),
        ])
        fila_tags += 1

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="Ingreso y Registro.xlsx"'
    return response


@login_required
def exportar_etiquetas_docx(request):
    recepciones = _obtener_recepciones_seleccionadas(request)
    if not recepciones:
        messages.warning(request, 'Selecciona al menos un registro elegible para generar el Word.')
        return redirect('procesos:lista_etiquetas')

    hoy = timezone.localdate()
    Proceso.objects.filter(recepcion__in=recepciones, fecha_etiqueta__isnull=True).update(fecha_etiqueta=hoy)

    ruta_plantilla = _ruta_plantilla_etiquetas()
    doc = Document(ruta_plantilla) if ruta_plantilla else Document()

    etiquetas_datos = []
    for idx, r in enumerate(recepciones):
        p = r.proceso
        partes = _desglosar_codigo(p)
        siguiente_reg = str(recepciones[idx + 1].registro) if idx + 1 < len(recepciones) else ''
        etiquetas_datos.append({
            '«COLECCIÓN»': _nombre_corto_coleccion(p),
            '«registro»': str(r.registro),
            '«A»': partes['A'],
            '«B»': partes['B'],
            '«C»': partes['C'],
            '«D»': partes['D'],
            '«E»': partes['E'],
            '«F»': partes['F'],
            '«G»': partes['G'],
            '«H»': partes['H'],
            '«I»': partes['I'],
            '«Próximo registro»': siguiente_reg,
        })

    
    if ruta_plantilla and doc.tables:
        capacidad = _contar_bloques_etiqueta(doc)
        tabla_base = doc.tables[0]
        while capacidad > 0 and len(etiquetas_datos) > capacidad:
            doc._body._body.append(copy.deepcopy(tabla_base._tbl))
            capacidad = _contar_bloques_etiqueta(doc)

        vacio = {k: '' for k in etiquetas_datos[0]} if etiquetas_datos else {}
        cursor = 0

        for tabla in doc.tables:
            filas = tabla.rows
            num_cols = len(tabla.columns)
            i = 0
            while i < len(filas):
                fila_actual = filas[i]
                if not any('«registro»' in c.text for c in fila_actual.cells):
                    i += 1
                    continue

                # Incluir la fila superior si tiene «COLECCIÓN»
                fila_inicio = i - 1 if (
                    i > 0 and any('«COLECCIÓN»' in c.text for c in filas[i - 1].cells)
                ) else i

                # Avanzar fila_fin hasta justo antes del siguiente bloque de etiqueta
                fila_fin = i + 1
                while fila_fin < len(filas):
                    texto_fila = ' '.join(c.text for c in filas[fila_fin].cells)
                    if '«registro»' in texto_fila or '«COLECCIÓN»' in texto_fila:
                        break
                    fila_fin += 1

                for col in range(num_cols):
                    celda_reg = filas[i].cells[col]
                    if '«registro»' not in celda_reg.text:
                        continue
                    datos = etiquetas_datos[cursor] if cursor < len(etiquetas_datos) else vacio
                    cursor += 1
                    for r_idx in range(fila_inicio, fila_fin):
                        celda = filas[r_idx].cells[col]
                        for p in celda.paragraphs:
                            _reemplazar_campos_xml_y_runs(p, datos)

                i = fila_fin    


    else:
        for datos in etiquetas_datos:
            tabla = doc.add_table(rows=1, cols=1)
            tabla.cell(0, 0).text = (
                f"{datos['«COLECCIÓN»']}\n"
                f"{datos['«registro»']}\n"
                f"{datos['«A»']}\n"
                f"{datos['«B»']}\n"
                f"{' '.join(x for x in (datos['«C»'], datos['«D»']) if x)}\n"
                f"{' '.join(x for x in (datos['«E»'], datos['«F»']) if x)}\n"
                f"{' '.join(x for x in (datos['«G»'], datos['«H»'], datos['«I»']) if x)}\n"
                f"Biblioteca VAB-UCSP"
            )
            doc.add_paragraph('')

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)

    response = HttpResponse(
        buffer.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    )
    response['Content-Disposition'] = 'attachment; filename="Etiquetas - 35_2.docx"'
    return response