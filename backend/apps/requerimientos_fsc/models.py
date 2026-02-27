"""
Modelos — App requerimientos_fsc
Formularios de Solicitud de Compra
ERP Abastecimiento HSO
"""

from django.db import models
from django.conf import settings
from apps.usuarios.models import Producto


# ─────────────────────────────────────────────
# TIPOS FSC POR MONTO
# ─────────────────────────────────────────────
class TipoFSC(models.TextChoices):
    FSC1 = 'FSC1', 'FSC1 — Menor a 10 UTM (Compra Ágil)'
    FSC2 = 'FSC2', 'FSC2 — 10 a 50 UTM (Convenio Marco)'
    FSC3 = 'FSC3', 'FSC3 — 50 a 100 UTM (Trato Directo)'
    FSC4 = 'FSC4', 'FSC4 — 100 a 500 UTM (Licitación L1)'
    FSC5 = 'FSC5', 'FSC5 — Proyecto de Inversión (>500 UTM)'


class EstadoFSC(models.TextChoices):
    BORRADOR            = 'BORRADOR', 'Borrador'
    PENDIENTE_VALIDACION= 'PENDIENTE_VALIDACION', 'Pendiente Validación Técnica'
    VALIDADO_TECNICO    = 'VALIDADO_TECNICO', 'Validado Técnicamente'
    PENDIENTE_JEFATURA  = 'PENDIENTE_JEFATURA', 'Pendiente Aprobación Jefatura'
    APROBADO_JEFATURA   = 'APROBADO_JEFATURA', 'Aprobado por Jefatura'
    PENDIENTE_FINANZAS  = 'PENDIENTE_FINANZAS', 'Pendiente Revisión Finanzas'
    REVISADO_FINANZAS   = 'REVISADO_FINANZAS', 'Revisado por Finanzas'
    PENDIENTE_AUTORIDAD = 'PENDIENTE_AUTORIDAD', 'Pendiente Autoridad Administrativa'
    AUTORIZADO          = 'AUTORIZADO', 'Autorizado'
    DERIVADO_COMPRADOR  = 'DERIVADO_COMPRADOR', 'Derivado a Comprador'
    EN_PROCESO_COMPRA   = 'EN_PROCESO_COMPRA', 'En Proceso de Compra'
    COMPRADO            = 'COMPRADO', 'Comprado'
    EN_BODEGA           = 'EN_BODEGA', 'Recibido en Bodega'
    ENTREGADO           = 'ENTREGADO', 'Entregado al Requirente'
    RECHAZADO           = 'RECHAZADO', 'Rechazado'
    ANULADO             = 'ANULADO', 'Anulado'


class MecanismoCompra(models.TextChoices):
    CONVENIO_MARCO      = 'CONVENIO_MARCO', 'Convenio Marco'
    LICITACION_PUBLICA  = 'LICITACION_PUBLICA', 'Licitación Pública'
    TRATO_DIRECTO       = 'TRATO_DIRECTO', 'Trato Directo'
    COMPRA_AGIL         = 'COMPRA_AGIL', 'Compra Ágil'
    LICITACION_PRIVADA  = 'LICITACION_PRIVADA', 'Licitación Privada'


class Moneda(models.TextChoices):
    CLP = 'CLP', 'Peso Chileno (CLP)'
    USD = 'USD', 'Dólar Americano (USD)'
    EUR = 'EUR', 'Euro (EUR)'
    UTM = 'UTM', 'UTM'


