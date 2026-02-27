from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProcesoAdquisicionViewSet

router = DefaultRouter()
router.register(r'', ProcesoAdquisicionViewSet, basename='adquisicion')

urlpatterns = [path('', include(router.urls))]
