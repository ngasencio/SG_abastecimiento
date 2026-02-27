"""
Serializadores — App usuarios
"""

from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import Usuario, Departamento, Subdireccion, Ausencia, Producto


class SubdireccionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subdireccion
        fields = '__all__'


class DepartamentoSerializer(serializers.ModelSerializer):
    subdireccion_nombre = serializers.CharField(source='subdireccion.nombre', read_only=True)
    jefe_nombre = serializers.CharField(source='jefe.nombre_completo', read_only=True)

    class Meta:
        model = Departamento
        fields = '__all__'


class UsuarioSerializer(serializers.ModelSerializer):
    departamento_nombre = serializers.CharField(source='departamento.nombre', read_only=True)
    subdireccion_nombre = serializers.CharField(source='subdireccion.nombre', read_only=True)
    subrogante_nombre   = serializers.CharField(source='usuario_subrogante.nombre_completo', read_only=True)

    class Meta:
        model = Usuario
        fields = [
            'id', 'nombre_completo', 'correo_electronico', 'rut', 'telefono',
            'cargo', 'rol', 'departamento', 'departamento_nombre',
            'subdireccion', 'subdireccion_nombre',
            'estado_disponibilidad', 'fecha_inicio_ausencia', 'fecha_fin_ausencia',
            'usuario_subrogante', 'subrogante_nombre',
            'is_active', 'fecha_creacion',
        ]
        read_only_fields = ['id', 'fecha_creacion']


class UsuarioCrearSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = Usuario
        fields = [
            'nombre_completo', 'correo_electronico', 'rut', 'telefono',
            'cargo', 'rol', 'departamento', 'subdireccion', 'password'
        ]

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = Usuario(**validated_data)
        user.set_password(password)
        user.save()
        return user


class MarcarAusenciaSerializer(serializers.Serializer):
    fecha_inicio    = serializers.DateField()
    fecha_fin       = serializers.DateField()
    subrogante_id   = serializers.IntegerField(required=False, allow_null=True)
    motivo          = serializers.CharField(max_length=200, required=False, default='')

    def validate(self, data):
        if data['fecha_fin'] < data['fecha_inicio']:
            raise serializers.ValidationError('La fecha de fin debe ser posterior al inicio.')
        return data


class AusenciaSerializer(serializers.ModelSerializer):
    usuario_nombre = serializers.CharField(source='usuario.nombre_completo', read_only=True)
    subrogante_nombre = serializers.CharField(source='subrogante.nombre_completo', read_only=True)

    class Meta:
        model = Ausencia
        fields = '__all__'


class ProductoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Producto
        fields = '__all__'


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    username_field = 'correo_electronico'

    def validate(self, attrs):
        data = super().validate(attrs)
        data['usuario'] = {
            'id': self.user.id,
            'nombre_completo': self.user.nombre_completo,
            'correo_electronico': self.user.correo_electronico,
            'rol': self.user.rol,
            'departamento': self.user.departamento_id,
            'departamento_nombre': self.user.departamento.nombre if self.user.departamento else '',
        }
        return data
