from django import forms
from .models import Proceso


class ClasificacionForm(forms.ModelForm):
    class Meta:
        model = Proceso
        fields = [
            'fecha_clasifica',
            'clasifica',
            'ps',
            'dewey',
        ]
        widgets = {
            'fecha_clasifica': forms.DateInput(
                attrs={'type': 'date'},
                format='%Y-%m-%d'
            ),
            'clasifica': forms.Select(),
            'ps': forms.TextInput(attrs={
                'placeholder': 'Ej: TUD, TSD, TUD-PG, TAD-SE'
            }),
            'dewey': forms.TextInput(attrs={
                'placeholder': 'Ej: 620, 624, 340'
            }),
        }

class CatalogacionForm(forms.ModelForm):
    class Meta:
        model = Proceso
        fields = [
            'notacion_interna',
            'idioma',
            'cataloga',
            'fecha_cataloga',
            'ubicacion',
            'coleccion',
            'observacion_proceso',
            'fecha_etiqueta',
            'observacion_atendida',
        ]
        widgets = {
            'notacion_interna': forms.TextInput(attrs={
                'placeholder': 'Ej: C985.6, .M45'
            }),
            'idioma': forms.Select(),
            'cataloga': forms.Select(),
            'fecha_cataloga': forms.DateInput(
                attrs={'type': 'date'},
                format='%Y-%m-%d'
            ),
            'ubicacion': forms.Select(),
            'coleccion': forms.Select(),
            'observacion_proceso': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Observaciones durante la catalogación...'
            }),
            'fecha_etiqueta': forms.DateInput(
                attrs={'type': 'date'},
                format='%Y-%m-%d'
            ),
            'observacion_atendida': forms.TextInput(attrs={
                'placeholder': 'Detalle de atención / observación resuelta'
            }),
        }