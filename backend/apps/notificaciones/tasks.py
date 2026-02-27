"""
Tareas Celery — Sistema de Notificaciones y Alertas Automáticas
ERP Abastecimiento HSO
"""

from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


def _crear_notificacion(destinatario, tipo, titulo, mensaje, referencia_id=None, referencia_tipo=''):
    """Crea notificación en BD y envía email si usuario está disponible."""
    from .models import Notificacion
    notif = Notificacion.objects.create(
        destinatario=destinatario,
        tipo=tipo,
        titulo=titulo,
        mensaje=mensaje,
        referencia_id=referencia_id,
        referencia_tipo=referencia_tipo,
    )
    # Envío email si usuario activo
    if destinatario.is_active and destinatario.correo_electronico:
        try:
            send_mail(
                subject=f"[ERP HSO] {titulo}",
                message=mensaje,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[destinatario.correo_electronico],
                fail_silently=True,
            )
            notif.enviada_email = True
            notif.fecha_envio_email = timezone.now()
            notif.save(update_fields=['enviada_email', 'fecha_envio_email'])
        except Exception as e:
            logger.error(f"Error enviando email a {destinatario.correo_electronico}: {e}")
    return notif


@shared_task
def notificar_fsc_validacion(fsc_id):
    """Notifica al validador del paso actual del FSC."""
    from apps.requerimientos_fsc.models import FormularioSolicitudCompra, ValidacionCadena, EstadoValidacion

    try:
        fsc = FormularioSolicitudCompra.objects.select_related('usuario_requirente').get(pk=fsc_id)
        validacion_pendiente = ValidacionCadena.objects.filter(
            fsc=fsc, estado=EstadoValidacion.PENDIENTE
        ).select_related('validador').first()

        if not validacion_pendiente or not validacion_pendiente.validador:
            return

        destinatario = validacion_pendiente.validador.get_subrogante_activo()
        _crear_notificacion(
            destinatario=destinatario,
            tipo='FSC_VALIDACION',
            titulo=f"Solicitud de Compra pendiente de su aprobación — FSC {fsc.folio}",
            mensaje=(
                f"Estimado/a {destinatario.nombre_completo},\n\n"
                f"Se requiere su aprobación en el Formulario de Solicitud de Compra:\n"
                f"Folio: {fsc.folio}\n"
                f"Requirente: {fsc.usuario_requirente.nombre_completo}\n"
                f"Unidad: {fsc.unidad_requirente}\n"
                f"Requerimiento: {fsc.requerimiento[:200]}\n"
                f"Monto estimado: ${fsc.monto_estimado:,.0f} {fsc.moneda}\n\n"
                f"Etapa: {validacion_pendiente.get_paso_display()}\n\n"
                f"Ingrese al sistema ERP para revisar y aprobar/rechazar esta solicitud.\n"
            ),
            referencia_id=fsc.id,
            referencia_tipo='FSC',
        )
    except Exception as e:
        logger.error(f"Error en notificar_fsc_validacion (FSC {fsc_id}): {e}")


@shared_task
def notificar_fsc_rechazado(fsc_id, validador_id, comentario):
    """Notifica al requirente que su FSC fue rechazado."""
    from apps.requerimientos_fsc.models import FormularioSolicitudCompra
    from apps.usuarios.models import Usuario

    try:
        fsc = FormularioSolicitudCompra.objects.get(pk=fsc_id)
        validador = Usuario.objects.get(pk=validador_id)
        _crear_notificacion(
            destinatario=fsc.usuario_requirente,
            tipo='FSC_RECHAZADO',
            titulo=f"Su Solicitud de Compra FSC {fsc.folio} fue rechazada",
            mensaje=(
                f"Estimado/a {fsc.usuario_requirente.nombre_completo},\n\n"
                f"Su Solicitud de Compra ha sido rechazada por {validador.nombre_completo}.\n\n"
                f"Motivo: {comentario or 'Sin comentario adicional'}\n\n"
                f"Para más información, ingrese al sistema ERP."
            ),
            referencia_id=fsc.id,
            referencia_tipo='FSC',
        )
    except Exception as e:
        logger.error(f"Error en notificar_fsc_rechazado: {e}")


