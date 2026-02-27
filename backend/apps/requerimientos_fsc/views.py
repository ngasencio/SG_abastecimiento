"""
Views — App requerimientos_fsc
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from .models import (
    FormularioSolicitudCompra, FSCProducto, ArchivoAdjunto,
    ValidacionCadena, EstadoFSC
)
from .serializers import (
    FormularioSolicitudCompraSerializer, FSCCrearSerializer,
    ArchivoAdjuntoSerializer, ArchivoAdjuntoUploadSerializer,
    ValidacionCadenaSerializer, ValidarFSCSerializer, FSCProductoSerializer
)
from .services import procesar_validacion, generar_pdf_fsc


class FormularioSolicitudCompraViewSet(viewsets.ModelViewSet):
    queryset = FormularioSolicitudCompra.objects.select_related(
        'usuario_requirente', 'comprador'
    ).prefetch_related(
        'fsc_productos__producto', 'adjuntos', 'validaciones__validador'
    ).all()

    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['estado', 'tipo_fsc', 'mecanismo_sugerido', 'anio', 'comprador']
    search_fields = ['folio', 'requerimiento', 'unidad_requirente', 'objetivo_compra']
    ordering_fields = ['fecha_solicitud', 'monto_estimado', 'estado']
    ordering = ['-fecha_solicitud']

    def get_serializer_class(self):
        if self.action == 'create':
            return FSCCrearSerializer
        return FormularioSolicitudCompraSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        # Requirentes solo ven sus propias solicitudes
        if user.rol == 'REQUIRENTE':
            qs = qs.filter(usuario_requirente=user)
        # Compradores ven las asignadas a ellos
        elif user.rol == 'COMPRADOR':
            qs = qs.filter(comprador=user)
        return qs

    @action(detail=True, methods=['post'], url_path='validar')
    def validar(self, request, pk=None):
        fsc = self.get_object()
        serializer = ValidarFSCSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Determinar paso actual
        paso_actual = self._get_paso_actual(fsc)
        if not paso_actual:
            return Response({'error': 'No hay pasos pendientes de validación'}, status=400)

        procesar_validacion(
            fsc=fsc,
            paso=paso_actual,
            accion=serializer.validated_data['accion'],
            validador_real=request.user,
            comentario=serializer.validated_data.get('comentario', ''),
        )
        return Response({'status': 'validación procesada', 'paso': paso_actual})

    def _get_paso_actual(self, fsc):
        mapa_estado_paso = {
            EstadoFSC.PENDIENTE_VALIDACION: 1,
            EstadoFSC.PENDIENTE_JEFATURA: 2,
            EstadoFSC.PENDIENTE_FINANZAS: 3,
            EstadoFSC.PENDIENTE_AUTORIDAD: 4,
        }
        return mapa_estado_paso.get(fsc.estado)

    @action(detail=True, methods=['get'], url_path='pdf')
    def pdf(self, request, pk=None):
        fsc = self.get_object()
        pdf_bytes = generar_pdf_fsc(fsc.id)
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="FSC-{fsc.folio}.pdf"'
        return response

    @action(detail=True, methods=['post'], url_path='adjuntos')
    def subir_adjunto(self, request, pk=None):
        fsc = self.get_object()
        serializer = ArchivoAdjuntoUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        archivo = serializer.validated_data['archivo']
        import os
        adjunto = ArchivoAdjunto.objects.create(
            fsc=fsc,
            archivo=archivo,
            nombre_original=archivo.name,
            tipo_archivo=os.path.splitext(archivo.name)[1].lower(),
            tamanio_bytes=archivo.size,
            descripcion=serializer.validated_data.get('descripcion', ''),
            cargado_por=request.user,
        )
        return Response(
            ArchivoAdjuntoSerializer(adjunto, context={'request': request}).data,
            status=201
        )

    @action(detail=True, methods=['get'], url_path='adjuntos')
    def listar_adjuntos(self, request, pk=None):
        fsc = self.get_object()
        adjuntos = fsc.adjuntos.all()
        serializer = ArchivoAdjuntoSerializer(adjuntos, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=True, methods=['get', 'post'], url_path='productos')
    def gestionar_productos(self, request, pk=None):
        fsc = self.get_object()
        if request.method == 'GET':
            productos = fsc.fsc_productos.select_related('producto').all()
            serializer = FSCProductoSerializer(productos, many=True)
            return Response(serializer.data)
        elif request.method == 'POST':
            serializer = FSCProductoSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save(fsc=fsc)
            return Response(serializer.data, status=201)

    @action(detail=False, methods=['get'], url_path='mis-pendientes')
    def mis_pendientes(self, request):
        """FSC que están pendientes de la acción del usuario actual."""
        user = request.user
        pendientes = FormularioSolicitudCompra.objects.filter(
            validaciones__validador=user,
            validaciones__estado='PENDIENTE'
        ).distinct()
        serializer = FormularioSolicitudCompraSerializer(pendientes, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='asignar-comprador')
    def asignar_comprador(self, request, pk=None):
        fsc = self.get_object()
        comprador_id = request.data.get('comprador_id')
        from apps.usuarios.models import Usuario
        try:
            comprador = Usuario.objects.get(pk=comprador_id, rol='COMPRADOR')
            fsc.comprador = comprador
            fsc.estado = EstadoFSC.DERIVADO_COMPRADOR
            fsc.save(update_fields=['comprador', 'estado'])
            return Response({'status': 'comprador asignado'})
        except Usuario.DoesNotExist:
            return Response({'error': 'Comprador no encontrado'}, status=400)
