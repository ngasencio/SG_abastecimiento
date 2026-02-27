from rest_framework import viewsets
from .models import DeclaracionIntereses

class DeclaracionInteresesViewSet(viewsets.ModelViewSet):
    queryset = DeclaracionIntereses.objects.all()
