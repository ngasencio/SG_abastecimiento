from django.db import models

# Modelos en desarrollo...
class ProcesoAdquisicion(models.Model):
    nombre = models.CharField(max_length=200)
