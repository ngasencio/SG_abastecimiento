from django.urls import path
from .views import DashboardBasicoView

urlpatterns = [
    path('dashboard/', DashboardBasicoView.as_view(), name='dashboard-basico'),
]
