from django.db import models
from django.utils import timezone

# Create your models here.



class Coleccion(models.Model):
    nombre = models.CharField('Colección',max_length=150, unique=True)
    nombre_etiqueta = models.CharField('Nombre Corto', max_length=30, blank=True, null=True)

    class Meta:
        verbose_name = "Colección"
        verbose_name_plural = "Colecciones"

    def __str__(self):
        return str(self.id) + '-' + self.nombre


class TipoMaterial(models.Model):
    nombre = models.CharField('Tipo de material',max_length=100, unique=True)

    class Meta:
        verbose_name = "Tipo de Material"
        verbose_name_plural = "Tipos de Material"

    def __str__(self):
        return self.nombre


class Autor(models.Model):

    class TipoAutor(models.TextChoices):
        PERSONAL = 'PER', 'Personal'
        INSTITUCIONAL = 'INS', 'Institucional'

    tipo_autor = models.CharField(max_length=3,choices=TipoAutor.choices,default=TipoAutor.PERSONAL,verbose_name='Tipo de Autor')
    apellidos = models.CharField(max_length=150,verbose_name='Apellidos / Nombre Institucional')
    nombres = models.CharField(max_length=150,blank=True,null=True,verbose_name='Nombres')

    class Meta:
        verbose_name = 'Autor'
        verbose_name_plural = 'Autores'
        ordering = ['apellidos', 'nombres']

    def __str__(self):
        if self.tipo_autor == self.TipoAutor.PERSONAL and self.nombres:
            return f"{self.apellidos}, {self.nombres}"
        return self.apellidos

class Idioma(models.Model):
    nombre = models.CharField('Idioma',max_length=100, unique=True)

    class Meta:
        verbose_name = "Idioma"
        verbose_name_plural = "Idiomas"

    def __str__(self):
        return str(self.id) + '-' + self.nombre


class Material(models.Model):
    class EstadoLlegada(models.TextChoices):
        PENDIENTE = 'PEN', 'Pendiente de evaluación'
        ACEPTADO = 'ACE', 'Aceptado (Pasa a Ingreso)'
        RECHAZADO = 'REC', 'No ingresa / Rechazado'

    titulo = models.CharField('Título', max_length=300)
    autores = models.ManyToManyField(Autor, related_name="materiales") # O mantener M2M si prefieres
    tipo_material = models.ForeignKey(TipoMaterial, on_delete=models.PROTECT, related_name="materiales")
    anio = models.PositiveIntegerField('Año', null=True, blank=True)
    estado = models.CharField('Estado', max_length=3,choices=EstadoLlegada.choices,default=EstadoLlegada.PENDIENTE )
    procedencia = models.CharField('Procedencia', max_length=200, blank=True, null=True)
    fecha_recepcion = models.DateField('Fecha de recepción', default=timezone.now)
    observaciones = models.TextField('Observaciones', blank=True, null=True)


    class Meta:
        verbose_name = "Material (Lista de Llegada)"
        verbose_name_plural = "Materiales (Lista de Llegada)"

    def __str__(self):
        autores_str = ", ".join(str(a) for a in self.autores.all()) if self.pk else ""
        autores_txt = autores_str if autores_str else "S/A"
        return f"{self.id} - {self.tipo_material} - {self.titulo} | {autores_txt} ({self.anio or 'S/F'}) [{self.get_estado_display()}]"



class MaterialAutor(models.Model):
    material = models.ForeignKey(Material, on_delete=models.CASCADE)
    autor = models.ForeignKey(Autor, on_delete=models.CASCADE)
    orden_autoria = models.PositiveSmallIntegerField(default=1)

    class Meta:
        unique_together = ("material", "autor")
        ordering = ["orden_autoria"]

    def __str__(self):
        return f"{self.material.titulo} - {self.autor}"

class MaterialIdioma(models.Model):
    material = models.ForeignKey(Material, on_delete=models.CASCADE)
    idioma = models.ForeignKey(Idioma, on_delete=models.CASCADE)

    class Meta:
        unique_together = ("material", "idioma")

    def __str__(self):
        return f"{self.material.titulo} - {self.idioma}"





