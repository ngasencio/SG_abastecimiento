"""
Modelos — App cumplimiento
Garantías DIP, Reclamos Mercado Público
"""

from django.db import models
from django.conf import settings


class DeclaracionIntereses(models.Model):
    usuario                 = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='declaracion_intereses'
    )
    fecha_ultima_actualizacion = models.DateField(null=True, blank=True)
    estado                  = models.CharField(
        max_length=30, default='AL_DIA',
        choices=[
            ('AL_DIA', 'Al Día'),
            ('PENDIENTE_ACTUALIZACION', 'Pendiente de Actualización'),
            ('VENCIDA', 'Vencida')
        ]
    )
    observaciones           = models.TextField(blank=True)
    archivo_pdf             = models.FileField(upload_to='dip/', null=True, blank=True)
    actualizado_en          = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cumplimiento_dip'
        verbose_name = 'Declaración de Intereses y Patrimonio'

    def __str__(self):
        return f"DIP — {self.usuario.nombre_completo}"


class ReclamoMercadoPublico(models.Model):
    id_reclamo_mp           = models.CharField(max_length=100, blank=True)
    tipo                    = models.CharField(max_length=100)
    descripcion             = models.TextField()
    licitacion_relacionada  = models.CharField(max_length=100, blank=True)
    fecha_recepcion         = models.DateField()
    fecha_limite_respuesta  = models.DateField()
    fecha_respuesta_real    = models.DateField(null=True, blank=True)
    estado                  = models.CharField(
        max_length=20, default='PENDIENTE',
        choices=[
            ('PENDIENTE', 'Pendiente'),
            ('EN_PROCESO', 'En Proceso'),
            ('RESPONDIDO', 'Respondido'),
            ('VENCIDO', 'Vencido — Plazo Expirado'),
        ]
    )
    respuesta               = models.TextField(blank=True)
    responsable             = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='reclamos_asignados'
    )
    alerta_enviada          = models.BooleanField(default=False)
    creado_en               = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cumplimiento_reclamos_mp'
        ordering = ['-fecha_recepcion']

    def __str__(self):
        return f"Reclamo {self.id_reclamo_mp or self.pk} — {self.estado}"

    @property
    def dias_restantes(self):
        from django.utils import timezone
        return (self.fecha_limite_respuesta - timezone.now().date()).days
