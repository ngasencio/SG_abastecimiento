from rest_framework import viewsets
from .models import Factura

class FacturaViewSet(viewsets.ModelViewSet):
    queryset = Factura.objects.all()
