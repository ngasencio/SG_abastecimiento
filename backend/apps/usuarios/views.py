"""
Views — App usuarios
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView
from django.utils import timezone
from .models import Usuario, Departamento, Subdireccion, Ausencia, Producto
from .serializers import (
    UsuarioSerializer, UsuarioCrearSerializer, MarcarAusenciaSerializer,
    AusenciaSerializer, DepartamentoSerializer, SubdireccionSerializer,
    ProductoSerializer, CustomTokenObtainPairSerializer
)
from .permissions import EsAdministrador, EsAbastecimiento


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class UsuarioViewSet(viewsets.ModelViewSet):
    queryset = Usuario.objects.select_related('departamento', 'subdireccion', 'usuario_subrogante').all()
    serializer_class = UsuarioSerializer

    def get_serializer_class(self):
        if self.action == 'create':
            return UsuarioCrearSerializer
        return UsuarioSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        rol = self.request.query_params.get('rol')
        depto = self.request.query_params.get('departamento')
        disponibilidad = self.request.query_params.get('disponibilidad')
        if rol:
            qs = qs.filter(rol=rol)
        if depto:
            qs = qs.filter(departamento_id=depto)
        if disponibilidad:
            qs = qs.filter(estado_disponibilidad=disponibilidad)
        return qs

    @action(detail=True, methods=['post'], url_path='marcar-ausencia')
    def marcar_ausencia(self, request, pk=None):
        usuario = self.get_object()
        serializer = MarcarAusenciaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        subrogante = None
        if data.get('subrogante_id'):
            try:
                subrogante = Usuario.objects.get(pk=data['subrogante_id'])
            except Usuario.DoesNotExist:
                return Response({'error': 'Subrogante no encontrado'}, status=400)

        usuario.marcar_ausente(data['fecha_inicio'], data['fecha_fin'], subrogante)

        # Registrar en historial
        Ausencia.objects.create(
            usuario=usuario,
            subrogante=subrogante or usuario.usuario_subrogante,
            fecha_inicio=data['fecha_inicio'],
            fecha_fin=data['fecha_fin'],
            motivo=data.get('motivo', ''),
            creado_por=request.user,
        )

        # Disparar notificación asíncrona
        from apps.notificaciones.tasks import notificar_ausencia
        notificar_ausencia.delay(usuario.id, subrogante.id if subrogante else None)

        return Response({'status': 'ausencia registrada', 'subrogante': subrogante.nombre_completo if subrogante else None})

    @action(detail=True, methods=['post'], url_path='retornar')
    def retornar(self, request, pk=None):
        usuario = self.get_object()
        usuario.retornar()
        Ausencia.objects.filter(usuario=usuario, activa=True).update(activa=False)
        return Response({'status': 'usuario retornado a actividad normal'})

    @action(detail=False, methods=['get'], url_path='me')
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='compradores')
    def compradores(self, request):
        compradores = self.get_queryset().filter(rol='COMPRADOR', is_active=True)
        serializer = self.get_serializer(compradores, many=True)
        return Response(serializer.data)


class DepartamentoViewSet(viewsets.ModelViewSet):
    queryset = Departamento.objects.select_related('subdireccion', 'jefe').all()
    serializer_class = DepartamentoSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        subdireccion = self.request.query_params.get('subdireccion')
        if subdireccion:
            qs = qs.filter(subdireccion_id=subdireccion)
        return qs


class SubdireccionViewSet(viewsets.ModelViewSet):
    queryset = Subdireccion.objects.all()
    serializer_class = SubdireccionSerializer


class AusenciaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Ausencia.objects.select_related('usuario', 'subrogante').all()
    serializer_class = AusenciaSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        activa = self.request.query_params.get('activa')
        usuario_id = self.request.query_params.get('usuario')
        if activa is not None:
            qs = qs.filter(activa=(activa.lower() == 'true'))
        if usuario_id:
            qs = qs.filter(usuario_id=usuario_id)
        return qs


class ProductoViewSet(viewsets.ModelViewSet):
    queryset = Producto.objects.filter(estado=True)
    serializer_class = ProductoSerializer
    search_fields = ['nombre', 'codigo', 'descripcion']
    filterset_fields = ['categoria', 'unidad_validadora', 'tiene_fecha_vencimiento']
