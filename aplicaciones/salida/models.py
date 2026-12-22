from django.db import models
from django.utils import timezone
# Create your models here.



class SalidaMaterial(models.Model):
    class EstadoObservacion(models.TextChoices):
        PENDIENTE = "PENDIENTE", "Pendiente"
        CORREGIDO = "CORREGIDO", "Corregido"
        ATENDIDO = "ATENDIDO", "Atendido"

    # Enlace 1 a 1 con el código de barras de Ingreso
    recepcion = models.OneToOneField(
        "adquisiciones.RecepcionMaterial",
        on_delete=models.CASCADE,
        related_name="salida",
        verbose_name="Registro"
    )

    # Preparación de salida del área de Procesos Técnicos
    salida_por = models.ForeignKey(
        "personal.Personal",
        on_delete=models.PROTECT,
        related_name="salidas_realizadas",
        verbose_name="Salida por"
    )
    fecha_salida = models.DateField('Fecha de salida', default=timezone.localdate)

    # Control de calidad / Revisión
    revision_por = models.ForeignKey(
        "personal.Personal",
        on_delete=models.PROTECT,
        related_name="salidas_revisadas",
        verbose_name="Revisión por",
        null=True,
        blank=True
    )
    fecha_revision = models.DateField('Fecha de revisión', null=True, blank=True)

    # Puesta en circulación en sistema bibliotecario
    fecha_activacion = models.DateField('Fecha de activación', null=True, blank=True)

    # Gestión de incidencias
    observacion = models.TextField('Observación', blank=True, default="")
    observacion_atendida = models.CharField(
        'Observación atendida',
        max_length=20,
        choices=EstadoObservacion.choices,
        blank=True,
        default=""
    )

    class Meta:
        verbose_name = "Salida de Material"
        verbose_name_plural = "Salidas de Materiales"
        ordering = ['-fecha_salida', '-id']

    def __str__(self):
        return f"{self.recepcion.registro} - {self.recepcion.material.titulo}"

    def save(self, *args, **kwargs):
        # Si hay observación pero no estado, marcarla automáticamente como PENDIENTE
        if self.observacion.strip() and not self.observacion_atendida:
            self.observacion_atendida = self.EstadoObservacion.PENDIENTE

        super().save(*args, **kwargs)

        # Al activar el ejemplar, registrar su ubicación inicial vigente en Inventario
        if self.fecha_activacion:
            self._sincronizar_ubicacion_inventario()

    def _sincronizar_ubicacion_inventario(self):
        from aplicaciones.inventario.models import HistorialUbicacion

        proceso = getattr(self.recepcion, "proceso", None)
        ubicacion = getattr(proceso, "ubicacion", None) if proceso else None

        if not ubicacion:
            return

        # Si aún no tiene una ubicación vigente en Inventario, crearla
        ya_tiene_vigente = HistorialUbicacion.objects.filter(
            recepcion=self.recepcion,
            fecha_fin__isnull=True
        ).exists()

        if not ya_tiene_vigente:
            responsable = self.revision_por or self.salida_por
            HistorialUbicacion.objects.create(
                recepcion=self.recepcion,
                ubicacion=ubicacion,
                personal=responsable,
                fecha_asignacion=timezone.now(),
            )