# ─────────────────────────────────────────────
# FORMULARIO DE SOLICITUD DE COMPRA
# ─────────────────────────────────────────────
class FormularioSolicitudCompra(models.Model):
    # Identificación
    folio               = models.CharField(max_length=30, unique=True, blank=True)
    union_mp            = models.CharField(max_length=100, blank=True,
                            help_text='ID de unión con proceso en Mercado Público')
    anio                = models.IntegerField(default=2026)
    tipo_fsc            = models.CharField(max_length=10, choices=TipoFSC.choices, blank=True)
    estado              = models.CharField(
        max_length=30, choices=EstadoFSC.choices,
        default=EstadoFSC.BORRADOR
    )

    # Solicitante
    usuario_requirente  = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='solicitudes_creadas'
    )
    unidad_requirente   = models.CharField(max_length=200)
    correo_requirente   = models.EmailField()
    encargado           = models.CharField(max_length=200, blank=True)
    jefe_departamento   = models.CharField(max_length=200, blank=True)

    # Descripción del requerimiento
    requerimiento       = models.TextField()
    fecha_entrega_requerida = models.DateField(null=True, blank=True)
    objetivo_compra     = models.TextField()
    especificaciones_tecnicas = models.TextField(blank=True)
    justificacion       = models.TextField(blank=True)

    # Cotización y montos
    cotizacion          = models.CharField(max_length=200, blank=True)
    monto_estimado      = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    moneda              = models.CharField(max_length=10, choices=Moneda.choices, default=Moneda.CLP)
    tipo_monto          = models.CharField(max_length=50, blank=True,
                            help_text='Neto, Bruto, IVA incluido, etc.')

    # Mecanismo de compra (se asigna automáticamente)
    mecanismo_sugerido  = models.CharField(
        max_length=30, choices=MecanismoCompra.choices, blank=True
    )

    # Asociación PAC
    vinculado_pac       = models.BooleanField(default=False)
    id_plan             = models.CharField(max_length=50, blank=True,
                            help_text='ID del Plan Anual de Compras relacionado')

    # Validación técnica
    requiere_validacion_tecnica = models.BooleanField(default=True)
    unidad_validadora   = models.CharField(max_length=30, blank=True,
                            help_text='Se asigna automáticamente según categoría del producto')
    justificacion_no_validacion = models.TextField(blank=True)

    # Financiamiento
    fuente_financiamiento = models.CharField(max_length=200, blank=True)
    item_presupuestario = models.CharField(max_length=100, blank=True)
    folio_requerimiento = models.CharField(max_length=100, blank=True)

    # Seguimiento compra
    comprador           = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='compras_asignadas'
    )
    estado_compra       = models.CharField(max_length=100, blank=True)
    fecha_derivado      = models.DateTimeField(null=True, blank=True)

    # Productos (M2M)
    productos           = models.ManyToManyField(
        Producto, through='FSCProducto', blank=True
    )

    # Fechas de control
    fecha_solicitud     = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'fsc_formularios'
        verbose_name = 'Formulario de Solicitud de Compra'
        verbose_name_plural = 'Formularios de Solicitud de Compra'
        ordering = ['-fecha_solicitud']

    def __str__(self):
        return f"FSC-{self.folio} ({self.get_estado_display()})"

    def save(self, *args, **kwargs):
        # Auto-generar folio si no existe
        if not self.folio:
            import datetime
            year = datetime.datetime.now().year
            super().save(*args, **kwargs)
            self.folio = f"{year}-{self.pk:05d}"
            kwargs['force_update'] = True
            kwargs.pop('force_insert', None)
        # Auto-tipificar según monto
        if self.monto_estimado and not self.tipo_fsc:
            self.tipo_fsc = self._calcular_tipo_fsc()
        # Auto-sugerir mecanismo
        if not self.mecanismo_sugerido and self.tipo_fsc:
            self.mecanismo_sugerido = self._sugerir_mecanismo()
        super().save(*args, **kwargs)

    def _calcular_tipo_fsc(self):
        utm = settings.UTM_VALOR
        monto_utm = float(self.monto_estimado) / utm
        if monto_utm < 10:
            return TipoFSC.FSC1
        elif monto_utm < 50:
            return TipoFSC.FSC2
        elif monto_utm < 100:
            return TipoFSC.FSC3
        elif monto_utm < 500:
            return TipoFSC.FSC4
        else:
            return TipoFSC.FSC5

    def _sugerir_mecanismo(self):
        mecanismos = {
            TipoFSC.FSC1: MecanismoCompra.COMPRA_AGIL,
            TipoFSC.FSC2: MecanismoCompra.CONVENIO_MARCO,
            TipoFSC.FSC3: MecanismoCompra.TRATO_DIRECTO,
            TipoFSC.FSC4: MecanismoCompra.LICITACION_PUBLICA,
            TipoFSC.FSC5: MecanismoCompra.LICITACION_PUBLICA,
        }
        return mecanismos.get(self.tipo_fsc, '')


