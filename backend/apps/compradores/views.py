"""
Views — App compradores
Panel del Comprador e integración Mercado Público
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import serializers as drf_serializers
from django.utils import timezone
from .models import GestionCompra, HitoCompraMP, HistorialEstadoCompra
from .mercado_publico import sincronizar_licitacion, aplicar_sincronizacion_a_gestion
from apps.usuarios.permissions import EsComprador


class GestionCompraSerializer(drf_serializers.ModelSerializer):
    fsc_folio           = drf_serializers.CharField(source='fsc.folio', read_only=True)
    comprador_nombre    = drf_serializers.CharField(source='comprador.nombre_completo', read_only=True)
    estado_mp_display   = drf_serializers.CharField(source='get_estado_mp_display', read_only=True)
    historial           = drf_serializers.SerializerMethodField()
    hitos               = drf_serializers.SerializerMethodField()

    class Meta:
        model = GestionCompra
        fields = '__all__'

    def get_historial(self, obj):
        return list(obj.historial.values('estado_anterior', 'estado_nuevo', 'descripcion', 'fecha')[:10])

    def get_hitos(self, obj):
        return list(obj.hitos.values())


class RegistrarIDMPSerializer(drf_serializers.Serializer):
    id_mp = drf_serializers.CharField(max_length=100)


class GestionCompraViewSet(viewsets.ModelViewSet):
    queryset = GestionCompra.objects.select_related('fsc', 'comprador').prefetch_related('hitos', 'historial').all()
    serializer_class = GestionCompraSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.rol == 'COMPRADOR':
            qs = qs.filter(comprador=user)
        estado = self.request.query_params.get('estado_mp')
        if estado:
            qs = qs.filter(estado_mp=estado)
        return qs

    @action(detail=True, methods=['post'], url_path='registrar-id-mp')
    def registrar_id_mp(self, request, pk=None):
        """Registra el ID del proceso en Mercado Público y sincroniza automáticamente."""
        gestion = self.get_object()
        serializer = RegistrarIDMPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        id_mp = serializer.validated_data['id_mp'].strip()
        gestion.id_mp = id_mp
        gestion.save(update_fields=['id_mp'])

        # Sincronizar inmediatamente
        try:
            datos_mp = sincronizar_licitacion(id_mp)
            aplicar_sincronizacion_a_gestion(gestion, datos_mp)
            return Response({
                'status': 'ID-MP registrado y sincronizado',
                'id_mp': id_mp,
                'datos_mp': datos_mp,
            })
        except Exception as e:
            return Response({
                'status': 'ID-MP registrado (error en sincronización)',
                'id_mp': id_mp,
                'error': str(e),
            })

    @action(detail=True, methods=['get'], url_path='sincronizar-mp')
    def sincronizar_mp(self, request, pk=None):
        """Fuerza sincronización con la API de Mercado Público."""
        gestion = self.get_object()
        if not gestion.id_mp:
            return Response({'error': 'No hay ID-MP registrado'}, status=400)

        try:
            datos_mp = sincronizar_licitacion(gestion.id_mp)
            aplicar_sincronizacion_a_gestion(gestion, datos_mp)
            return Response({
                'status': 'Sincronizado correctamente',
                'ultima_sincronizacion': gestion.ultima_sincronizacion,
                'estado_mp': gestion.estado_mp,
                'datos_mp': datos_mp,
            })
        except Exception as e:
            return Response({'error': str(e)}, status=500)

    @action(detail=True, methods=['get'], url_path='hitos-mp')
    def hitos_mp(self, request, pk=None):
        gestion = self.get_object()
        hitos = gestion.hitos.all().values()
        return Response(list(hitos))

    @action(detail=True, methods=['post'], url_path='actualizar-estado')
    def actualizar_estado_interno(self, request, pk=None):
        gestion = self.get_object()
        estado_nuevo = request.data.get('estado')
        descripcion = request.data.get('descripcion', '')

        estado_anterior = gestion.estado_interno
        gestion.estado_interno = estado_nuevo
        gestion.observaciones_comprador = descripcion
        gestion.save(update_fields=['estado_interno', 'observaciones_comprador'])

        HistorialEstadoCompra.objects.create(
            gestion=gestion,
            estado_anterior=estado_anterior,
            estado_nuevo=estado_nuevo,
            descripcion=descripcion,
            usuario=request.user,
        )
        return Response({'status': 'Estado actualizado'})

    @action(detail=False, methods=['get'], url_path='dashboard')
    def dashboard(self, request):
        """Métricas del panel del comprador."""
        from django.db.models import Count, Sum
        qs = self.get_queryset()
        return Response({
            'total': qs.count(),
            'por_estado': list(qs.values('estado_mp').annotate(cantidad=Count('id'))),
            'sin_id_mp': qs.filter(id_mp='').count(),
            'monto_total_adjudicado': qs.aggregate(t=Sum('monto_adjudicado'))['t'] or 0,
        })
