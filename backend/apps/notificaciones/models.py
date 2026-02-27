"""
Modelos — App notificaciones
"""

from django.db import models
from django.conf import settings


class TipoNotificacion(models.TextChoices):
    FSC_VALIDACION          = 'FSC_VALIDACION', 'FSC pendiente de validación'
    FSC_APROBADO            = 'FSC_APROBADO', 'FSC aprobado'
    FSC_RECHAZADO           = 'FSC_RECHAZADO', 'FSC rechazado'
    FSC_DERIVADO            = 'FSC_DERIVADO', 'FSC derivado a comprador'
    CONTRATO_VENCIMIENTO    = 'CONTRATO_VENCIMIENTO', 'Contrato próximo a vencer'
    CONTRATO_SALDO          = 'CONTRATO_SALDO', 'Contrato con saldo crítico'
    GARANTIA_VENCIMIENTO    = 'GARANTIA_VENCIMIENTO', 'Garantía próxima a vencer'
    BODEGA_RECEPCION        = 'BODEGA_RECEPCION', 'Recepción en bodega'
    PAGO_PLAZO              = 'PAGO_PLAZO', 'Plazo de pago próximo a vencer'
    RC_PLAZO                = 'RC_PLAZO', 'Plazo de Recepción Conforme'
    AUSENCIA_INICIO         = 'AUSENCIA_INICIO', 'Inicio de ausencia registrada'
    RECLAMO_MP              = 'RECLAMO_MP', 'Reclamo en Mercado Público'
    DIP_ACTUALIZACION       = 'DIP_ACTUALIZACION', 'DIP requiere actualización'


class Notificacion(models.Model):
    destinatario    = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='notificaciones'
    )
    tipo            = models.CharField(max_length=30, choices=TipoNotificacion.choices)
    titulo          = models.CharField(max_length=300)
    mensaje         = models.TextField()
    referencia_id   = models.IntegerField(null=True, blank=True)
    referencia_tipo = models.CharField(max_length=50, blank=True)
    leida           = models.BooleanField(default=False)
    enviada_email   = models.BooleanField(default=False)
    fecha_envio_email = models.DateTimeField(null=True, blank=True)
    creado_en       = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notificaciones'
        ordering = ['-creado_en']
        verbose_name = 'Notificación'
        verbose_name_plural = 'Notificaciones'

    def __str__(self):
        return f"[{self.get_tipo_display()}] → {self.destinatario.nombre_completo}"
