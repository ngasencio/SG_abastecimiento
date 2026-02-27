"""
Modelos — App finanzas
Integración DTE/SIGFE, RC y Ley 21.131
"""

from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta


class EstadoFactura(models.TextChoices):
    RECIBIDA                = 'RECIBIDA', 'Recibida'
    PENDIENTE_RC            = 'PENDIENTE_RC', 'Pendiente Recepción Conforme'
    RC_EMITIDA              = 'RC_EMITIDA', 'Recepción Conforme Emitida'
    PENDIENTE_PAGO          = 'PENDIENTE_PAGO', 'Pendiente de Pago'
    PAGADA                  = 'PAGADA', 'Pagada'
    RECHAZADA               = 'RECHAZADA', 'Rechazada'
    VENCIDA                 = 'VENCIDA', 'Vencida (incumplimiento Ley 21.131)'


class Factura(models.Model):
    numero_factura          = models.CharField(max_length=100)
    folio_dte               = models.CharField(max_length=100, blank=True)
    proveedor_nombre        = models.CharField(max_length=300)
    proveedor_rut           = models.CharField(max_length=15)
    monto_neto              = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    iva                     = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    monto_total             = models.DecimalField(max_digits=18, decimal_places=2)
    fecha_emision           = models.DateField()
    fecha_recepcion         = models.DateField(auto_now_add=False)
    fecha_limite_rc         = models.DateField(null=True, blank=True)
    fecha_rc_emitida        = models.DateField(null=True, blank=True)
    fecha_limite_pago       = models.DateField(null=True, blank=True)
    fecha_pago_real         = models.DateField(null=True, blank=True)
    estado                  = models.CharField(
        max_length=20, choices=EstadoFactura.choices,
        default=EstadoFactura.RECIBIDA
    )
    orden_compra_ref        = models.CharField(max_length=100, blank=True)
    contrato_ref            = models.CharField(max_length=100, blank=True)
    fsc_ref                 = models.CharField(max_length=100, blank=True)
    usuario_requirente      = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='facturas_requeridas'
    )
    responsable_pago        = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='facturas_a_pagar'
    )
    numero_sigfe            = models.CharField(max_length=100, blank=True)
    alerta_enviada          = models.BooleanField(default=False)
    observaciones           = models.TextField(blank=True)
    creado_en               = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'finanzas_facturas'
        ordering = ['-fecha_recepcion']

    def save(self, *args, **kwargs):
        # Auto calcular plazos según Ley 21.131
        if self.fecha_recepcion and not self.fecha_limite_rc:
            self.fecha_limite_rc = self.fecha_recepcion + timedelta(
                days=settings.PLAZO_RECEPCION_CONFORME_DIAS
            )
        if self.fecha_recepcion and not self.fecha_limite_pago:
            self.fecha_limite_pago = self.fecha_recepcion + timedelta(
                days=settings.PLAZO_PAGO_PROVEEDOR_DIAS
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Factura {self.numero_factura} — {self.proveedor_nombre}"

    @property
    def dias_para_vencer(self):
        if self.fecha_limite_pago:
            return (self.fecha_limite_pago - timezone.now().date()).days
        return None

    @property
    def cumple_ley_pago_oportuno(self):
        if self.fecha_pago_real and self.fecha_limite_pago:
            return self.fecha_pago_real <= self.fecha_limite_pago
        return None
