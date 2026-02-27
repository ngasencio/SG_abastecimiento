from rest_framework import viewsets
from .models import Bodega, MovimientoInventario

class BodegaViewSet(viewsets.ModelViewSet):
    queryset = Bodega.objects.all()
    # Serializador no implementado aun, se ajustara en próxima fase

class MovimientoInventarioViewSet(viewsets.ModelViewSet):
    queryset = MovimientoInventario.objects.all()
