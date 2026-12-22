from django.contrib import admin
from django.urls import path
from .import views
#from .import views

app_name = 'adquisiciones'

urlpatterns = [
    path('', views.lista_recepciones, name='lista'),
    path('nuevo/', views.crear_recepcion, name='crear'),
    path('<int:pk>/editar/', views.editar_recepcion, name='editar'),
    path('tesis/nuevo/', views.crear_tesis, name='crear_tesis'),
    path('tesis/<int:pk>/editar/', views.editar_tesis, name='editar_tesis'),
]
