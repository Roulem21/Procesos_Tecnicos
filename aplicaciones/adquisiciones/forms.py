from django import forms
from .models import RecepcionMaterial


class RecepcionMaterialForm(forms.ModelForm):
    class Meta:
        model = RecepcionMaterial
        fields = [
            'registro',
            'material',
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
        ]
        widgets = {
            'registro': forms.TextInput(attrs={
                'class': 'scanner-input',
                'placeholder': 'Escanee o escriba el código de barras...'
            }),
            'material': forms.Select(),
            'isbn': forms.TextInput(attrs={'placeholder': 'NO APLICA'}),
            'tipo_ingreso': forms.Select(),
            'presupuesto': forms.Select(),
            'documento_ingreso': forms.Select(),
            'n_solicitud_compra': forms.TextInput(attrs={'placeholder': 'NO APLICA'}),
            'n_documento': forms.TextInput(attrs={'placeholder': 'NO APLICA'}),
            'costo': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
            'fecha_ingreso': forms.DateInput(
                attrs={'type': 'date'},
                format='%Y-%m-%d'
            ),
            'observacion_ingreso': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Ingrese alguna observación si corresponde...'
            }),
            'personal_ingreso': forms.Select(),
        }

class RecepcionTesisForm(forms.ModelForm):
    class Meta:
        model = RecepcionMaterial
        fields = [
            'registro',
            'tipo_ingreso',
            'fecha_ingreso',
        ]
        widgets = {
            'registro': forms.TextInput(attrs={
                'class': 'scanner-input',
                'placeholder': 'Ej: 1090727'
            }),
            'tipo_ingreso': forms.Select(),
            'fecha_ingreso': forms.DateInput(
                attrs={'type': 'date'},
                format='%Y-%m-%d'
            ),
        }