"""
Permisos personalizados — ERP Abastecimiento HSO
"""

from rest_framework.permissions import BasePermission
from .models import Rol


class EsAdministrador(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.rol == Rol.ADMINISTRADOR


class EsAbastecimiento(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.rol in [
            Rol.ABASTECIMIENTO, Rol.ADMINISTRADOR
        ]


class EsComprador(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.rol in [
            Rol.COMPRADOR, Rol.ABASTECIMIENTO, Rol.ADMINISTRADOR
        ]


class EsJefaturaOSuperior(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.rol in [
            Rol.JEFATURA, Rol.AUTORIDAD_ADMIN, Rol.ADMINISTRADOR
        ]


class EsFinanciero(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.rol in [
            Rol.FINANCIERO, Rol.ADMINISTRADOR
        ]


class EsValidadorTecnico(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.rol in [
            Rol.VALIDADOR_TECNICO, Rol.ADMINISTRADOR
        ]


class EsBodeguero(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.rol in [
            Rol.BODEGUERO, Rol.ABASTECIMIENTO, Rol.ADMINISTRADOR
        ]


class EsRequirente(BasePermission):
    """Cualquier usuario autenticado puede crear solicitudes"""
    def has_permission(self, request, view):
        return request.user.is_authenticated
