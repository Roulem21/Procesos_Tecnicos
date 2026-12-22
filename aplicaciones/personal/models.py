from django.db import models

# Create your models here.


class Personal(models.Model):
    nombre = models.CharField('Nombres',max_length=50) #blank=True, puede enviar un campo en blanco
    apellidos = models.CharField('Apellidos',max_length=100) #unique=True, no se repite este campo en otros registros
    activo = models.BooleanField('Activo',default=True) #editable =False, no permite editar este campo

    class Meta:
        verbose_name = "Personal"
        verbose_name_plural = "Personal"

    def __str__(self):
        return str(self.id) + '-' + self.nombre + '-' + self.apellidos