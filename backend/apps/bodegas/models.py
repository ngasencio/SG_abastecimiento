"""
Modelos — App bodegas
Gestión de Inventario con FIFO/LIFO/FEFO
"""

from django.db import models
from django.conf import settings
from apps.usuarios.models import Producto


class TipoBodega(models.TextChoices):
    DROGUERIA   = 'DROGUERIA', 'Droguería'
    INVERSIONES = 'INVERSIONES', 'Bodega de Inversiones'
    GENERAL     = 'GENERAL', 'Bodega General'


class MetodoValoracion(models.TextChoices):
    FIFO = 'FIFO', 'FIFO (Primero en entrar, primero en salir)'
    LIFO = 'LIFO', 'LIFO (Último en entrar, primero en salir)'
    FEFO = 'FEFO', 'FEFO (Primero en vencer, primero en salir)'


class Bodega(models.Model):
    nombre          = models.CharField(max_length=200)
    tipo            = models.CharField(max_length=20, choices=TipoBodega.choices, unique=True)
    ubicacion       = models.CharField(max_length=300, blank=True)
    responsable     = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='bodegas_a_cargo'
    )
    metodo_valoracion_default = models.CharField(
        max_length=10, choices=MetodoValoracion.choices,
        default=MetodoValoracion.FIFO
    )
    activa          = models.BooleanField(default=True)

    class Meta:
        db_table = 'bodegas'
        verbose_name = 'Bodega'
        verbose_name_plural = 'Bodegas'

    def __str__(self):
        return self.nombre

    def stock_disponible(self, producto, metodo=None):
        """Calcula stock disponible según método de valoración."""
        metodo = metodo or self.metodo_valoracion_default
        lotes = LoteProducto.objects.filter(
            producto=producto, bodega=self, cantidad__gt=0
        )
        if metodo == MetodoValoracion.FEFO:
            lotes = lotes.order_by('fecha_vencimiento', 'fecha_ingreso')
        elif metodo == MetodoValoracion.LIFO:
            lotes = lotes.order_by('-fecha_ingreso')
        else:  # FIFO
            lotes = lotes.order_by('fecha_ingreso')
        return sum(l.cantidad for l in lotes)


class LoteProducto(models.Model):
    """Lote individual de un producto en bodega (permite FIFO/LIFO/FEFO)."""
    producto            = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name='lotes')
    bodega              = models.ForeignKey(Bodega, on_delete=models.PROTECT, related_name='lotes')
    numero_lote         = models.CharField(max_length=100, blank=True)
    cantidad            = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    costo_unitario      = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    fecha_ingreso       = models.DateTimeField(auto_now_add=True)
    fecha_vencimiento   = models.DateField(null=True, blank=True)
    proveedor_nombre    = models.CharField(max_length=200, blank=True)
    orden_compra_ref    = models.CharField(max_length=100, blank=True)
    activo              = models.BooleanField(default=True)

    class Meta:
        db_table = 'bodegas_lotes'
        ordering = ['fecha_ingreso']
        verbose_name = 'Lote de Producto'
        verbose_name_plural = 'Lotes de Productos'

    def __str__(self):
        return f"{self.producto.nombre} — Lote {self.numero_lote or self.pk} — {self.cantidad} {self.producto.unidad_medida}"


class TipoMovimiento(models.TextChoices):
    ENTRADA             = 'ENTRADA', 'Entrada (Recepción)'
    SALIDA              = 'SALIDA', 'Salida (Despacho)'
    AJUSTE_POSITIVO     = 'AJUSTE_POS', 'Ajuste Positivo (Inventario)'
    AJUSTE_NEGATIVO     = 'AJUSTE_NEG', 'Ajuste Negativo (Inventario)'
    TRASLADO_ENTRADA    = 'TRASLADO_E', 'Traslado — Entrada'
    TRASLADO_SALIDA     = 'TRASLADO_S', 'Traslado — Salida'
    DEVOLUCION          = 'DEVOLUCION', 'Devolución'


class MovimientoInventario(models.Model):
    tipo                = models.CharField(max_length=15, choices=TipoMovimiento.choices)
    producto            = models.ForeignKey(Producto, on_delete=models.PROTECT, related_name='movimientos')
    bodega              = models.ForeignKey(Bodega, on_delete=models.PROTECT, related_name='movimientos')
    bodega_destino      = models.ForeignKey(
        Bodega, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='movimientos_destino', help_text='Solo para traslados'
    )
    lote                = models.ForeignKey(
        LoteProducto, on_delete=models.SET_NULL, null=True, blank=True
    )
    cantidad            = models.DecimalField(max_digits=14, decimal_places=3)
    costo_unitario      = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    referencia          = models.CharField(max_length=200, blank=True,
                            help_text='Folio FSC, OC, u otro documento')
    observacion         = models.TextField(blank=True)
    usuario             = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    fecha               = models.DateTimeField(auto_now_add=True)

    # Notificación al requirente
    requirente_notificado = models.BooleanField(default=False)
    usuario_requirente    = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='recepciones_bodega'
    )

    class Meta:
        db_table = 'bodegas_movimientos'
        ordering = ['-fecha']
        verbose_name = 'Movimiento de Inventario'
        verbose_name_plural = 'Movimientos de Inventario'

    def __str__(self):
        return f"{self.get_tipo_display()} — {self.producto.nombre} x{self.cantidad} — {self.bodega.nombre}"


class TipoInventarioFisico(models.TextChoices):
    SELECTIVO   = 'SELECTIVO', 'Conteo Selectivo'
    ALEATORIO   = 'ALEATORIO', 'Conteo Aleatorio'
    GENERAL     = 'GENERAL', 'Inventario General'


class InventarioFisico(models.Model):
    """Proceso de toma de inventario."""
    bodega          = models.ForeignKey(Bodega, on_delete=models.PROTECT, related_name='inventarios')
    tipo            = models.CharField(max_length=15, choices=TipoInventarioFisico.choices)
    fecha_inicio    = models.DateTimeField()
    fecha_cierre    = models.DateTimeField(null=True, blank=True)
    estado          = models.CharField(max_length=20, default='EN_PROCESO',
                        choices=[('EN_PROCESO', 'En Proceso'), ('CERRADO', 'Cerrado')])
    responsable     = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    observaciones   = models.TextField(blank=True)

    class Meta:
        db_table = 'bodegas_inventarios'
        verbose_name = 'Inventario Físico'
        verbose_name_plural = 'Inventarios Físicos'
        ordering = ['-fecha_inicio']


class DetalleInventarioFisico(models.Model):
    """Línea de conteo en un inventario físico."""
    inventario      = models.ForeignKey(InventarioFisico, on_delete=models.CASCADE, related_name='detalles')
    producto        = models.ForeignKey(Producto, on_delete=models.PROTECT)
    lote            = models.ForeignKey(LoteProducto, on_delete=models.SET_NULL, null=True, blank=True)
    cantidad_sistema = models.DecimalField(max_digits=14, decimal_places=3)
    cantidad_contada = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    diferencia      = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    valor_diferencia = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    justificacion   = models.TextField(blank=True)

    class Meta:
        db_table = 'bodegas_inventario_detalles'
        unique_together = ['inventario', 'producto', 'lote']

    def calcular_diferencia(self):
        if self.cantidad_contada is not None:
            self.diferencia = self.cantidad_contada - self.cantidad_sistema
            self.valor_diferencia = self.diferencia * (self.lote.costo_unitario if self.lote else 0)
            self.save(update_fields=['diferencia', 'valor_diferencia'])
