from django.contrib import admin
from .models import (
    TipoIngreso,
    Presupuesto,
    DocumentoIngreso,
    RecepcionMaterial,
)


@admin.register(RecepcionMaterial)
class RecepcionMaterialAdmin(admin.ModelAdmin):
    autocomplete_fields = ['material']
    readonly_fields = ('datos_lista_llegada',)

    fields = (
        'registro',
        'material',

        'datos_lista_llegada',
        'isbn',
        'tipo_ingreso',
        'presupuesto',
        'documento_ingreso',
        'n_solicitud_compra',
        'n_documento',
        'costo',
        'fecha_ingreso',
        'observacion_ingreso',
        'personal_ingreso',
    )

    list_display = (
        'registro',
        'get_tipo_material',
        'get_titulo',
        'get_autores',
        'tipo_ingreso',
        'presupuesto',
        'costo',
        'fecha_ingreso',
    )

    search_fields = (
        'registro',
        'isbn',
        'material__titulo',
        'material__autores__apellidos',
        'material__autores__nombres',
        'n_solicitud_compra',
        'n_documento',
        
    )

    list_filter = (
        'tipo_ingreso',
        'presupuesto',
        'documento_ingreso',
        'fecha_ingreso',
    )

    date_hierarchy = 'fecha_ingreso'

    @admin.display(description='Ficha jalada de Lista de Llegada')
    def datos_lista_llegada(self, obj):
        if not obj.pk or not obj.material:
            return "Seleccione un material aprobado arriba. Al guardar, aquí aparecerá el detalle completo."
        m = obj.material
        autores = ", ".join(str(a) for a in m.autores.all()) or "Sin autor"
        tipo = m.tipo_material.nombre if m.tipo_material else "Sin especificar"
        return (
            f"Tipo: {tipo} | "
            f"Título: {m.titulo} | "
            f"Autor(es): {autores} | "
            f"Año: {m.anio or 'S/F'} | "
            f"Procedencia: {m.procedencia or '-'} | "
            f"Obs. llegada: {m.observaciones or 'Ninguna'}"
        )

    @admin.display(description='Tipo', ordering='material__tipo_material')
    def get_tipo_material(self, obj):
        return obj.material.tipo_material if obj.material else '-'

    @admin.display(description='Título', ordering='material__titulo')
    def get_titulo(self, obj):
        return obj.material.titulo if obj.material else '-'

    @admin.display(description='Autor(es)')
    def get_autores(self, obj):
        if not obj.material:
            return '-'
        return ", ".join(str(a) for a in obj.material.autores.all()) or 'S/A'

    def save_model(self, request, obj, form, change):
        if not obj.personal_ingreso_id:
            obj.personal_ingreso = request.user
        super().save_model(request, obj, form, change)


admin.site.register(TipoIngreso)
admin.site.register(Presupuesto)
admin.site.register(DocumentoIngreso)