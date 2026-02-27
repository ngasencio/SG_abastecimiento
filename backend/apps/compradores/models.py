"""
Modelos — App compradores
Panel del Comprador + Integración API Mercado Público
"""

from django.db import models
from django.conf import settings
from apps.requerimientos_fsc.models import FormularioSolicitudCompra


class EstadoCompraMP(models.TextChoices):
    PENDIENTE           = 'PENDIENTE', 'Pendiente de Publicación'
    PUBLICADA           = 'PUBLICADA', 'Publicada en MP'
    EN_EVALUACION       = 'EN_EVALUACION', 'En Evaluación de Ofertas'
    ADJUDICADA          = 'ADJUDICADA', 'Adjudicada'
    DESIERTA            = 'DESIERTA', 'Desierta'
    REVOCADA            = 'REVOCADA', 'Revocada'
    SUSPENDIDA          = 'SUSPENDIDA', 'Suspendida'
    ORDEN_EMITIDA       = 'ORDEN_EMITIDA', 'Orden de Compra Emitida'
    COMPLETADA          = 'COMPLETADA', 'Completada'


class GestionCompra(models.Model):
    """
    Panel del comprador: vincula FSC con proceso en Mercado Público.
    """
    fsc                     = models.OneToOneField(
        FormularioSolicitudCompra, on_delete=models.CASCADE,
        related_name='gestion_compra'
    )
    comprador               = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='gestiones_compra'
    )

    # Vínculo con Mercado Público
    id_mp                   = models.CharField(
        max_length=100, blank=True,
        help_text='ID del proceso en Mercado Público (ej. 750247-6-LP24)'
    )
    codigo_licitacion_mp    = models.CharField(max_length=100, blank=True)
    url_licitacion_mp       = models.URLField(max_length=500, blank=True)
    estado_mp               = models.CharField(
        max_length=20, choices=EstadoCompraMP.choices,
        default=EstadoCompraMP.PENDIENTE
    )
    ultima_sincronizacion   = models.DateTimeField(null=True, blank=True)
    datos_mp_json           = models.JSONField(default=dict, blank=True,
                                help_text='Datos crudos de la API de Mercado Público')

    # Estado interno
    estado_interno          = models.CharField(max_length=200, blank=True)
    observaciones_comprador = models.TextField(blank=True)
    numero_orden_compra     = models.CharField(max_length=100, blank=True)
    proveedor_adjudicado    = models.CharField(max_length=300, blank=True)
    monto_adjudicado        = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)

    fecha_publicacion_mp    = models.DateField(null=True, blank=True)
    fecha_cierre_mp         = models.DateField(null=True, blank=True)
    fecha_adjudicacion_mp   = models.DateField(null=True, blank=True)

    creado_en               = models.DateTimeField(auto_now_add=True)
    actualizado_en          = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'compradores_gestiones'
        verbose_name = 'Gestión de Compra'
        verbose_name_plural = 'Gestiones de Compra'
        ordering = ['-creado_en']

    def __str__(self):
        return f"Compra FSC-{self.fsc.folio} — {self.id_mp or 'Sin ID-MP'}"


class HitoCompraMP(models.Model):
    """Hitos sincronizados desde la API de Mercado Público."""
    gestion         = models.ForeignKey(GestionCompra, on_delete=models.CASCADE, related_name='hitos')
    nombre_hito     = models.CharField(max_length=200)
    fecha_estimada  = models.DateField(null=True, blank=True)
    fecha_real      = models.DateField(null=True, blank=True)
    completado      = models.BooleanField(default=False)
    descripcion     = models.TextField(blank=True)

    class Meta:
        db_table = 'compradores_hitos_mp'
        ordering = ['fecha_estimada']

    def __str__(self):
        return f"{self.nombre_hito} — {self.gestion}"


class HistorialEstadoCompra(models.Model):
    """Registro histórico de todos los cambios de estado de una compra."""
    gestion         = models.ForeignKey(GestionCompra, on_delete=models.CASCADE, related_name='historial')
    estado_anterior = models.CharField(max_length=100)
    estado_nuevo    = models.CharField(max_length=100)
    descripcion     = models.TextField(blank=True)
    usuario         = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    fecha           = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'compradores_historial_estados'
        ordering = ['-fecha']

    def __str__(self):
        return f"{self.gestion} → {self.estado_nuevo} ({self.fecha.strftime('%d/%m/%Y')})"