@shared_task
def notificar_fsc_derivado(fsc_id):
    """Notifica al comprador asignado cuando se deriva un FSC."""
    from apps.requerimientos_fsc.models import FormularioSolicitudCompra

    try:
        fsc = FormularioSolicitudCompra.objects.select_related('comprador', 'usuario_requirente').get(pk=fsc_id)
        if not fsc.comprador:
            return
        _crear_notificacion(
            destinatario=fsc.comprador,
            tipo='FSC_DERIVADO',
            titulo=f"Nueva solicitud de compra asignada — FSC {fsc.folio}",
            mensaje=(
                f"Estimado/a {fsc.comprador.nombre_completo},\n\n"
                f"Se le ha asignado una nueva solicitud de compra:\n"
                f"Folio: {fsc.folio}\n"
                f"Tipo: {fsc.get_tipo_fsc_display()}\n"
                f"Mecanismo sugerido: {fsc.get_mecanismo_sugerido_display()}\n"
                f"Monto estimado: ${fsc.monto_estimado:,.0f} {fsc.moneda}\n"
                f"Requirente: {fsc.usuario_requirente.nombre_completo}\n\n"
                f"Ingrese al panel de compradores para gestionar este proceso."
            ),
            referencia_id=fsc.id,
            referencia_tipo='FSC',
        )
    except Exception as e:
        logger.error(f"Error en notificar_fsc_derivado: {e}")


@shared_task
def notificar_ausencia(usuario_id, subrogante_id=None):
    """Notifica al subrogante sobre inicio de ausencia."""
    from apps.usuarios.models import Usuario

    try:
        usuario = Usuario.objects.get(pk=usuario_id)
        if subrogante_id:
            subrogante = Usuario.objects.get(pk=subrogante_id)
            _crear_notificacion(
                destinatario=subrogante,
                tipo='AUSENCIA_INICIO',
                titulo=f"Ha sido designado como subrogante de {usuario.nombre_completo}",
                mensaje=(
                    f"Estimado/a {subrogante.nombre_completo},\n\n"
                    f"Ha sido designado como subrogante de {usuario.nombre_completo} "
                    f"durante el período {usuario.fecha_inicio_ausencia} al {usuario.fecha_fin_ausencia}.\n\n"
                    f"Durante este período, recibirá las solicitudes de aprobación correspondientes a "
                    f"{usuario.nombre_completo}. El flujo se restaurará automáticamente al retorno del titular."
                ),
                referencia_id=usuario.id,
                referencia_tipo='USUARIO',
            )
    except Exception as e:
        logger.error(f"Error en notificar_ausencia: {e}")


@shared_task
def verificar_alertas_contratos():
    """
    Tarea periódica: verifica contratos por vencer y con saldo crítico.
    Se ejecuta diariamente.
    """
    from apps.contratos.models import Contrato
    from apps.usuarios.models import Usuario, Rol

    hoy = timezone.now().date()
    alertas_enviadas = 0

    # Contratos por vencer en 6 meses
    contratos_por_vencer = Contrato.objects.filter(
        estado='VIGENTE',
        alerta_vencimiento_enviada=False,
        vigencia_fin__lte=hoy + timezone.timedelta(days=180),
        vigencia_fin__gte=hoy,
    )

    responsables_abastecimiento = Usuario.objects.filter(rol=Rol.ABASTECIMIENTO, is_active=True)

    for contrato in contratos_por_vencer:
        for responsable in responsables_abastecimiento:
            _crear_notificacion(
                destinatario=responsable,
                tipo='CONTRATO_VENCIMIENTO',
                titulo=f"⚠️ Contrato próximo a vencer — {contrato.numero_contrato}",
                mensaje=(
                    f"El contrato {contrato.numero_contrato} — {contrato.nombre_contrato}\n"
                    f"vence el {contrato.vigencia_fin} ({contrato.dias_para_vencer} días).\n"
                    f"Proveedor: {contrato.proveedor_nombre}\n"
                    f"Inicie el proceso de renovación o nueva licitación."
                ),
                referencia_id=contrato.id,
                referencia_tipo='CONTRATO',
            )
        contrato.alerta_vencimiento_enviada = True
        contrato.fecha_alerta_vencimiento = hoy
        contrato.save(update_fields=['alerta_vencimiento_enviada', 'fecha_alerta_vencimiento'])
        alertas_enviadas += 1

    # Contratos con saldo < 30%
    from apps.contratos.models import Contrato
    contratos_saldo_bajo = Contrato.objects.filter(estado='VIGENTE', alerta_saldo_enviada=False)
    for contrato in contratos_saldo_bajo:
        if contrato.alerta_saldo_activa:
            for responsable in responsables_abastecimiento:
                _crear_notificacion(
                    destinatario=responsable,
                    tipo='CONTRATO_SALDO',
                    titulo=f"⚠️ Saldo crítico en contrato {contrato.numero_contrato}",
                    mensaje=(
                        f"El contrato {contrato.numero_contrato} tiene un saldo del "
                        f"{contrato.porcentaje_saldo:.1f}% (${contrato.saldo:,.0f} de ${contrato.monto_total:,.0f}).\n"
                        f"Considere ampliar el contrato o iniciar nuevo proceso."
                    ),
                    referencia_id=contrato.id,
                    referencia_tipo='CONTRATO',
                )
            contrato.alerta_saldo_enviada = True
            contrato.save(update_fields=['alerta_saldo_enviada'])
            alertas_enviadas += 1

    return f"Alertas de contratos enviadas: {alertas_enviadas}"


