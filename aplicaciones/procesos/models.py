from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone





class Proceso(models.Model):
    recepcion = models.OneToOneField(
        "adquisiciones.RecepcionMaterial",
        on_delete=models.CASCADE,
        related_name="proceso",
        verbose_name="Registro de Ingreso"
    )

    # ==========================================================
    # BLOQUE 1: LLENA LA CLASIFICADORA
    # ==========================================================
    fecha_clasifica = models.DateField('Fecha Clasifica', default=timezone.now)
    clasifica = models.ForeignKey(
        "personal.Personal",
        on_delete=models.PROTECT,
        related_name="procesos_clasificados",
        verbose_name="Clasifica",
        null=True,
        blank=True
    )
    ps = models.CharField('PS', max_length=50, blank=True, default="")
    dewey = models.CharField('Dewey', max_length=100, blank=True, default="")

    # ==========================================================
    # BLOQUE 2: LLENA LA CATALOGADORA
    # ==========================================================
    notacion_interna = models.CharField('Notación Interna', max_length=100, blank=True, default="")
    codigo_drive = models.CharField(
        'Código Drive',
        max_length=150,
        unique=True,
        null=True,
        blank=True,
        db_index=True
    )
    idioma = models.ForeignKey(
        "catalogo.Idioma",
        on_delete=models.PROTECT,
        related_name="procesos",
        verbose_name="Idioma",
        null=True,
        blank=True
    )
    cataloga = models.ForeignKey(
        "personal.Personal",
        on_delete=models.PROTECT,
        related_name="procesos_catalogados",
        verbose_name="Cataloga",
        null=True,
        blank=True
    )
    fecha_cataloga = models.DateField('Fecha Cataloga', null=True, blank=True)
    ubicacion = models.ForeignKey("inventario.Ubicacion",
        on_delete=models.PROTECT,
        related_name="procesos",
        verbose_name="Ubicación",
        null=True,
        blank=True
    )
    coleccion = models.ForeignKey("catalogo.Coleccion",
        on_delete=models.PROTECT,
        related_name="procesos",
        verbose_name="Colección",
        null=True,
        blank=True
    )
    observacion_proceso = models.TextField('Observación Proceso', blank=True, default="")
    fecha_etiqueta = models.DateField('Fecha Etiqueta', null=True, blank=True)
    observacion_atendida = models.CharField('Observación Atendida', max_length=150, blank=True, default="")

    class Meta:
        verbose_name = "Proceso Técnico"
        verbose_name_plural = "Procesos Técnicos"
        ordering = ['-recepcion__registro']

    def generar_codigo_drive(self):
        partes = [p.strip() for p in (self.ps, self.dewey, self.notacion_interna) if p and p.strip()]
        return " ".join(partes) if partes else None

    def clean(self):
        super().clean()
        codigo_generado = self.generar_codigo_drive()
        self.codigo_drive = codigo_generado
        if codigo_generado:
            existe = Proceso.objects.filter(codigo_drive__iexact=codigo_generado).exclude(pk=self.pk).first()
            if existe:
                raise ValidationError({
                    'notacion_interna': f"El Código Drive '{codigo_generado}' ya está asignado al Registro {existe.recepcion.registro}. Debe ser único."
                })

    def save(self, *args, **kwargs):
        self.codigo_drive = self.generar_codigo_drive()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.recepcion.registro} - {self.recepcion.material.titulo}"