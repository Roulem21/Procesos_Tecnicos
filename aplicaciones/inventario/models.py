from django.db import models
from django.utils import timezone
# Create your models here.



class Ubicacion(models.Model):
    nombre = models.CharField('Ubicación', max_length=150, unique=True)  # Ej: "Piso 1", "Piso 2 - Sala General"

    class Meta:
        verbose_name = "Ubicación"
        verbose_name_plural = "Ubicaciones"
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class LoteModificacion(models.Model):
    personal = models.ForeignKey("personal.Personal", on_delete=models.PROTECT, verbose_name="Responsable")
    fecha = models.DateTimeField('Fecha', auto_now_add=True)
    descripcion = models.CharField('Descripción', max_length=255)
    cantidad_afectada = models.PositiveIntegerField('Cantidad afectada', default=0)

    class Meta:
        verbose_name = "Lote de Modificación"
        verbose_name_plural = "Lotes de Modificación"
        ordering = ['-fecha']

    def __str__(self):
        return f"Lote #{self.id} - {self.descripcion} ({self.fecha:%d/%m/%Y})"


class HistorialUbicacion(models.Model):
    recepcion = models.ForeignKey(
        "adquisiciones.RecepcionMaterial",
        on_delete=models.CASCADE,
        related_name="historial_ubicaciones",
        verbose_name="Registro"
    )
    ubicacion = models.ForeignKey(Ubicacion, on_delete=models.PROTECT, verbose_name="Ubicación")
    personal = models.ForeignKey("personal.Personal", on_delete=models.PROTECT, verbose_name="Responsable")
    lote = models.ForeignKey(LoteModificacion, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Lote")
    fecha_asignacion = models.DateTimeField('Fecha asignación', default=timezone.now)
    fecha_fin = models.DateTimeField('Fecha fin', null=True, blank=True)  # NULL indica ubicación actual

    class Meta:
        verbose_name = "Historial de Ubicación"
        verbose_name_plural = "Historiales de Ubicación"
        indexes = [
            models.Index(fields=["recepcion", "fecha_fin"]),
        ]

    def __str__(self):
        return f"{self.recepcion.registro} -> {self.ubicacion} ({self.fecha_asignacion:%d/%m/%Y})"


class SesionInventario(models.Model):
    class EstadoSesion(models.TextChoices):
        EN_PROCESO = "EN_PROCESO", "En proceso"
        CERRADO = "CERRADO", "Cerrado"

    ubicacion = models.ForeignKey(
        Ubicacion,
        on_delete=models.PROTECT,
        related_name="sesiones_inventario",
        verbose_name="Ubicación"
    )
    personal = models.ForeignKey("personal.Personal", on_delete=models.PROTECT, verbose_name="Responsable")
    nombre = models.CharField('Nombre de sesión', max_length=150)  # Ej: "Inventario Piso 2 - Dic 2026"
    fecha_inicio = models.DateTimeField('Fecha inicio', auto_now_add=True)
    fecha_cierre = models.DateTimeField('Fecha cierre', null=True, blank=True)
    estado = models.CharField(
        'Estado',
        max_length=20,
        choices=EstadoSesion.choices,
        default=EstadoSesion.EN_PROCESO
    )

    class Meta:
        verbose_name = "Sesión de Inventario"
        verbose_name_plural = "Sesiones de Inventario"
        ordering = ['-fecha_inicio']

    def __str__(self):
        return f"{self.nombre} - {self.ubicacion} [{self.get_estado_display()}]"


class ControlEjemplar(models.Model):
    class ResultadoControl(models.TextChoices):
        ENCONTRADO = "ENCONTRADO", "Encontrado en su piso"
        TRASLADADO_DETECTADO = "TRASLADADO_DETECTADO", "Escaneado aquí, pero figuraba en otro piso"
        FALTANTE_MOVIDO = "FALTANTE_MOVIDO", "No escaneado (tiene movimiento registrado a otro piso)"
        FALTANTE_PERDIDO = "FALTANTE_PERDIDO", "No escaneado (sin movimiento registrado)"

    inventario = models.ForeignKey(
        SesionInventario,
        on_delete=models.CASCADE,
        related_name="controles",
        verbose_name="Sesión de inventario"
    )
    recepcion = models.ForeignKey(
        "adquisiciones.RecepcionMaterial",
        on_delete=models.CASCADE,
        related_name="controles_inventario",
        verbose_name="Registro"
    )
    responsable = models.ForeignKey(
        "personal.Personal",
        on_delete=models.PROTECT,
        related_name="controles_responsable",
        verbose_name="Responsable"
    )
    revisor = models.ForeignKey(
        "personal.Personal",
        on_delete=models.PROTECT,
        related_name="controles_revisor",
        verbose_name="Revisor",
        null=True,
        blank=True
    )
    fecha_revision = models.DateTimeField('Fecha revisión', default=timezone.now)
    fecha_activacion = models.DateField('Fecha activación', null=True, blank=True)
    fecha_cierre = models.DateField('Fecha cierre', null=True, blank=True)
    resultado = models.CharField('Resultado', max_length=30, choices=ResultadoControl.choices)
    observacion = models.TextField('Observación', blank=True, default="")
    observacion_atendida = models.BooleanField('Observación atendida', default=False)

    class Meta:
        verbose_name = "Control de Ejemplar"
        verbose_name_plural = "Controles de Ejemplares"
        unique_together = ("inventario", "recepcion")

    def __str__(self):
        return f"{self.recepcion.registro} - {self.get_resultado_display()}"