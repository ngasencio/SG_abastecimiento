from rest_framework import viewsets
from .models import PlanAnualCompras

class PlanAnualComprasViewSet(viewsets.ModelViewSet):
    queryset = PlanAnualCompras.objects.all()
