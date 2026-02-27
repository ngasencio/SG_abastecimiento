"""
Admin — App usuarios
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Usuario, Departamento, Subdireccion, Ausencia, Producto


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    model = Usuario
    list_display = ['nombre_completo', 'correo_electronico', 'rol', 'departamento', 'estado_disponibilidad', 'is_active']
    list_filter = ['rol', 'estado_disponibilidad', 'is_active', 'departamento']
    search_fields = ['nombre_completo', 'correo_electronico', 'rut']
    ordering = ['nombre_completo']

    fieldsets = (
        (None, {'fields': ('correo_electronico', 'password')}),
        ('Información Personal', {'fields': ('nombre_completo', 'rut', 'telefono', 'cargo')}),
        ('Organización', {'fields': ('rol', 'departamento', 'subdireccion')}),
        ('Disponibilidad', {'fields': ('estado_disponibilidad', 'fecha_inicio_ausencia', 'fecha_fin_ausencia', 'usuario_subrogante')}),
        ('Permisos', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('correo_electronico', 'nombre_completo', 'password1', 'password2', 'rol', 'departamento'),
        }),
    )


@admin.register(Departamento)
class DepartamentoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'subdireccion', 'jefe', 'estado']
    list_filter = ['subdireccion', 'estado']
    search_fields = ['nombre']


@admin.register(Subdireccion)
class SubdireccionAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'director', 'correo', 'estado']
    search_fields = ['nombre']


@admin.register(Ausencia)
class AusenciaAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'subrogante', 'fecha_inicio', 'fecha_fin', 'activa']
    list_filter = ['activa']


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ['codigo', 'nombre', 'categoria', 'unidad_medida', 'precio_unitario', 'estado']
    list_filter = ['categoria', 'estado', 'requiere_fefo']
    search_fields = ['nombre', 'codigo']
