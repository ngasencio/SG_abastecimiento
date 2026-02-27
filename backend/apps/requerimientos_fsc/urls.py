"""
URLs — App requerimientos_fsc
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import FormularioSolicitudCompraViewSet

router = DefaultRouter()
router.register(r'', FormularioSolicitudCompraViewSet, basename='fsc')

urlpatterns = [
    path('', include(router.urls)),
]
