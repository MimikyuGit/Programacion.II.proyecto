"""Convierte resultados del servicio y ORM en los datos que muestran las vistas."""
from dataclasses import replace

from database.consultas import listar_estadias, listar_pagos
from reports.consultas import filtrar_registros, resumir_recaudacion
from ui.datos import (
    Vehiculo, EstadiaPresente, SuscripcionDeEjemplo, PagoDeEjemplo, etiqueta_modalidad,
    normalizar_patente,
)


class ServicioInterfazSQLite:
    def __init__(self, servicio, session_factory):
        self.servicio = servicio
        self.session_factory = session_factory

    @staticmethod
    def _vehiculo(vehiculo):
        if vehiculo is None:
            return None
        return Vehiculo(vehiculo.patente, vehiculo.responsable, vehiculo.contacto)

    @staticmethod
    def _estadia(estadia, patente):
        return EstadiaPresente(
            patente, etiqueta_modalidad(estadia.modalidad), estadia.ingreso,
            estadia.salida, estadia.monto_cobrado,
        )

    def buscar_vehiculo(self, patente):
        return self._vehiculo(self.servicio.buscar_vehiculo(patente))

    def registrar_vehiculo(self, patente, nombre_responsable, telefono):
        return self._vehiculo(self.servicio.registrar_vehiculo(patente, nombre_responsable, telefono))

    def registrar_ingreso(self, patente, modalidad_solicitada="minuto", fecha_ingreso=None):
        estadia = self.servicio.registrar_ingreso(patente, modalidad_solicitada, fecha_ingreso)
        return self._estadia(estadia, normalizar_patente(patente))

    def registrar_salida(self, patente, fecha_salida=None):
        estadia, resultado = self.servicio.registrar_salida(patente, fecha_salida)
        cerrada = self._estadia(estadia, normalizar_patente(patente))
        return cerrada, replace(resultado, modalidad=etiqueta_modalidad(resultado.modalidad))

    def contratar_suscripcion_mensual(self, patente, fecha_inicio=None):
        sub = self.servicio.contratar_suscripcion_mensual(patente, fecha_inicio)
        return SuscripcionDeEjemplo(
            normalizar_patente(patente), sub.inicio, sub.termino, sub.monto_pagado,
        )

    def listar_presentes(self):
        return tuple(self._estadia(e, e.vehiculo.patente) for e in self.servicio.listar_presentes())

    def consultar_estadias(self, patente="", desde=None, hasta=None, modalidad=""):
        registros = tuple(self._estadia(e, e.vehiculo.patente) for e in listar_estadias(self.session_factory))
        return filtrar_registros(registros, "fecha_ingreso", patente, desde, hasta, modalidad)

    def consultar_pagos(self, patente="", desde=None, hasta=None, modalidad=""):
        registros = []
        for pago in listar_pagos(self.session_factory):
            origen = pago.estadia if pago.estadia_id is not None else pago.suscripcion
            registros.append(PagoDeEjemplo(
                origen.vehiculo.patente, pago.fecha, etiqueta_modalidad(pago.modalidad), pago.importe,
            ))
        return filtrar_registros(registros, "fecha_pago", patente, desde, hasta, modalidad)

    def consultar_recaudacion(self, patente="", desde=None, hasta=None, modalidad=""):
        return resumir_recaudacion(self.consultar_pagos(patente, desde, hasta, modalidad))
