from functools import reduce


def filtrar_registros(registros, campo_fecha, patente="", desde=None, hasta=None, modalidad=""):
    """Selecciona registros sin modificar los datos recibidos ni acceder a la BD."""
    patente = patente.strip().upper().replace("-", "").replace(" ", "")
    return tuple(filter(
        lambda r: (
            (not patente or r.patente == patente)
            and (not modalidad or r.modalidad == modalidad)
            and (desde is None or getattr(r, campo_fecha).date() >= desde)
            and (hasta is None or getattr(r, campo_fecha).date() <= hasta)
        ), registros,
    ))


def resumir_recaudacion(pagos):
    """Calcula totales desde los pagos recibidos, incluidos conjuntos vacíos."""
    pagos = tuple(pagos)
    desglose = {}
    for modalidad in ("Por minuto", "Diaria", "Mensual"):
        seleccionados = filter(lambda pago: pago.modalidad == modalidad, pagos)
        importes = map(lambda pago: pago.monto, seleccionados)
        desglose[modalidad] = reduce(lambda total, importe: total + importe, importes, 0)
    return {"total": sum(desglose.values()), "desglose": desglose}


def obtener_patente_pago(pago):
    if pago.estadia is not None:
        return pago.estadia.vehiculo.patente

    if pago.suscripcion is not None:
        return pago.suscripcion.vehiculo.patente

    return None


# Filtros de estadias

def filtrar_estadias(
    estadias,
    patente=None,
    desde=None,
    hasta=None,
    modalidad=None
):
    return list(filter(
        lambda e: (
            (patente is None or
             e.vehiculo.patente == patente)
            and
            (desde is None or e.ingreso >= desde)
            and
            (hasta is None or e.ingreso <= hasta)
            and
            (modalidad is None or
             e.modalidad == modalidad)
        ),
        estadias
    ))


# Filtros de pagos

def filtrar_pagos(
    pagos,
    patente=None,
    desde=None,
    hasta=None,
    modalidad=None
):
    return list(filter(
        lambda p: (
            (patente is None or
             obtener_patente_pago(p) == patente)
            and
            (desde is None or p.fecha >= desde)
            and
            (hasta is None or p.fecha <= hasta)
            and
            (modalidad is None or
             p.modalidad == modalidad)
        ),
        pagos
    ))


# Calculo de recaudacion x modalidad y total

def calcular_recaudacion_total(pagos):
    return reduce(
        lambda total, pago: total + pago.importe,
        pagos,
        0
    )


def calcular_recaudacion_por_modalidad(pagos):
    pagos = list(pagos)

    return {
        modalidad: calcular_recaudacion_total(
            filtrar_pagos(
                pagos,
                modalidad=modalidad
            )
        )
        for modalidad in ("minuto", "diario", "mensual")
    }


def calcular_recaudacion(
    pagos,
    desde=None,
    hasta=None
):
    filtrados = filtrar_pagos(
        pagos,
        desde=desde,
        hasta=hasta
    )

    return {
        "total": calcular_recaudacion_total(filtrados),
        **calcular_recaudacion_por_modalidad(filtrados)
    }


# Transformacion de registros para la interfaz

def transformar_estadias(estadias):
    return list(map(
        lambda e: {
            "patente": e.vehiculo.patente,
            "ingreso": e.ingreso,
            "salida": e.salida,
            "modalidad": e.modalidad,
            "estado": (
                "Presente"
                if e.salida is None
                else "Retirado"
            )
        },
        estadias
    ))


def transformar_pagos(pagos):
    return list(map(
        lambda p: {
            "patente": obtener_patente_pago(p),
            "fecha": p.fecha,
            "modalidad": p.modalidad,
            "importe": p.importe
        },
        pagos
    ))
