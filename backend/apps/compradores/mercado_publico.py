"""
Integración con API de Mercado Público
Servicio de sincronización bidireccional
"""

import requests
from django.conf import settings
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

MP_API_BASE = settings.MERCADO_PUBLICO_API_URL
MP_API_KEY  = settings.MERCADO_PUBLICO_API_KEY


def _get_headers():
    return {'ticket': MP_API_KEY}


def sincronizar_licitacion(id_mp: str) -> dict:
    """
    Consulta la API de Mercado Público por el código de licitación.
    Retorna los datos del proceso o lanza excepción.
    """
    # Detectar tipo de proceso (licitación, OC, cotización)
    if id_mp.startswith('OC'):
        return _get_orden_compra(id_mp)
    else:
        return _get_licitacion(id_mp)


def _get_licitacion(codigo: str) -> dict:
    """Obtiene datos de una licitación por código."""
    try:
        url = f"{MP_API_BASE}/licitaciones/{codigo}"
        resp = requests.get(url, headers=_get_headers(), timeout=15)
        resp.raise_for_status()
        data = resp.json()
        return _procesar_datos_licitacion(data, codigo)
    except requests.exceptions.ConnectionError:
        logger.warning(f"[MP-API] Sin conexión para licitación {codigo}")
        return _datos_simulados(codigo)
    except requests.exceptions.HTTPError as e:
        logger.error(f"[MP-API] Error HTTP {e.response.status_code} para {codigo}")
        raise


def _get_orden_compra(codigo: str) -> dict:
    """Obtiene datos de una Orden de Compra."""
    try:
        url = f"{MP_API_BASE}/ordenesdecompra/{codigo}"
        resp = requests.get(url, headers=_get_headers(), timeout=15)
        resp.raise_for_status()
        data = resp.json()
        return _procesar_datos_oc(data, codigo)
    except requests.exceptions.ConnectionError:
        return _datos_simulados(codigo, tipo='OC')
    except Exception as e:
        logger.error(f"[MP-API] Error al obtener OC {codigo}: {e}")
        raise


def _procesar_datos_licitacion(data: dict, codigo: str) -> dict:
    """Normaliza la respuesta de la API de licitaciones."""
    licitacion = data.get('Listado', [{}])[0] if data.get('Listado') else {}
    return {
        'codigo': codigo,
        'nombre': licitacion.get('Nombre', ''),
        'estado': _normalizar_estado_mp(licitacion.get('CodigoEstado', '')),
        'estado_texto': licitacion.get('Estado', ''),
        'fecha_publicacion': licitacion.get('FechaPublicacion', ''),
        'fecha_cierre': licitacion.get('FechaCierre', ''),
        'fecha_adjudicacion': licitacion.get('FechaAdjudicacion', ''),
        'organismo': licitacion.get('NombreOrganismo', ''),
        'monto': licitacion.get('MontoEstimado', 0),
        'url': f"https://www.mercadopublico.cl/Procurement/Modules/RFB/DetailsAcquisition.aspx?idlicitacion={codigo}",
        'oferentes': licitacion.get('CantidadOfertas', 0),
        'adjudicado_a': licitacion.get('NombreAdjudicatario', ''),
        'monto_adjudicado': licitacion.get('MontoAdjudicado', 0),
        'items': licitacion.get('Items', {}).get('Listado', []),
        'hitos': _extraer_hitos(licitacion),
        'raw': data,
    }


def _procesar_datos_oc(data: dict, codigo: str) -> dict:
    """Normaliza la respuesta de la API de OC."""
    oc = data.get('Listado', [{}])[0] if data.get('Listado') else {}
    return {
        'codigo': codigo,
        'nombre': oc.get('Nombre', ''),
        'estado': 'ORDEN_EMITIDA',
        'estado_texto': oc.get('Estado', ''),
        'fecha_publicacion': oc.get('FechaCreacion', ''),
        'fecha_cierre': '',
        'proveedor': oc.get('NombreProveedor', ''),
        'monto': oc.get('Monto', 0),
        'url': f"https://www.mercadopublico.cl/Procurement/Modules/OC/DetailsPurchaseOrder.aspx?oc={codigo}",
        'raw': data,
    }


