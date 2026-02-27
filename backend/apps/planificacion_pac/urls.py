from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PlanAnualComprasViewSet

router = DefaultRouter()
router.register(r'planes', PlanAnualComprasViewSet, basename='plan')

urlpatterns = [path('', include(router.urls))]
