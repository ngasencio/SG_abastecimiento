"""
Modelos — App contratos
Gestión de Contratos, Garantías y Multas
"""

from django.db import models
from django.conf import settings
from django.utils import timezone


class EstadoContrato(models.TextChoices):
    VIGENTE     = 'VIGENTE', 'Vigente'
    VENCIDO     = 'VENCIDO', 'Vencido'
    RENOVADO    = 'RENOVADO', 'Renovado'
    RESCINDIDO  = 'RESCINDIDO', 'Rescindido'
    EN_PROCESO  = 'EN_PROCESO', 'En Proceso de Renovación'


class Contrato(models.Model):
    numero_contrato     = models.CharField(max_length=100, unique=True)
    nombre_contrato     = models.CharField(max_length=300)
    proveedor_nombre    = models.CharField(max_length=300)
    proveedor_rut       = models.CharField(max_length=15, blank=True)
    monto_total         = models.DecimalField(max_digits=20, decimal_places=2)
    saldo               = models.DecimalField(max_digits=20, decimal_places=2)
    moneda              = models.CharField(max_length=5, default='CLP')
    vigencia_inicio     = models.DateField()
    vigencia_fin        = models.DateField()
    estado              = models.CharField(
        max_length=15, choices=EstadoContrato.choices,
        default=EstadoContrato.VIGENTE
    )
    objeto_contrato     = models.TextField()
    numero_licitacion   = models.CharField(max_length=100, blank=True)
    id_mercado_publico  = models.CharField(max_length=100, blank=True)
    responsable         = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='contratos_responsable'
    )
    # Alertas
    alerta_vencimiento_enviada  = models.BooleanField(default=False)
    alerta_saldo_enviada        = models.BooleanField(default=False)
    fecha_alerta_vencimiento    = models.DateField(null=True, blank=True)
    fecha_alerta_saldo          = models.DateField(null=True, blank=True)

    creado_en           = models.DateTimeField(auto_now_add=True)
    actualizado_en      = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contratos'
        verbose_name = 'Contrato'
        verbose_name_plural = 'Contratos'
        ordering = ['-vigencia_fin']

    def __str__(self):
        return f"{self.numero_contrato} — {self.nombre_contrato}"

    @property
    def porcentaje_saldo(self):
        if self.monto_total > 0:
            return (self.saldo / self.monto_total) * 100
        return 0

    @property
    def dias_para_vencer(self):
        delta = self.vigencia_fin - timezone.now().date()
        return delta.days

    @property
    def alerta_saldo_activa(self):
        return self.porcentaje_saldo < settings.ALERTA_SALDO_CONTRATO_PORCENTAJE

    @property
    def alerta_vencimiento_activa(self):
        return self.dias_para_vencer <= (settings.ALERTA_CONTRATO_MESES * 30)


class TipoGarantia(models.TextChoices):
    BOLETA_SERIEDAD         = 'BOLETA_SERIEDAD', 'Boleta de Garantía — Seriedad'
    BOLETA_FIEL_CUMPLIMIENTO = 'BOLETA_FIEL', 'Boleta de Garantía — Fiel Cumplimiento'
    POLIZA                  = 'POLIZA', 'Póliza de Seguro'
    VALE_VISTA              = 'VALE_VISTA', 'Vale Vista'
    DEPOSITO                = 'DEPOSITO', 'Depósito a Plazo'


class Garantia(models.Model):
    contrato        = models.ForeignKey(
        Contrato, on_delete=models.CASCADE, related_name='garantias'
    )
    tipo            = models.CharField(max_length=30, choices=TipoGarantia.choices)
    institucion     = models.CharField(max_length=200)
    numero          = models.CharField(max_length=100, blank=True)
    monto           = models.DecimalField(max_digits=16, decimal_places=2)
    moneda          = models.CharField(max_length=5, default='CLP')
    fecha_emision   = models.DateField()
    fecha_vencimiento = models.DateField()
    glosa           = models.TextField(blank=True)
    estado          = models.CharField(
        max_length=20, default='VIGENTE',
        choices=[('VIGENTE', 'Vigente'), ('VENCIDA', 'Vencida'), ('DEVUELTA', 'Devuelta'), ('EJECUTADA', 'Ejecutada')]
    )
    archivo_pdf     = models.FileField(upload_to='garantias/', null=True, blank=True)
    alerta_enviada  = models.BooleanField(default=False)
    creado_en       = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'contratos_garantias'
        verbose_name = 'Garantía'
        verbose_name_plural = 'Garantías'

    def __str__(self):
        return f"{self.get_tipo_display()} — {self.contrato.numero_contrato}"


class EstadoMulta(models.TextChoices):
    INFORME_PENDIENTE   = 'INFORME_PENDIENTE', 'Informe de Incumplimiento Pendiente'
    EN_REVISION         = 'EN_REVISION', 'En Revisión'
    NOTIFICADA          = 'NOTIFICADA', 'Notificada al Proveedor'
    RESUELTA            = 'RESUELTA', 'Resuelta — Pagada'
    APELADA             = 'APELADA', 'Apelada por Proveedor'
    SIN_EFECTO          = 'SIN_EFECTO', 'Dejada Sin Efecto'


class Multa(models.Model):
    contrato            = models.ForeignKey(
        Contrato, on_delete=models.CASCADE, related_name='multas'
    )
    motivo              = models.TextField()
    monto               = models.DecimalField(max_digits=16, decimal_places=2)
    porcentaje_multa    = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    fecha_incumplimiento = models.DateField()
    estado              = models.CharField(
        max_length=20, choices=EstadoMulta.choices,
        default=EstadoMulta.INFORME_PENDIENTE
    )
    numero_resolucion   = models.CharField(max_length=100, blank=True)
    fecha_resolucion    = models.DateField(null=True, blank=True)
    observaciones       = models.TextField(blank=True)
    registrado_por      = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    creado_en           = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'contratos_multas'
        verbose_name = 'Multa'
        verbose_name_plural = 'Multas'
