from django.contrib import admin
from .models import (
    Ubicacion,
    LoteModificacion,
    HistorialUbicacion,
    SesionInventario,
    ControlEjemplar,
)
# Register your models here. 

@admin.register(Ubicacion)
class UbicacionAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre')
    search_fields = ('nombre',)
    ordering = ('nombre',)


class HistorialUbicacionInline(admin.TabularInline):
    model = HistorialUbicacion
    extra = 1
    autocomplete_fields = ['recepcion', 'ubicacion']
    fields = ('recepcion', 'ubicacion', 'personal', 'fecha_asignacion', 'fecha_fin')


@admin.register(LoteModificacion)
class LoteModificacionAdmin(admin.ModelAdmin):
    list_display = ('id', 'descripcion', 'personal', 'cantidad_afectada', 'fecha')
    list_filter = ('personal', 'fecha')
    search_fields = ('descripcion', 'personal__nombres', 'personal__apellidos')
    readonly_fields = ('fecha',)
    inlines = [HistorialUbicacionInline]


@admin.register(HistorialUbicacion)
class HistorialUbicacionAdmin(admin.ModelAdmin):
    autocomplete_fields = ['recepcion', 'ubicacion', 'lote']
    list_display = (
        'get_registro',
        'get_titulo',
        'ubicacion',
        'personal',
        'fecha_asignacion',
        'fecha_fin',
        'lote',
    )
    list_filter = ('ubicacion', 'personal', 'fecha_asignacion')
    search_fields = (
        'recepcion__registro',
        'recepcion__material__titulo',
        'ubicacion__nombre',
    )

    @admin.display(description='Registro', ordering='recepcion__registro')
    def get_registro(self, obj):
        return obj.recepcion.registro

    @admin.display(description='Título', ordering='recepcion__material__titulo')
    def get_titulo(self, obj):
        return obj.recepcion.material.titulo


class ControlEjemplarInline(admin.TabularInline):
    model = ControlEjemplar
    extra = 1
    autocomplete_fields = ['recepcion']
    fields = (
        'recepcion',
        'resultado',
        'responsable',
        'revisor',
        'fecha_revision',
        'observacion',
        'observacion_atendida',
    )


@admin.register(SesionInventario)
class SesionInventarioAdmin(admin.ModelAdmin):
    autocomplete_fields = ['ubicacion']
    list_display = (
        'nombre',
        'ubicacion',
        'personal',
        'estado',
        'fecha_inicio',
        'fecha_cierre',
    )
    list_filter = ('estado', 'ubicacion', 'personal')
    search_fields = ('nombre', 'ubicacion__nombre')
    readonly_fields = ('fecha_inicio',)
    inlines = [ControlEjemplarInline]


@admin.register(ControlEjemplar)
class ControlEjemplarAdmin(admin.ModelAdmin):
    autocomplete_fields = ['inventario', 'recepcion']
    list_display = (
        'get_registro',
        'get_titulo',
        'inventario',
        'resultado',
        'responsable',
        'revisor',
        'fecha_revision',
        'observacion_atendida',
    )
    list_filter = (
        'resultado',
        'observacion_atendida',
        'inventario__ubicacion',
        'responsable',
    )
    search_fields = (
        'recepcion__registro',
        'recepcion__material__titulo',
        'inventario__nombre',
    )

    @admin.display(description='Registro', ordering='recepcion__registro')
    def get_registro(self, obj):
        return obj.recepcion.registro

    @admin.display(description='Título', ordering='recepcion__material__titulo')
    def get_titulo(self, obj):
        return obj.recepcion.material.titulo