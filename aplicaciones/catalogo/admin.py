from django.contrib import admin
from .models import *

class MaterialAutorInline(admin.TabularInline):
    model = MaterialAutor
    extra = 1
    autocomplete_fields = ['autor']  # Búsqueda rápida de autores

@admin.register(Autor)
class AutorAdmin(admin.ModelAdmin):
    list_display = ('apellidos', 'nombres', 'tipo_autor')
    search_fields = ('apellidos', 'nombres')  # Necesario para el autocomplete
    list_filter = ('tipo_autor',)

@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    fields = (
        'titulo',
        'autores',
        'tipo_material',
        'anio',
        'estado',
        'procedencia',
        'fecha_recepcion',
        'observaciones',
    )
    autocomplete_fields = ['autores']
    list_display = ('id', 'titulo', 'tipo_material', 'anio', 'estado', 'procedencia')
    search_fields = ('titulo', 'procedencia', 'autores__apellidos', 'autores__nombres')
    search_fields = ('titulo', 'procedencia')
    list_filter = ('estado', 'tipo_material', 'procedencia')
    
admin.site.register(Coleccion)
admin.site.register(TipoMaterial)
admin.site.register(Idioma)