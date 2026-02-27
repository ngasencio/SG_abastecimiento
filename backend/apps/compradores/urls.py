from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import GestionCompraViewSet

router = DefaultRouter()
router.register(r'compras', GestionCompraViewSet, basename='gestion-compra')

urlpatterns = [path('', include(router.urls))]
