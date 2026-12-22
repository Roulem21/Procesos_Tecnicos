import json
from django.contrib import admin
from django.utils import timezone
from aplicaciones.adquisiciones.models import RecepcionMaterial
from .models import SalidaMaterial


def obtener_autor_material(material):
    if not material:
        return "-"
    if hasattr(material, "autores"):
        lista = [str(a) for a in material.autores.all()]
        return ", ".join(lista) if lista else "-"
    if hasattr(material, "autor") and material.autor:
        return str(material.autor)
    return "-"


def obtener_tipo_material(material):
    if not material:
        return "-"
    for attr in ("tipo_material", "tipo", "categoria"):
        val = getattr(material, attr, None)
        if val:
            return str(val)
    return "-"


def obtener_codigo_drive(proceso):
    if not proceso:
        return "Sin procesar"
    for attr in ("codigo_drive", "signatura", "clasificacion", "codigo"):
        val = getattr(proceso, attr, None)
        if val:
            return str(val)
    return "Sin procesar"


@admin.action(description="Activar ejemplares seleccionados (con fecha de hoy)")
def activar_ejemplares_hoy(modeladmin, request, queryset):
    hoy = timezone.localdate()
    actualizados = 0
    for salida in queryset.filter(fecha_activacion__isnull=True):
        salida.fecha_activacion = hoy
        salida.save()
        actualizados += 1
    modeladmin.message_user(
        request,
        f"Se activaron {actualizados} ejemplar(es) y se sincronizó su ubicación en Inventario."
    )


