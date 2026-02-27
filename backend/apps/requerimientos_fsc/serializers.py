"""
Serializadores — App requerimientos_fsc
"""

import os
from rest_framework import serializers
from .models import (
    FormularioSolicitudCompra, FSCProducto, ArchivoAdjunto, ValidacionCadena
)
from apps.usuarios.serializers import UsuarioSerializer, ProductoSerializer


class FSCProductoSerializer(serializers.ModelSerializer):
    producto_nombre = serializers.CharField(source='producto.nombre', read_only=True)
    producto_codigo = serializers.CharField(source='producto.codigo', read_only=True)
    unidad_medida   = serializers.CharField(source='producto.unidad_medida', read_only=True)
    subtotal        = serializers.SerializerMethodField()

    class Meta:
        model = FSCProducto
        fields = [
            'id', 'producto', 'producto_nombre', 'producto_codigo', 'unidad_medida',
            'cantidad_solicitada', 'precio_unitario_estimado', 'especificaciones_adicionales',
            'subtotal'
        ]

    def get_subtotal(self, obj):
        return float(obj.subtotal())


class ArchivoAdjuntoSerializer(serializers.ModelSerializer):
    cargado_por_nombre = serializers.CharField(source='cargado_por.nombre_completo', read_only=True)
    url_descarga       = serializers.SerializerMethodField()

    class Meta:
        model = ArchivoAdjunto
        fields = [
            'id', 'nombre_original', 'tipo_archivo', 'tamanio_bytes',
            'descripcion', 'fecha_carga', 'cargado_por', 'cargado_por_nombre', 'url_descarga'
        ]
        read_only_fields = ['fecha_carga', 'cargado_por']

    def get_url_descarga(self, obj):
        request = self.context.get('request')
        if request and obj.archivo:
            return request.build_absolute_uri(obj.archivo.url)
        return None


class ArchivoAdjuntoUploadSerializer(serializers.Serializer):
    archivo     = serializers.FileField()
    descripcion = serializers.CharField(max_length=200, required=False, default='')

    def validate_archivo(self, value):
        from django.conf import settings
        ext = os.path.splitext(value.name)[1].lower()
        if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
            raise serializers.ValidationError(
                f"Extensión no permitida. Use: {', '.join(settings.ALLOWED_UPLOAD_EXTENSIONS)}"
            )
        if value.size > settings.MAX_UPLOAD_SIZE:
            raise serializers.ValidationError("El archivo supera el límite de 10 MB")
        return value


class ValidacionCadenaSerializer(serializers.ModelSerializer):
    validador_nombre       = serializers.CharField(source='validador.nombre_completo', read_only=True)
    validador_real_nombre  = serializers.CharField(source='validador_real.nombre_completo', read_only=True)
    paso_display           = serializers.CharField(source='get_paso_display', read_only=True)

    class Meta:
        model = ValidacionCadena
        fields = '__all__'
        read_only_fields = ['fsc', 'paso', 'fecha_asignacion', 'fecha_resolucion']


class FormularioSolicitudCompraSerializer(serializers.ModelSerializer):
    fsc_productos   = FSCProductoSerializer(many=True, read_only=True)
    adjuntos        = ArchivoAdjuntoSerializer(many=True, read_only=True)
    validaciones    = ValidacionCadenaSerializer(many=True, read_only=True)
    requirente_nombre   = serializers.CharField(source='usuario_requirente.nombre_completo', read_only=True)
    comprador_nombre    = serializers.CharField(source='comprador.nombre_completo', read_only=True)
    tipo_fsc_display    = serializers.CharField(source='get_tipo_fsc_display', read_only=True)
    estado_display      = serializers.CharField(source='get_estado_display', read_only=True)
    total_estimado      = serializers.SerializerMethodField()

    class Meta:
        model = FormularioSolicitudCompra
        fields = '__all__'
        read_only_fields = ['folio', 'tipo_fsc', 'mecanismo_sugerido', 'fecha_solicitud',
                            'fecha_actualizacion', 'usuario_requirente']

    def get_total_estimado(self, obj):
        total = sum(p.subtotal() for p in obj.fsc_productos.all())
        return float(total) if total else float(obj.monto_estimado)


class FSCCrearSerializer(serializers.ModelSerializer):
    productos = FSCProductoSerializer(many=True, required=False, write_only=True)

    class Meta:
        model = FormularioSolicitudCompra
        exclude = ['folio', 'tipo_fsc', 'mecanismo_sugerido', 'estado',
                   'usuario_requirente', 'fecha_solicitud', 'fecha_actualizacion']

    def create(self, validated_data):
        productos_data = validated_data.pop('productos', [])
        fsc = FormularioSolicitudCompra.objects.create(
            usuario_requirente=self.context['request'].user,
            **validated_data
        )
        for prod_data in productos_data:
            FSCProducto.objects.create(fsc=fsc, **prod_data)
        # Iniciar cadena de validación
        from apps.requerimientos_fsc.services import iniciar_cadena_validacion
        iniciar_cadena_validacion(fsc)
        return fsc


class ValidarFSCSerializer(serializers.Serializer):
    accion      = serializers.ChoiceField(choices=['APROBAR', 'RECHAZAR'])
    comentario  = serializers.CharField(required=False, default='')
