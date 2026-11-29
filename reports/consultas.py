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
