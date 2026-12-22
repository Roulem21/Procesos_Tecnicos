from django.contrib import admin
from django.http import JsonResponse
from django.urls import path
from django.utils.safestring import mark_safe
from aplicaciones.adquisiciones.models import RecepcionMaterial
from .models import Proceso


@admin.register(Proceso)
class ProcesoAdmin(admin.ModelAdmin):
    autocomplete_fields = ['recepcion']

    CAMPOS_HEREDADOS = (
        'info_registro',
        'info_titulo',
        'info_autor',
        'info_tipo_material',
        'info_tipo_ingreso',
        'info_fecha_ingreso',
    )

    CAMPOS_CLASIFICADORA = (
        'fecha_clasifica',
        'clasifica',
        'ps',
        'dewey',
    )

    CAMPOS_CATALOGADORA = (
        'notacion_interna',
        'codigo_drive',
        'idioma',
        'coleccion',
        'cataloga',
        'fecha_cataloga',
        'ubicacion',
        'observacion_proceso',
        'fecha_etiqueta',
        'observacion_atendida',
    )

    fieldsets = (
        ('1. Datos heredados de Ingreso (Solo lectura)', {
            'fields': (
                'recepcion',
                ('info_registro', 'info_fecha_ingreso', 'info_tipo_ingreso'),
                ('info_titulo', 'info_autor', 'info_tipo_material'),
            )
        }),
        ('2. Clasificación (Llena la Clasificadora)', {
            'fields': (
                ('fecha_clasifica', 'clasifica'),
                ('ps', 'dewey'),
            )
        }),
        ('3. Catalogación y Etiquetado (Llena la Catalogadora)', {
            'fields': (
                ('notacion_interna', 'codigo_drive'),
                ('idioma', 'coleccion','ubicacion'),
                ('cataloga', 'fecha_cataloga'),
                'fecha_etiqueta',
                'observacion_proceso',
                'observacion_atendida',
            )
        }),
    )

    list_display = (
        'info_registro',
        'info_titulo',
        'info_autor',
        'info_tipo_ingreso',
        'info_fecha_ingreso',
        'fecha_clasifica',
        'clasifica',
        'ps',
        'dewey',
        'notacion_interna',
        'codigo_drive',
        'cataloga',
        'fecha_cataloga',
        'ubicacion',
        'coleccion',
    )

    search_fields = (
        'recepcion__registro',
        'recepcion__material__titulo',
        'recepcion__material__autores__apellidos',
        'recepcion__material__autores__nombres',
        'dewey',
        'codigo_drive',
    )

    list_filter = (
        'clasifica',
        'cataloga',
        'ubicacion',
        'idioma',
        'fecha_clasifica',
        'fecha_cataloga',
        'coleccion',
    )

    def get_readonly_fields(self, request, obj=None):
        readonly = list(self.CAMPOS_HEREDADOS) + ['codigo_drive']
        if request.user.is_superuser:
            return readonly

        if request.user.groups.filter(name='Clasificadoras').exists():
            readonly.extend(self.CAMPOS_CATALOGADORA)
        elif request.user.groups.filter(name='Catalogadoras').exists():
            readonly.extend(self.CAMPOS_CLASIFICADORA)

        return readonly

    # --- ENDPOINT PARA TRAER DATOS DE INGRESO AL INSTANTE ---
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                'datos-recepcion/<int:recepcion_id>/',
                self.admin_site.admin_view(self.datos_recepcion_view),
                name='procesos_proceso_datos_recepcion',
            ),
        ]
        return custom_urls + urls

    def datos_recepcion_view(self, request, recepcion_id):
        try:
            rec = RecepcionMaterial.objects.select_related(
                'material', 'material__tipo_material', 'tipo_ingreso'
            ).prefetch_related('material__autores').get(pk=recepcion_id)
            autores = ", ".join(str(a) for a in rec.material.autores.all()) or "-"
            return JsonResponse({
                'registro': rec.registro,
                'fecha_ingreso': rec.fecha_ingreso.strftime('%d/%m/%Y') if rec.fecha_ingreso else '-',
                'tipo_ingreso': str(rec.tipo_ingreso) if rec.tipo_ingreso else '-',
                'titulo': rec.material.titulo,
                'autor': autores,
                'tipo_material': str(rec.material.tipo_material) if rec.material.tipo_material else '-',
            })
        except RecepcionMaterial.DoesNotExist:
            return JsonResponse({}, status=404)

    # --- CAMPOS DE SOLO LECTURA CON IDs PARA ACTUALIZACIÓN EN VIVO ---
    @admin.display(description='Registro', ordering='recepcion__registro')
    def info_registro(self, obj):
        val = obj.recepcion.registro if obj and obj.recepcion_id else '-'
        return mark_safe(f'<span id="heredado-registro">{val}</span>')

    @admin.display(description='Título Drive', ordering='recepcion__material__titulo')
    def info_titulo(self, obj):
        val = obj.recepcion.material.titulo if obj and obj.recepcion_id else '-'
        return mark_safe(f'<span id="heredado-titulo">{val}</span>')

    @admin.display(description='Autor')
    def info_autor(self, obj):
        if obj and obj.recepcion_id:
            val = ", ".join(str(a) for a in obj.recepcion.material.autores.all())
        else:
            val = '-'
        return mark_safe(f'<span id="heredado-autor">{val}</span>')

    @admin.display(description='Tipo de Material', ordering='recepcion__material__tipo_material')
    def info_tipo_material(self, obj):
        val = obj.recepcion.material.tipo_material if obj and obj.recepcion_id else '-'
        return mark_safe(f'<span id="heredado-tipo-material">{val}</span>')

    @admin.display(description='Tipo de Ingreso', ordering='recepcion__tipo_ingreso')
    def info_tipo_ingreso(self, obj):
        val = obj.recepcion.tipo_ingreso if obj and obj.recepcion_id else '-'
        return mark_safe(f'<span id="heredado-tipo-ingreso">{val}</span>')

    @admin.display(description='Fecha Ingreso', ordering='recepcion__fecha_ingreso')
    def info_fecha_ingreso(self, obj):
        if obj and obj.recepcion_id and obj.recepcion.fecha_ingreso:
            val = obj.recepcion.fecha_ingreso.strftime('%d/%m/%Y')
        else:
            val = '-'
        return mark_safe(f'<span id="heredado-fecha-ingreso">{val}</span>')

    def render_change_form(self, request, context, add=False, change=False, form_url='', obj=None):
        response = super().render_change_form(request, context, add, change, form_url, obj)
        if hasattr(response, 'render'):
            response.render()
            script = """
            <script>
            document.addEventListener('DOMContentLoaded', function() {
                const $ = django.jQuery;
                const selectRecepcion = $('#id_recepcion');

                function cargarDatosIngreso(id) {
                    if (!id) return;
                    fetch('/admin/procesos/proceso/datos-recepcion/' + id + '/')
                        .then(r => r.json())
                        .then(data => {
                            if (!data.registro) return;
                            document.getElementById('heredado-registro').textContent = data.registro;
                            document.getElementById('heredado-fecha-ingreso').textContent = data.fecha_ingreso;
                            document.getElementById('heredado-tipo-ingreso').textContent = data.tipo_ingreso;
                            document.getElementById('heredado-titulo').textContent = data.titulo;
                            document.getElementById('heredado-autor').textContent = data.autor;
                            document.getElementById('heredado-tipo-material').textContent = data.tipo_material;
                        });
                }

                selectRecepcion.on('change', function() {
                    cargarDatosIngreso($(this).val());
                });
                if (selectRecepcion.val()) {
                    cargarDatosIngreso(selectRecepcion.val());
                }

                // Vista previa en vivo del Código Drive (PS + Dewey + Notación Interna)
                const psInput = document.getElementById('id_ps');
                const deweyInput = document.getElementById('id_dewey');
                const notacionInput = document.getElementById('id_notacion_interna');
                const codigoReadonly = document.querySelector('.field-codigo_drive .readonly');

                function actualizarCodigoDrive() {
                    if (!codigoReadonly) return;
                    const partes = [
                        psInput ? psInput.value.trim() : '',
                        deweyInput ? deweyInput.value.trim() : '',
                        notacionInput ? notacionInput.value.trim() : ''
                    ].filter(Boolean);
                    codigoReadonly.textContent = partes.length ? partes.join(' ') : '-';
                }

                [psInput, deweyInput, notacionInput].forEach(el => {
                    if (el) el.addEventListener('input', actualizarCodigoDrive);
                });
            });
            </script>
            """
            response.content = response.content.replace(b'</body>', script.encode('utf-8') + b'</body>')
        return response

