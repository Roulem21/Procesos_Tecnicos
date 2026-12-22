from django.contrib import admin
from django.urls import path
from .import views


app_name = 'procesos'

urlpatterns = [
    path('clasificacion/', views.lista_clasificacion, name='lista_clasificacion'),
    path('clasificacion/<int:recepcion_pk>/', views.clasificar_material, name='clasificar_material'),
    path('catalogacion/', views.lista_catalogacion, name='lista_catalogacion'),
    path('catalogacion/<int:recepcion_pk>/', views.catalogar_material, name='catalogar_material'),
    path('etiquetas/', views.lista_etiquetas, name='lista_etiquetas'),
    path('etiquetas/exportar-xlsx/', views.exportar_etiquetas_xlsx, name='exportar_etiquetas_xlsx'),
    path('etiquetas/exportar-docx/', views.exportar_etiquetas_docx, name='exportar_etiquetas_docx'),
]

