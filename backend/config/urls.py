"""
URL principal — ERP Abastecimiento HSO
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)
from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework.permissions import AllowAny

schema_view = get_schema_view(
    openapi.Info(
        title="ERP Abastecimiento HSO API",
        default_version='v1',
        description="API REST del Sistema de Gestión de Abastecimiento — Servicio de Salud Osorno",
        contact=openapi.Contact(email="it@saludosorno.cl"),
    ),
    public=True,
    permission_classes=[AllowAny],
)

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # Autenticación JWT
    path('api/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),

    # Apps API
    path('api/usuarios/', include('apps.usuarios.urls')),
    path('api/pac/', include('apps.planificacion_pac.urls')),
    path('api/fsc/', include('apps.requerimientos_fsc.urls')),
    path('api/adquisiciones/', include('apps.adquisiciones.urls')),
    path('api/contratos/', include('apps.contratos.urls')),
    path('api/bodegas/', include('apps.bodegas.urls')),
    path('api/finanzas/', include('apps.finanzas.urls')),
    path('api/cumplimiento/', include('apps.cumplimiento.urls')),
    path('api/compradores/', include('apps.compradores.urls')),
    path('api/notificaciones/', include('apps.notificaciones.urls')),
    path('api/reportes/', include('apps.reportes.urls')),

    # Swagger / OpenAPI
    path('api/docs/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('api/redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
