from rest_framework import viewsets
from .models import Contrato

class ContratoViewSet(viewsets.ModelViewSet):
    queryset = Contrato.objects.all()
