"""
Modelos — App planificacion_pac
Plan Anual de Compras
"""

from django.db import models
from django.conf import settings


class EstadoPAC(models.TextChoices):
    BORRADOR        = 'BORRADOR', 'Borrador'
    EN_REVISION     = 'EN_REVISION', 'En Revisión'
    APROBADO        = 'APROBADO', 'Aprobado'
    PUBLICADO       = 'PUBLICADO', 'Publicado'
    MODIFICADO      = 'MODIFICADO', 'Modificado (enmendado)'


class PlanAnualCompras(models.Model):
    anio            = models.IntegerField(unique=True)
    descripcion     = models.TextField(blank=True)
    estado          = models.CharField(max_length=15, choices=EstadoPAC.choices, default=EstadoPAC.BORRADOR)
    monto_total     = models.DecimalField(max_digits=22, decimal_places=2, default=0)
    responsable     = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True
    )
    fecha_aprobacion = models.DateField(null=True, blank=True)
    creado_en       = models.DateTimeField(auto_now_add=True)
    actualizado_en  = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'pac_planes'
        verbose_name = 'Plan Anual de Compras'
        ordering = ['-anio']

    def __str__(self):
        return f"PAC {self.anio} — {self.get_estado_display()}"


class FichaProyectoPAC(models.Model):
    """Ficha de proyecto/adquisición dentro del PAC."""
    pac             = models.ForeignKey(PlanAnualCompras, on_delete=models.CASCADE, related_name='fichas')
    id_ficha        = models.CharField(max_length=50, unique=True, blank=True)
    nombre          = models.CharField(max_length=300)
    departamento    = models.ForeignKey(
        'usuarios.Departamento', on_delete=models.PROTECT, null=True, blank=True
    )
    descripcion     = models.TextField()
    monto_estimado  = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    moneda          = models.CharField(max_length=5, default='CLP')
    trimestre_estimado = models.IntegerField(
        choices=[(1,'Q1 Ene-Mar'), (2,'Q2 Abr-Jun'), (3,'Q3 Jul-Sep'), (4,'Q4 Oct-Dic')],
        default=1
    )
    mes_estimado    = models.IntegerField(null=True, blank=True)
    estado          = models.CharField(
        max_length=20, default='PLANIFICADO',
        choices=[
            ('PLANIFICADO', 'Planificado'),
            ('EN_PROCESO', 'En Proceso'),
            ('EJECUTADO', 'Ejecutado'),
            ('DIFERIDO', 'Diferido'),
            ('CANCELADO', 'Cancelado'),
        ]
    )
    mecanismo_previsto  = models.CharField(max_length=30, blank=True)
    fsc_generado        = models.OneToOneField(
        'requerimientos_fsc.FormularioSolicitudCompra',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='ficha_pac'
    )
    porcentaje_ejecucion = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    observaciones       = models.TextField(blank=True)
    creado_en           = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'pac_fichas'
        ordering = ['trimestre_estimado', 'nombre']
        verbose_name = 'Ficha PAC'

    def __str__(self):
        return f"[PAC {self.pac.anio}] {self.nombre}"