@shared_task
def verificar_plazos_pago():
    """
    Tarea periódica: verifica facturas próximas a vencer el plazo de 30 días.
    """
    from apps.finanzas.models import Factura, EstadoFactura

    hoy = timezone.now().date()
    limite = hoy + timezone.timedelta(days=5)  # Alerta con 5 días de anticipación

    facturas_criticas = Factura.objects.filter(
        estado=EstadoFactura.PENDIENTE_PAGO,
        fecha_limite_pago__lte=limite,
        fecha_limite_pago__gte=hoy,
        alerta_enviada=False,
    )

    for factura in facturas_criticas:
        if factura.responsable_pago:
            _crear_notificacion(
                destinatario=factura.responsable_pago,
                tipo='PAGO_PLAZO',
                titulo=f"⚠️ Plazo de pago próximo a vencer — Factura {factura.numero_factura}",
                mensaje=(
                    f"La factura {factura.numero_factura} de {factura.proveedor_nombre}\n"
                    f"vence el {factura.fecha_limite_pago} (Ley 21.131 — 30 días).\n"
                    f"Monto: ${factura.monto_total:,.0f}\n"
                    f"Gestione el pago a la brevedad para evitar infracciones normativas."
                ),
                referencia_id=factura.id,
                referencia_tipo='FACTURA',
            )
            factura.alerta_enviada = True
            factura.save(update_fields=['alerta_enviada'])

    return f"Alertas de pago enviadas: {facturas_criticas.count()}"


@shared_task
def verificar_retorno_ausencias():
    """
    Tarea diaria: restaura automáticamente usuarios cuya ausencia terminó.
    """
    from apps.usuarios.models import Usuario, Ausencia

    hoy = timezone.now().date()
    ausencias_terminadas = Ausencia.objects.filter(
        activa=True, fecha_fin__lt=hoy
    ).select_related('usuario')

    for ausencia in ausencias_terminadas:
        ausencia.usuario.retornar()
        ausencia.activa = False
        ausencia.save(update_fields=['activa'])

    return f"Ausencias cerradas automáticamente: {ausencias_terminadas.count()}"


@shared_task
def verificar_alertas_dip():
    """
    Tarea periódica (marzo y septiembre): alerta sobre DIP pendientes.
    """
    from apps.cumplimiento.models import DeclaracionIntereses
    from apps.usuarios.models import Usuario

    pendientes = DeclaracionIntereses.objects.filter(
        estado='PENDIENTE_ACTUALIZACION'
    ).select_related('usuario')

    for dip in pendientes:
        _crear_notificacion(
            destinatario=dip.usuario,
            tipo='DIP_ACTUALIZACION',
            titulo='⚠️ Actualización de Declaración de Intereses y Patrimonio requerida',
            mensaje=(
                f"Estimado/a {dip.usuario.nombre_completo},\n\n"
                f"Debe actualizar su Declaración de Intereses y Patrimonio (DIP).\n"
                f"Última actualización: {dip.fecha_ultima_actualizacion or 'Sin registro'}\n"
                f"Por favor, proceda a actualizar su declaración en el sistema."
            ),
            referencia_id=dip.id,
            referencia_tipo='DIP',
        )

    return f"Alertas DIP enviadas: {pendientes.count()}"
