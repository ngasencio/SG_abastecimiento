"""
Servicios de negocio — App requerimientos_fsc
Lógica de la cadena de validaciones y subrogancias
"""

from django.utils import timezone
from django.conf import settings


def resolver_validador(rol_requerido, departamento=None, subdireccion=None, tipo_bien=None):
    """
    Obtiene el usuario validador correcto según rol y disponibilidad.
    Si está ausente, retorna su subrogante activo.
    """
    from apps.usuarios.models import Usuario, Rol

    qs = Usuario.objects.filter(rol=rol_requerido, is_active=True)

    if rol_requerido == Rol.JEFATURA and departamento:
        qs = qs.filter(departamento=departamento)

    if rol_requerido == Rol.VALIDADOR_TECNICO and tipo_bien:
        qs = qs.filter(departamento__nombre__icontains=_unidad_validadora_label(tipo_bien))

    validador = qs.first()
    if validador:
        return validador.get_subrogante_activo()
    return None


def _unidad_validadora_label(unidad):
    labels = {
        'INGENIERIA_CLINICA': 'Ingeniería Clínica',
        'TI': 'Tecnología',
        'FARMACIA': 'Farmacia',
        'NUTRICION': 'Nutrición',
        'RRHH': 'Recursos Humanos',
        'INFRAESTRUCTURA': 'Infraestructura',
    }
    return labels.get(unidad, '')


def iniciar_cadena_validacion(fsc):
    """
    Crea los 4 pasos de validación según el tipo de FSC.
    FSC1 puede omitir algunos pasos.
    """
    from .models import ValidacionCadena, PasoValidacion, EstadoValidacion
    from apps.usuarios.models import Rol

    pasos = [1, 2, 3, 4]

    # Determinar validadores según jerarquía
    departamento = fsc.usuario_requirente.departamento

    validadores = {
        1: resolver_validador(Rol.VALIDADOR_TECNICO, tipo_bien=fsc.unidad_validadora),
        2: departamento.jefe if departamento else None,
        3: resolver_validador(Rol.FINANCIERO),
        4: resolver_validador(Rol.AUTORIDAD_ADMIN),
    }

    for paso in pasos:
        # FSC1 no requiere paso 4 de autoridad
        estado_inicial = EstadoValidacion.PENDIENTE
        if fsc.tipo_fsc == 'FSC1' and paso == 4:
            estado_inicial = EstadoValidacion.OMITIDO

        validador = validadores.get(paso)
        es_subrogante = False
        validador_real = None

        if validador and validador != validadores.get(paso):
            es_subrogante = True
            validador_real = validador

        ValidacionCadena.objects.get_or_create(
            fsc=fsc,
            paso=paso,
            defaults={
                'validador': validadores.get(paso),
                'validador_real': validador_real,
                'es_subrogante': es_subrogante,
                'estado': estado_inicial,
            }
        )

    # Cambiar estado FSC y notificar al primer validador
    if fsc.requiere_validacion_tecnica:
        fsc.estado = 'PENDIENTE_VALIDACION'
    else:
        fsc.estado = 'PENDIENTE_JEFATURA'
    fsc.save(update_fields=['estado'])

    _notificar_paso_actual(fsc)


def _notificar_paso_actual(fsc):
    """Notifica al validador del paso actual."""
    from apps.notificaciones.tasks import notificar_fsc_validacion
    try:
        notificar_fsc_validacion.delay(fsc.id)
    except Exception:
        pass  # Celery puede no estar disponible en desarrollo


def procesar_validacion(fsc, paso, accion, validador_real, comentario=''):
    """
    Procesa la aprobación o rechazo de un paso de la cadena.
    """
    from django.utils import timezone
    from .models import ValidacionCadena, EstadoValidacion, EstadoFSC

    try:
        validacion = ValidacionCadena.objects.get(fsc=fsc, paso=paso)
    except ValidacionCadena.DoesNotExist:
        raise ValueError(f"Paso {paso} no existe para esta solicitud")

    validacion.estado = EstadoValidacion.APROBADO if accion == 'APROBAR' else EstadoValidacion.RECHAZADO
    validacion.validador_real = validador_real
    validacion.es_subrogante = (validador_real != validacion.validador)
    validacion.comentario = comentario
    validacion.fecha_resolucion = timezone.now()
    validacion.save()

    if accion == 'RECHAZAR':
        fsc.estado = EstadoFSC.RECHAZADO
        fsc.save(update_fields=['estado'])
        _notificar_rechazo(fsc, validador_real, comentario)
        return

    # Avanzar al siguiente paso
    siguiente_paso = paso + 1
    siguiente_validacion = ValidacionCadena.objects.filter(
        fsc=fsc, paso=siguiente_paso
    ).exclude(estado='OMITIDO').first()

    if siguiente_validacion:
        _actualizar_estado_fsc(fsc, siguiente_paso)
        _notificar_paso_actual(fsc)
    else:
        # Todos los pasos completados → derivar al comprador
        fsc.estado = EstadoFSC.AUTORIZADO
        fsc.save(update_fields=['estado'])
        _derivar_a_comprador(fsc)


def _actualizar_estado_fsc(fsc, siguiente_paso):
    from .models import EstadoFSC
    mapa = {
        1: EstadoFSC.PENDIENTE_VALIDACION,
        2: EstadoFSC.PENDIENTE_JEFATURA,
        3: EstadoFSC.PENDIENTE_FINANZAS,
        4: EstadoFSC.PENDIENTE_AUTORIDAD,
    }
    fsc.estado = mapa.get(siguiente_paso, fsc.estado)
    fsc.save(update_fields=['estado'])


