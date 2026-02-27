from rest_framework import viewsets
from .models import ProcesoAdquisicion

class ProcesoAdquisicionViewSet(viewsets.ModelViewSet):
    queryset = ProcesoAdquisicion.objects.all()
