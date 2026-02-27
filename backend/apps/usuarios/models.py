"""
Modelos — App usuarios
ERP Abastecimiento HSO
"""

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.utils import timezone


# ─────────────────────────────────────────────
# ROLES
# ─────────────────────────────────────────────
class Rol(models.TextChoices):
    JEFATURA            = 'JEFATURA', 'Jefatura'
    FINANCIERO          = 'FINANCIERO', 'Financiero'
    ABASTECIMIENTO      = 'ABASTECIMIENTO', 'Abastecimiento'
    COMPRADOR           = 'COMPRADOR', 'Comprador'
    VALIDADOR_TECNICO   = 'VALIDADOR_TECNICO', 'Validador Técnico'
    AUTORIDAD_ADMIN     = 'AUTORIDAD_ADMIN', 'Autoridad Administrativa'
    BODEGUERO           = 'BODEGUERO', 'Bodeguero'
    REQUIRENTE          = 'REQUIRENTE', 'Requirente'
    ADMINISTRADOR       = 'ADMINISTRADOR', 'Administrador del Sistema'


# ─────────────────────────────────────────────
# SUBDIRECCIÓN
# ─────────────────────────────────────────────
class Subdireccion(models.Model):
    nombre              = models.CharField(max_length=200)
    correo              = models.EmailField(blank=True, null=True)
    telefono            = models.CharField(max_length=20, blank=True)
    estado              = models.BooleanField(default=True)
    creado_en           = models.DateTimeField(auto_now_add=True)

    # director se asigna post-creación de usuarios (FK circular)
    director            = models.ForeignKey(
        'Usuario', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='subdireccion_dirigida'
    )

    class Meta:
        db_table = 'subdirecciones'
        verbose_name = 'Subdirección'
        verbose_name_plural = 'Subdirecciones'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


# ─────────────────────────────────────────────
# DEPARTAMENTO
# ─────────────────────────────────────────────
class Departamento(models.Model):
    nombre              = models.CharField(max_length=200)
    subdireccion        = models.ForeignKey(
        Subdireccion, on_delete=models.PROTECT,
        related_name='departamentos'
    )
    correo              = models.EmailField(blank=True, null=True)
    telefono            = models.CharField(max_length=20, blank=True)
    estado              = models.BooleanField(default=True)
    creado_en           = models.DateTimeField(auto_now_add=True)

    # jefe se asigna post-creación
    jefe                = models.ForeignKey(
        'Usuario', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='departamento_jefaturado'
    )

    class Meta:
        db_table = 'departamentos'
        verbose_name = 'Departamento'
        verbose_name_plural = 'Departamentos'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