# ─────────────────────────────────────────────
# PRODUCTOS EN FSC (tabla intermedia M2M)
# ─────────────────────────────────────────────
class FSCProducto(models.Model):
    fsc                     = models.ForeignKey(
        FormularioSolicitudCompra, on_delete=models.CASCADE,
        related_name='fsc_productos'
    )
    producto                = models.ForeignKey(
        Producto, on_delete=models.PROTECT
    )
    cantidad_solicitada     = models.DecimalField(max_digits=12, decimal_places=3)
    especificaciones_adicionales = models.TextField(blank=True)
    precio_unitario_estimado = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        db_table = 'fsc_productos'
        unique_together = ['fsc', 'producto']
        verbose_name = 'Producto en FSC'
        verbose_name_plural = 'Productos en FSC'

    def subtotal(self):
        return self.cantidad_solicitada * self.precio_unitario_estimado


# ─────────────────────────────────────────────
# ARCHIVOS ADJUNTOS
# ─────────────────────────────────────────────
def fsc_upload_path(instance, filename):
    return f"adjuntos/fsc/{instance.fsc.folio}/{filename}"


class ArchivoAdjunto(models.Model):
    fsc             = models.ForeignKey(
        FormularioSolicitudCompra, on_delete=models.CASCADE,
        related_name='adjuntos'
    )
    archivo         = models.FileField(upload_to=fsc_upload_path)
    nombre_original = models.CharField(max_length=255)
    tipo_archivo    = models.CharField(max_length=10)
    tamanio_bytes   = models.IntegerField(default=0)
    descripcion     = models.CharField(max_length=200, blank=True)
    fecha_carga     = models.DateTimeField(auto_now_add=True)
    cargado_por     = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='archivos_cargados'
    )

    class Meta:
        db_table = 'fsc_adjuntos'
        verbose_name = 'Archivo Adjunto'
        verbose_name_plural = 'Archivos Adjuntos'

    def __str__(self):
        return f"{self.nombre_original} — FSC {self.fsc.folio}"


# ─────────────────────────────────────────────
# CADENA DE VALIDACIONES / FIRMAS
# ─────────────────────────────────────────────
class PasoValidacion(models.IntegerChoices):
    VALIDACION_TECNICA  = 1, 'Validación Técnica (Paso 1)'
    APROBACION_JEFATURA = 2, 'Aprobación Jefatura (Paso 2)'
    REVISION_FINANZAS   = 3, 'Revisión Finanzas (Paso 3)'
    AUTORIDAD_ADMIN     = 4, 'Autoridad Administrativa (Paso 4)'


class EstadoValidacion(models.TextChoices):
    PENDIENTE   = 'PENDIENTE', 'Pendiente'
    APROBADO    = 'APROBADO', 'Aprobado'
    RECHAZADO   = 'RECHAZADO', 'Rechazado'
    OMITIDO     = 'OMITIDO', 'Omitido (no aplica)'


class ValidacionCadena(models.Model):
    fsc             = models.ForeignKey(
        FormularioSolicitudCompra, on_delete=models.CASCADE,
        related_name='validaciones'
    )
    paso            = models.IntegerField(choices=PasoValidacion.choices)
    validador       = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='validaciones_realizadas'
    )
    validador_real  = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='validaciones_como_subrogante',
        help_text='Usuario que firmó efectivamente (puede ser subrogante)'
    )
    es_subrogante   = models.BooleanField(default=False)
    estado          = models.CharField(
        max_length=15, choices=EstadoValidacion.choices,
        default=EstadoValidacion.PENDIENTE
    )
    comentario      = models.TextField(blank=True)
    fecha_asignacion = models.DateTimeField(auto_now_add=True)
    fecha_resolucion = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'fsc_validaciones'
        ordering = ['paso']
        unique_together = ['fsc', 'paso']
        verbose_name = 'Validación en Cadena'
        verbose_name_plural = 'Validaciones en Cadena'

    def __str__(self):
        return f"FSC {self.fsc.folio} — Paso {self.paso}: {self.get_estado_display()}"