@admin.register(SalidaMaterial)
class SalidaMaterialAdmin(admin.ModelAdmin):
    autocomplete_fields = ['recepcion']
    actions = [activar_ejemplares_hoy]

    list_display = (
        'get_registro',
        'get_tipo_material',
        'get_titulo',
        'get_autor',
        'get_codigo_drive',
        'get_ubicacion',
        'salida_por',
        'fecha_salida',
        'revision_por',
        'fecha_revision',
        'fecha_activacion',
        'observacion_atendida',
    )

    list_filter = (
        'observacion_atendida',
        'fecha_activacion',
        'fecha_salida',
        'salida_por',
        'revision_por',
        'recepcion__proceso__ubicacion',
    )

    search_fields = (
        'recepcion__registro',
        'recepcion__material__titulo',
    )

    readonly_fields = (
        'get_tipo_material',
        'get_titulo',
        'get_autor',
        'get_tipo_ingreso',
        'get_codigo_drive',
        'get_ubicacion',
    )

    fieldsets = (
        ("1. Identificación y Datos Heredados (Ingreso / Proceso)", {
            "fields": (
                "recepcion",
                ("get_tipo_material", "get_tipo_ingreso"),
                "get_titulo",
                "get_autor",
                ("get_codigo_drive", "get_ubicacion"),
            )
        }),
        ("2. Preparación de Salida y Control de Calidad", {
            "fields": (
                ("salida_por", "fecha_salida"),
                ("revision_por", "fecha_revision"),
                "fecha_activacion",
            )
        }),
        ("3. Observaciones y Correcciones", {
            "fields": (
                "observacion",
                "observacion_atendida",
            )
        }),
    )

    def render_change_form(self, request, context, add=False, change=False, form_url='', obj=None):
        qs = RecepcionMaterial.objects.select_related(
            'material', 'tipo_ingreso', 'proceso', 'proceso__ubicacion'
        ).all()

        if hasattr(RecepcionMaterial._meta.get_field('material').related_model, 'autores'):
            qs = qs.prefetch_related('material__autores')

        datos = {}
        for r in qs:
            proceso = getattr(r, 'proceso', None)
            item = {
                'tipo_material': obtener_tipo_material(r.material),
                'tipo_ingreso': str(r.tipo_ingreso) if r.tipo_ingreso else '-',
                'titulo': r.material.titulo if r.material else '-',
                'autor': obtener_autor_material(r.material),
                'codigo_drive': obtener_codigo_drive(proceso),
                'ubicacion': str(proceso.ubicacion) if (proceso and proceso.ubicacion) else 'Sin asignar',
            }
            datos[str(r.pk)] = item
            datos[str(r.registro)] = item

        datos_json = json.dumps(datos)
        response = super().render_change_form(request, context, add, change, form_url, obj)
        response.render()

        script = f"""
        <script>
        (function() {{
            const DATOS_RECEPCION = {datos_json};

            function setReadonlyValue(fieldName, valor) {{
                // Busca el contenedor específico de cada campo dentro de filas simples o compartidas
                const contenedor = document.querySelector('.fieldBox.field-' + fieldName)
                                || document.querySelector('.field-' + fieldName);
                if (!contenedor) return;
                const readonlyEl = contenedor.querySelector('.readonly');
                if (readonlyEl) readonlyEl.textContent = valor;
            }}

            function actualizarCampos(val) {{
                const clave = String(val || '').trim();
                const info = DATOS_RECEPCION[clave] || {{
                    tipo_material: '-',
                    tipo_ingreso: '-',
                    titulo: '-',
                    autor: '-',
                    codigo_drive: '-',
                    ubicacion: '-'
                }};

                setReadonlyValue('get_tipo_material', info.tipo_material);
                setReadonlyValue('get_tipo_ingreso', info.tipo_ingreso);
                setReadonlyValue('get_titulo', info.titulo);
                setReadonlyValue('get_autor', info.autor);
                setReadonlyValue('get_codigo_drive', info.codigo_drive);
                setReadonlyValue('get_ubicacion', info.ubicacion);
            }}

            function iniciar() {{
                const select = document.getElementById('id_recepcion');
                if (!select) return;

                if (select.value) actualizarCampos(select.value);

                select.addEventListener('change', function() {{ actualizarCampos(this.value); }});
                if (window.django && window.django.jQuery) {{
                    window.django.jQuery(select).on('change select2:select', function(e) {{
                        const val = (e.params && e.params.data && e.params.data.id) ? e.params.data.id : this.value;
                        actualizarCampos(val);
                    }});
                }}
            }}

            if (document.readyState === 'loading') {{
                document.addEventListener('DOMContentLoaded', iniciar);
            }} else {{
                iniciar();
            }}
        }})();
        </script>
        </body>
        """
        response.content = response.content.replace(b'</body>', script.encode('utf-8'))
        return response

    @admin.display(description="Registro", ordering="recepcion__registro")
    def get_registro(self, obj):
        return obj.recepcion.registro

    @admin.display(description="Tipo de Material")
    def get_tipo_material(self, obj):
        if not obj or not obj.recepcion_id:
            return "-"
        return obtener_tipo_material(obj.recepcion.material)

    @admin.display(description="Título Drive", ordering="recepcion__material__titulo")
    def get_titulo(self, obj):
        if not obj or not obj.recepcion_id:
            return "-"
        return obj.recepcion.material.titulo

    @admin.display(description="Autor")
    def get_autor(self, obj):
        if not obj or not obj.recepcion_id:
            return "-"
        return obtener_autor_material(obj.recepcion.material)

    @admin.display(description="Tipo de Ingreso", ordering="recepcion__tipo_ingreso")
    def get_tipo_ingreso(self, obj):
        if not obj or not obj.recepcion_id:
            return "-"
        return obj.recepcion.tipo_ingreso

    @admin.display(description="Código Drive")
    def get_codigo_drive(self, obj):
        if not obj or not obj.recepcion_id:
            return "-"
        return obtener_codigo_drive(getattr(obj.recepcion, "proceso", None))

    @admin.display(description="Ubicación", ordering="recepcion__proceso__ubicacion")
    def get_ubicacion(self, obj):
        if not obj or not obj.recepcion_id:
            return "-"
        proceso = getattr(obj.recepcion, "proceso", None)
        return proceso.ubicacion if (proceso and proceso.ubicacion) else "Sin asignar"