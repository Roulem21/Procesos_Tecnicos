from django.contrib import admin
from django.urls import path
from .import views

app_name = 'catalogo'

urlpatterns = [
    path('material/crear-rapido/', views.crear_material_popup, name='crear_material_rapido'),
    path('autor/buscar/', views.buscar_autores, name='buscar_autores'),
    path('autor/crear-rapido/', views.crear_autor_popup, name='crear_autor_rapido'),
]