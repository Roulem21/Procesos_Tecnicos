from django.db import models
from django.conf import settings
from django.utils import timezone
from aplicaciones.catalogo.models import Material


# Create your models here.   


class TipoIngreso(models.Model):
    nombre = models.CharField('Tipo de Ingreso',max_length=100, unique=True)  # Compra, Donación, Canje, Re-ingreso, Reposición

    class Meta:
        verbose_name = "Tipo de Ingreso"
        verbose_name_plural = "Tipos de Ingreso"

    def __str__(self):
        return self.nombre


class Presupuesto(models.Model):
    nombre = models.CharField('Presupuesto',max_length=150, unique=True)  # Ej: Arquitectura, Biblioteca, No Aplica

    class Meta:
        verbose_name = "Presupuesto Afectado"
        verbose_name_plural = "Presupuestos Afectados"

    def __str__(self):
        return self.nombre



class DocumentoIngreso(models.Model):
    nombre = models.CharField('Documento Ingreso',max_length=100, unique=True)  # Ej: Boleta, Cargo, Carta de donación, Factura

    class Meta:
        verbose_name = "Documento de Ingreso"
        verbose_name_plural = "Documentos de Ingreso"

    def __str__(self):
        return self.nombre


class RecepcionMaterial(models.Model):
    # Vínculo con la Lista de Llegada (trae Título, Autor(es), Tipo de Material y Procedencia)
    material = models.ForeignKey(Material,on_delete=models.PROTECT,related_name='recepciones',verbose_name='Material (Lista de Llegada)',
               limit_choices_to={'estado': Material.EstadoLlegada.ACEPTADO})

    # Identificador único correlativo (Koha / Código de barras)
    registro = models.CharField('Registro',max_length=50,unique=True,db_index=True)
    isbn = models.CharField('ISBN',max_length=50,blank=True,default='NO APLICA')
    tipo_ingreso = models.ForeignKey(TipoIngreso,on_delete=models.PROTECT,related_name='recepciones',verbose_name='Tipo de ingreso' )
    presupuesto = models.ForeignKey(Presupuesto, on_delete=models.PROTECT,related_name='recepciones',verbose_name='Presupuesto afectado',blank=True,null=True)
    documento_ingreso = models.ForeignKey(DocumentoIngreso,on_delete=models.PROTECT,related_name='recepciones',verbose_name='Documento de ingreso', blank=True,
                        null=True)
    n_solicitud_compra = models.CharField('N° Solicitud de compra', max_length=100,blank=True, default='NO APLICA')
    n_documento = models.CharField('N° Documento', max_length=150,blank=True,default='NO APLICA')
    costo = models.DecimalField('Costo S/',max_digits=10,decimal_places=2,default=0.00 )
    observacion_ingreso = models.TextField('Observación ingreso',blank=True,null=True)
    fecha_ingreso = models.DateField('Fecha de recepción', default=timezone.now)
    personal_ingreso = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='ingresos_registrados',verbose_name='Registrado por',
                        blank=True,null=True)

    class Meta:
        verbose_name = 'Recepción / Ingreso de Material'
        verbose_name_plural = 'Recepciones / Ingresos de Material'
        ordering = ['-registro']

    def __str__(self):
        titulo = self.material.titulo if self.material_id else 'Sin material'
        return f"{self.registro} - {titulo}"



class Ejemplar(models.Model):
    class EstadoFlujo(models.TextChoices):
        INGRESO = 'ING', '1. Ingreso'
        FORRADO = 'FOR', '2. Forrado / Sellado'
        PROCESO = 'PRO', '3. Proceso Técnico (Clasificación/Catalogación)'
        ETIQUETADO = 'ETI', '4. Etiquetado'
        SALIDA = 'SAL', '5. En Salida / Revisión'
        DISPONIBLE = 'DIS', '6. Disponible / Activado en Koha'

    # Vínculo 1 a 1 con el registro de Ingreso (no duplica el número de registro)
    recepcion = models.OneToOneField('adquisiciones.RecepcionMaterial',on_delete=models.CASCADE,related_name='ejemplar',verbose_name='Registro de Ingreso')
    estado_actual = models.CharField('Ubicación / Etapa actual',max_length=3,choices=EstadoFlujo.choices,default=EstadoFlujo.INGRESO,db_index=True
    )

    # Datos que se llenan conforme avanza (como en tus hojas Proceso y Salida)
    ubicacion_fisica = models.CharField('Ubicación en sala', max_length=100, blank=True, null=True)
    codigo_drive = models.CharField('Signatura / Código', max_length=100, blank=True, null=True)

    # Control de fechas por etapa (para métricas como tu hoja Report)
    fecha_forrado = models.DateField('Fecha forrado', blank=True, null=True)
    fecha_proceso = models.DateField('Fecha proceso técnico', blank=True, null=True)
    fecha_etiquetado = models.DateField('Fecha etiquetado', blank=True, null=True)
    fecha_salida = models.DateField('Fecha salida / activación', blank=True, null=True)

    observaciones_flujo = models.TextField('Observaciones de seguimiento', blank=True, null=True)
    actualizado_en = models.DateTimeField('Último movimiento', auto_now=True)

    class Meta:
        verbose_name = 'Ejemplar (Seguimiento de Flujo)'
        verbose_name_plural = 'Ejemplares (Seguimiento de Flujo)'
        ordering = ['-recepcion__registro']

    def __str__(self):
        return f"{self.recepcion.registro} - {self.recepcion.material.titulo} [{self.get_estado_actual_display()}]"