# ─────────────────────────────────────────────
# MANAGER PERSONALIZADO
# ─────────────────────────────────────────────
class UsuarioManager(BaseUserManager):
    def create_user(self, correo_electronico, nombre_completo, password=None, **extra_fields):
        if not correo_electronico:
            raise ValueError('El correo electrónico es obligatorio')
        correo_electronico = self.normalize_email(correo_electronico)
        user = self.model(
            correo_electronico=correo_electronico,
            nombre_completo=nombre_completo,
            **extra_fields
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, correo_electronico, nombre_completo, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('rol', Rol.ADMINISTRADOR)
        return self.create_user(correo_electronico, nombre_completo, password, **extra_fields)


# ─────────────────────────────────────────────
# USUARIO (AUTH_USER_MODEL)
# ─────────────────────────────────────────────
class Usuario(AbstractBaseUser, PermissionsMixin):

    class Disponibilidad(models.TextChoices):
        ACTIVO  = 'ACTIVO', 'Activo'
        AUSENTE = 'AUSENTE', 'Ausente'

    nombre_completo         = models.CharField(max_length=200)
    correo_electronico      = models.EmailField(unique=True)
    rut                     = models.CharField(max_length=12, unique=True, blank=True, null=True)
    telefono                = models.CharField(max_length=20, blank=True)
    cargo                   = models.CharField(max_length=200, blank=True)
    rol                     = models.CharField(max_length=30, choices=Rol.choices, default=Rol.REQUIRENTE)
    departamento            = models.ForeignKey(
        Departamento, on_delete=models.PROTECT,
        null=True, blank=True, related_name='usuarios'
    )
    subdireccion            = models.ForeignKey(
        Subdireccion, on_delete=models.PROTECT,
        null=True, blank=True, related_name='usuarios'
    )
    estado_disponibilidad   = models.CharField(
        max_length=10, choices=Disponibilidad.choices,
        default=Disponibilidad.ACTIVO
    )
    fecha_inicio_ausencia   = models.DateField(null=True, blank=True)
    fecha_fin_ausencia      = models.DateField(null=True, blank=True)
    usuario_subrogante      = models.ForeignKey(
        'self', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='subrogados'
    )
    is_active               = models.BooleanField(default=True)
    is_staff                = models.BooleanField(default=False)
    fecha_creacion          = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion     = models.DateTimeField(auto_now=True)

    objects = UsuarioManager()

    USERNAME_FIELD = 'correo_electronico'
    REQUIRED_FIELDS = ['nombre_completo']

    class Meta:
        db_table = 'usuarios'
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
        ordering = ['nombre_completo']

    def __str__(self):
        return f"{self.nombre_completo} ({self.correo_electronico})"

    def get_subrogante_activo(self):
        """Retorna el subrogante si el usuario está ausente."""
        if self.estado_disponibilidad == self.Disponibilidad.AUSENTE:
            if self.usuario_subrogante:
                return self.usuario_subrogante
            # Si no hay subrogante asignado, busca al jefe del departamento
            if self.departamento and self.departamento.jefe:
                return self.departamento.jefe
        return self

    def marcar_ausente(self, fecha_inicio, fecha_fin, subrogante=None):
        self.estado_disponibilidad = self.Disponibilidad.AUSENTE
        self.fecha_inicio_ausencia = fecha_inicio
        self.fecha_fin_ausencia = fecha_fin
        if subrogante:
            self.usuario_subrogante = subrogante
        self.save()

    def retornar(self):
        self.estado_disponibilidad = self.Disponibilidad.ACTIVO
        self.fecha_inicio_ausencia = None
        self.fecha_fin_ausencia = None
        self.usuario_subrogante = None
        self.save()


# ─────────────────────────────────────────────
# REGISTRO DE AUSENCIAS (historial)
# ─────────────────────────────────────────────
class Ausencia(models.Model):
    usuario         = models.ForeignKey(
        Usuario, on_delete=models.CASCADE, related_name='ausencias'
    )
    subrogante      = models.ForeignKey(
        Usuario, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='subrogancias'
    )
    fecha_inicio    = models.DateField()
    fecha_fin       = models.DateField()
    motivo          = models.CharField(max_length=200, blank=True)
    activa          = models.BooleanField(default=True)
    creado_en       = models.DateTimeField(auto_now_add=True)
    creado_por      = models.ForeignKey(
        Usuario, on_delete=models.SET_NULL,
        null=True, related_name='ausencias_registradas'
    )

    class Meta:
        db_table = 'ausencias'
        verbose_name = 'Ausencia'
        verbose_name_plural = 'Ausencias'
        ordering = ['-fecha_inicio']

    def __str__(self):
        return f"{self.usuario.nombre_completo} ausente {self.fecha_inicio} — {self.fecha_fin}"


# ─────────────────────────────────────────────
# PRODUCTO (catálogo global)
# ─────────────────────────────────────────────
class CategoriaProducto(models.TextChoices):
    FARMACO             = 'FARMACO', 'Fármaco / Medicamento'
    INSUMO_MEDICO       = 'INSUMO_MEDICO', 'Insumo Médico'
    EQUIPO_MEDICO       = 'EQUIPO_MEDICO', 'Equipo Médico'
    INSUMO_INFORMATICO  = 'INSUMO_INFORMATICO', 'Insumo Informático'
    MOBILIARIO          = 'MOBILIARIO', 'Mobiliario'
    SERVICIO            = 'SERVICIO', 'Servicio'
    MATERIAL_OFICINA    = 'MATERIAL_OFICINA', 'Material de Oficina'
    OTRO                = 'OTRO', 'Otro'


class ValidadorTecnico(models.TextChoices):
    """Unidad validadora según tipo de bien"""
    INGENIERIA_CLINICA  = 'INGENIERIA_CLINICA', 'Ingeniería Clínica'
    TI                  = 'TI', 'Tecnologías de la Información'
    FARMACIA            = 'FARMACIA', 'Farmacia y Droguería'
    ABASTECIMIENTO      = 'ABASTECIMIENTO', 'Abastecimiento General'
    NUTRICION           = 'NUTRICION', 'Nutrición y Dietética'
    RRHH                = 'RRHH', 'Recursos Humanos'
    INFRAESTRUCTURA     = 'INFRAESTRUCTURA', 'Infraestructura y Servicios Generales'


class Producto(models.Model):
    codigo              = models.CharField(max_length=50, unique=True, blank=True)
    nombre              = models.CharField(max_length=300)
    descripcion         = models.TextField(blank=True)
    categoria           = models.CharField(
        max_length=30, choices=CategoriaProducto.choices,
        default=CategoriaProducto.OTRO
    )
    unidad_medida       = models.CharField(max_length=50, default='unidad')
    precio_unitario     = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    stock_minimo        = models.IntegerField(default=0)
    stock_maximo        = models.IntegerField(default=0)
    tiene_fecha_vencimiento = models.BooleanField(default=False)
    requiere_fefo       = models.BooleanField(default=False)  # Crítico para fármacos
    unidad_validadora   = models.CharField(
        max_length=30, choices=ValidadorTecnico.choices,
        default=ValidadorTecnico.ABASTECIMIENTO
    )
    estado              = models.BooleanField(default=True)
    creado_en           = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'productos'
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'
        ordering = ['nombre']

    def __str__(self):
        return f"[{self.codigo}] {self.nombre}"
