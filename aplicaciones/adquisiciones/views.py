import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from .forms import RecepcionMaterialForm, RecepcionTesisForm
from .models import RecepcionMaterial, TipoIngreso
from aplicaciones.catalogo.models import Autor, Material, TipoMaterial, MaterialAutor



# Create your views here.
@login_required
def lista_recepciones(request):
    query = request.GET.get('q', '').strip()
    recepciones = RecepcionMaterial.objects.select_related(
        'material', 'tipo_ingreso', 'presupuesto', 'documento_ingreso', 'personal_ingreso'
    ).order_by('-id')

    if query:
        recepciones = recepciones.filter(
            Q(registro__icontains=query) |
            Q(material__titulo__icontains=query)
        )

    return render(request, 'adquisiciones/lista_recepciones.html', {
        'recepciones': recepciones[:100],
        'query': query,
    })


@login_required
def crear_recepcion(request):
    if request.method == 'POST':
        form = RecepcionMaterialForm(request.POST)
        if form.is_valid():
            recepcion = form.save()
            messages.success(request, f'Ingreso registrado correctamente: {recepcion.registro}.')
            return redirect('adquisiciones:lista')
    else:
        form = RecepcionMaterialForm()

    return render(request, 'adquisiciones/form_recepcion.html', {
        'form': form,
        'titulo': 'Registrar Nuevo Ingreso',
        'tipos_material': TipoMaterial.objects.all().order_by('nombre'),
        'autores': Autor.objects.all().order_by('apellidos', 'nombres'),
        'estados_llegada': Material.EstadoLlegada.choices,
    })


@login_required
def editar_recepcion(request, pk):
    recepcion = get_object_or_404(RecepcionMaterial, pk=pk)
    if request.method == 'POST':
        form = RecepcionMaterialForm(request.POST, instance=recepcion)
        if form.is_valid():
            form.save()
            messages.success(request, f'Ingreso actualizado: {recepcion.registro}.')
            return redirect('adquisiciones:lista')
    else:
        form = RecepcionMaterialForm(instance=recepcion)

    return render(request, 'adquisiciones/form_recepcion.html', {
        'form': form,
        'recepcion': recepcion,
        'titulo': f'Editar Ingreso - {recepcion.registro}',
        'tipos_material': TipoMaterial.objects.all().order_by('nombre'),
        'autores': Autor.objects.all().order_by('apellidos', 'nombres'),
        'estados_llegada': Material.EstadoLlegada.choices,
    })



@login_required
def crear_tesis(request):
    # Valores por defecto sugeridos (según tu imagen: Donación y Tesis Digital)
    donacion = TipoIngreso.objects.filter(nombre__icontains='donaci').first()
    tesis_digital = TipoMaterial.objects.filter(nombre__icontains='tesis digital').first()
    tipos_material = TipoMaterial.objects.all().order_by('nombre')

    if request.method == 'POST':
        form = RecepcionTesisForm(request.POST)
        titulo = request.POST.get('titulo', '').strip()
        tipo_material_id = request.POST.get('tipo_material')
        autores_ids = request.POST.getlist('autores')

        if form.is_valid() and titulo and tipo_material_id:
            with transaction.atomic():
                material = Material.objects.create(
                    titulo=titulo,
                    tipo_material_id=tipo_material_id,
                    estado=Material.EstadoLlegada.ACEPTADO,
                    fecha_recepcion=form.cleaned_data['fecha_ingreso'],
                )
                if autores_ids:
                    material.autores.set(autores_ids)
                    for orden, autor_id in enumerate(autores_ids, start=1):
                        MaterialAutor.objects.update_or_create(
                            material=material,
                            autor_id=autor_id,
                            defaults={'orden_autoria': orden},
                        )

                recepcion = form.save(commit=False)
                recepcion.material = material
                recepcion.personal_ingreso = request.user
                recepcion.save()

            messages.success(request, f'Tesis registrada correctamente con N° {recepcion.registro}.')
            return redirect('adquisiciones:lista')
        else:
            if not titulo:
                messages.error(request, 'El título de la tesis es obligatorio.')
            if not tipo_material_id:
                messages.error(request, 'Debe seleccionar el tipo de material.')
    else:
        initial = {}
        if donacion:
            initial['tipo_ingreso'] = donacion.id
        form = RecepcionTesisForm(initial=initial)

    return render(request, 'adquisiciones/form_tesis.html', {
        'form': form,
        'titulo': 'Ingreso de Tesis',
        'tipos_material': tipos_material,
        'tipo_material_default_id': tesis_digital.id if tesis_digital else None,
    })


@login_required
def editar_tesis(request, pk):
    recepcion = get_object_or_404(RecepcionMaterial, pk=pk)
    material = recepcion.material
    tipos_material = TipoMaterial.objects.all().order_by('nombre')

    if request.method == 'POST':
        form = RecepcionTesisForm(request.POST, instance=recepcion)
        titulo = request.POST.get('titulo', '').strip()
        tipo_material_id = request.POST.get('tipo_material')
        autores_ids = request.POST.getlist('autores')

        if form.is_valid() and titulo and tipo_material_id:
            with transaction.atomic():
                material.titulo = titulo
                material.tipo_material_id = tipo_material_id
                material.fecha_recepcion = form.cleaned_data['fecha_ingreso']
                material.save()

                material.autores.set(autores_ids)
                MaterialAutor.objects.filter(material=material).exclude(autor_id__in=autores_ids).delete()
                for orden, autor_id in enumerate(autores_ids, start=1):
                    MaterialAutor.objects.update_or_create(
                        material=material,
                        autor_id=autor_id,
                        defaults={'orden_autoria': orden},
                    )

                form.save()

            messages.success(request, f'Tesis N° {recepcion.registro} actualizada correctamente.')
            return redirect('adquisiciones:lista')
        else:
            if not titulo:
                messages.error(request, 'El título de la tesis es obligatorio.')
            if not tipo_material_id:
                messages.error(request, 'Debe seleccionar el tipo de material.')
    else:
        form = RecepcionTesisForm(instance=recepcion)

    autores_actuales = [
        {'id': a.id, 'texto': str(a)}
        for a in material.autores.all()
    ]

    return render(request, 'adquisiciones/form_tesis.html', {
        'form': form,
        'recepcion': recepcion,
        'material': material,
        'titulo': f'Editar Tesis - {recepcion.registro}',
        'tipos_material': tipos_material,
        'tipo_material_default_id': material.tipo_material_id,
        'autores_actuales_json': json.dumps(autores_actuales),
    })