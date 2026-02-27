from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import BodegaViewSet, MovimientoInventarioViewSet

router = DefaultRouter()
router.register(r'bodegas', BodegaViewSet, basename='bodega')
router.register(r'movimientos', MovimientoInventarioViewSet, basename='movimiento')

urlpatterns = [path('', include(router.urls))]