def _derivar_a_comprador(fsc):
    """Asigna automáticamente un comprador disponible."""
    from apps.usuarios.models import Usuario, Rol
    from .models import EstadoFSC

    comprador = Usuario.objects.filter(
        rol=Rol.COMPRADOR, is_active=True,
        estado_disponibilidad='ACTIVO'
    ).first()

    if comprador:
        fsc.comprador = comprador
        fsc.estado = EstadoFSC.DERIVADO_COMPRADOR
        fsc.fecha_derivado = timezone.now()
        fsc.save(update_fields=['comprador', 'estado', 'fecha_derivado'])

    from apps.notificaciones.tasks import notificar_fsc_derivado
    try:
        notificar_fsc_derivado.delay(fsc.id)
    except Exception:
        pass


def _notificar_rechazo(fsc, validador, comentario):
    from apps.notificaciones.tasks import notificar_fsc_rechazado
    try:
        notificar_fsc_rechazado.delay(fsc.id, validador.id, comentario)
    except Exception:
        pass


def generar_pdf_fsc(fsc_id):
    """
    Genera PDF del formulario FSC usando ReportLab.
    Retorna contenido bytes del PDF.
    """
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.units import cm
    import io

    from .models import FormularioSolicitudCompra
    fsc = FormularioSolicitudCompra.objects.select_related(
        'usuario_requirente', 'comprador'
    ).prefetch_related('fsc_productos__producto', 'adjuntos', 'validaciones__validador').get(pk=fsc_id)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=2*cm, leftMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)

    styles = getSampleStyleSheet()
    story = []

    # Encabezado
    story.append(Paragraph(
        "<b>SERVICIO DE SALUD OSORNO</b><br/>Departamento de Abastecimiento",
        styles['Title']
    ))
    story.append(Paragraph(
        f"<b>FORMULARIO DE SOLICITUD DE COMPRA</b><br/>Folio: {fsc.folio} | Tipo: {fsc.get_tipo_fsc_display()}",
        styles['Heading2']
    ))
    story.append(Spacer(1, 0.5*cm))

    # Datos del requirente
    datos_req = [
        ['Campo', 'Valor'],
        ['Requirente', fsc.usuario_requirente.nombre_completo],
        ['Unidad', fsc.unidad_requirente],
        ['Correo', fsc.correo_requirente],
        ['Fecha Solicitud', fsc.fecha_solicitud.strftime('%d/%m/%Y %H:%M')],
        ['Estado', fsc.get_estado_display()],
        ['Monto Estimado', f"${fsc.monto_estimado:,.0f} {fsc.moneda}"],
        ['Mecanismo Sugerido', fsc.get_mecanismo_sugerido_display() if fsc.mecanismo_sugerido else 'Sin determinar'],
    ]
    tabla_req = Table(datos_req, colWidths=[5*cm, 12*cm])
    tabla_req.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
    ]))
    story.append(tabla_req)
    story.append(Spacer(1, 0.5*cm))

    # Requerimiento
    story.append(Paragraph("<b>Descripción del Requerimiento:</b>", styles['Heading3']))
    story.append(Paragraph(fsc.requerimiento, styles['Normal']))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("<b>Objetivo de la Compra:</b>", styles['Heading3']))
    story.append(Paragraph(fsc.objetivo_compra, styles['Normal']))
    story.append(Spacer(1, 0.5*cm))

    # Productos
    productos = fsc.fsc_productos.select_related('producto').all()
    if productos:
        story.append(Paragraph("<b>Productos Solicitados:</b>", styles['Heading3']))
        prod_data = [['Código', 'Producto', 'Unidad', 'Cantidad', 'P. Unitario', 'Subtotal']]
        for p in productos:
            prod_data.append([
                p.producto.codigo,
                p.producto.nombre[:40],
                p.producto.unidad_medida,
                str(p.cantidad_solicitada),
                f"${p.precio_unitario_estimado:,.0f}",
                f"${p.subtotal():,.0f}",
            ])
        t_prod = Table(prod_data, colWidths=[2.5*cm, 6*cm, 2*cm, 2*cm, 2.5*cm, 2*cm])
        t_prod.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2e6da4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
        ]))
        story.append(t_prod)
        story.append(Spacer(1, 0.5*cm))

    # Cadena de validaciones
    validaciones = fsc.validaciones.select_related('validador', 'validador_real').all()
    if validaciones:
        story.append(Paragraph("<b>Cadena de Aprobaciones:</b>", styles['Heading3']))
        val_data = [['Paso', 'Etapa', 'Validador', 'Estado', 'Fecha', 'Comentario']]
        for v in validaciones:
            val_data.append([
                str(v.paso),
                v.get_paso_display(),
                v.validador_real.nombre_completo if v.validador_real else (
                    v.validador.nombre_completo if v.validador else '—'),
                v.get_estado_display(),
                v.fecha_resolucion.strftime('%d/%m/%Y') if v.fecha_resolucion else '—',
                v.comentario[:30] if v.comentario else '',
            ])
        t_val = Table(val_data, colWidths=[1*cm, 4*cm, 4*cm, 2.5*cm, 2*cm, 3.5*cm])
        t_val.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
        ]))
        story.append(t_val)

    doc.build(story)
    buffer.seek(0)
    return buffer.read()