def _extraer_hitos(licitacion: dict) -> list:
    """Extrae fechas clave como hitos del proceso."""
    hitos = []
    campos_hitos = [
        ('FechaPublicacion', 'Publicación'),
        ('FechasInicioRespuestas', 'Inicio de Preguntas'),
        ('FechaFinalRespuestas', 'Cierre de Preguntas'),
        ('FechaCierre', 'Cierre de Recepción de Ofertas'),
        ('FechaActoAperturaTecnica', 'Apertura Técnica'),
        ('FechaActoAperturaEconomica', 'Apertura Económica'),
        ('FechaEstimadaAdjudicacion', 'Adjudicación Estimada'),
        ('FechaAdjudicacion', 'Adjudicación Real'),
    ]
    for campo, nombre in campos_hitos:
        valor = licitacion.get(campo)
        if valor:
            hitos.append({'nombre': nombre, 'fecha': valor, 'completado': bool(valor)})
    return hitos


def _normalizar_estado_mp(codigo_estado):
    """Mapea código de estado de MP a estado interno."""
    mapa = {
        '5': 'PUBLICADA',
        '6': 'CERRADA',
        '7': 'DESIERTA',
        '8': 'ADJUDICADA',
        '9': 'REVOCADA',
        '18': 'SUSPENDIDA',
    }
    return mapa.get(str(codigo_estado), 'PUBLICADA')


def _datos_simulados(codigo: str, tipo='LICITACION') -> dict:
    """
    Retorna datos simulados cuando la API no está disponible.
    Útil para desarrollo/testing.
    """
    return {
        'codigo': codigo,
        'nombre': f'[SIMULADO] Proceso {codigo}',
        'estado': 'PUBLICADA',
        'estado_texto': 'Publicada (datos simulados — sin conexión a MP)',
        'fecha_publicacion': str(timezone.now().date()),
        'fecha_cierre': '',
        'monto': 0,
        'url': f'https://www.mercadopublico.cl',
        'simulado': True,
        'hitos': [
            {'nombre': 'Publicación', 'fecha': str(timezone.now().date()), 'completado': True},
            {'nombre': 'Cierre', 'fecha': '', 'completado': False},
        ],
        'raw': {},
    }


def aplicar_sincronizacion_a_gestion(gestion, datos_mp: dict):
    """
    Actualiza el modelo GestionCompra con los datos sincronizados desde MP.
    """
    from .models import GestionCompra, HitoCompraMP, HistorialEstadoCompra, EstadoCompraMP

    estado_anterior = gestion.estado_mp
    nuevo_estado = datos_mp.get('estado', estado_anterior)

    gestion.estado_mp = nuevo_estado
    gestion.url_licitacion_mp = datos_mp.get('url', '')
    gestion.proveedor_adjudicado = datos_mp.get('adjudicado_a', '')
    if datos_mp.get('monto_adjudicado'):
        gestion.monto_adjudicado = datos_mp['monto_adjudicado']
    gestion.datos_mp_json = datos_mp.get('raw', {})
    gestion.ultima_sincronizacion = timezone.now()
    gestion.save()

    # Registrar historial
    if estado_anterior != nuevo_estado:
        HistorialEstadoCompra.objects.create(
            gestion=gestion,
            estado_anterior=estado_anterior,
            estado_nuevo=nuevo_estado,
            descripcion=f"Sincronización automática desde API Mercado Público",
        )

    # Actualizar/crear hitos
    for hito_data in datos_mp.get('hitos', []):
        HitoCompraMP.objects.update_or_create(
            gestion=gestion,
            nombre_hito=hito_data['nombre'],
            defaults={
                'fecha_estimada': hito_data.get('fecha') or None,
                'completado': hito_data.get('completado', False),
            }
        )

    return gestion
