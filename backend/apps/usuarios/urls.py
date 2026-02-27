"""
URLs — App usuarios
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CustomTokenObtainPairView, UsuarioViewSet, DepartamentoViewSet,
    SubdireccionViewSet, AusenciaViewSet, ProductoViewSet
)

router = DefaultRouter()
router.register(r'', UsuarioViewSet, basename='usuario')
router.register(r'departamentos', DepartamentoViewSet, basename='departamento')
router.register(r'subdirecciones', SubdireccionViewSet, basename='subdireccion')
router.register(r'ausencias', AusenciaViewSet, basename='ausencia')
router.register(r'productos', ProductoViewSet, basename='producto')

urlpatterns = [
    path('login/', CustomTokenObtainPairView.as_view(), name='login_custom'),
    path('', include(router.urls)),
]
