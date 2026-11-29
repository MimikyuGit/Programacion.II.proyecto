import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from domain.modalidades import CobroDiario, CobroMensual, CobroPorMinuto, ResultadoCobro


@dataclass(frozen=True)
class Vehiculo:
    patente: str
    nombre_responsable: str
    telefono: str
    marca: str = ""
    modelo: str = ""


@dataclass(frozen=True)
class EstadiaPresente:
    patente: str
    modalidad: str
    fecha_ingreso: datetime
    fecha_salida: datetime | None = None
    monto_cobrado: int | None = None


class ResultadoIngreso(Protocol):
    @property
    def modalidad(self) -> str: ...


@dataclass(frozen=True)
class SuscripcionDeEjemplo:
    patente: str
    fecha_inicio: datetime
    fecha_termino: datetime
    monto_pagado: int


@dataclass(frozen=True)
class PagoDeEjemplo:
    patente: str
    fecha_pago: datetime
    modalidad: str
    monto: int


MODALIDADES_INGRESO = {"minuto": "Por minuto", "diaria": "Diaria"}


VEHICULOS_DE_EJEMPLO = {
    "ABCD12": Vehiculo("ABCD12", "Responsable de ejemplo", "000000", "Toyota", "Yaris"),
    "EFGH34": Vehiculo("EFGH34", "Responsable de ejemplo", "000000", "Hyundai", "Accent"),
}


def normalizar_patente(patente: str) -> str:
    return patente.strip().upper().replace("-", "").replace(" ", "")


def validar_patente(patente: str) -> str:
    patente = normalizar_patente(patente)
    if not re.fullmatch(r"[A-Z0-9]{2,10}", patente):
        raise ValueError(
            "La patente no puede estar vacía y debe tener formato alfanumérico válido."
        )
    return patente


class ServicioVehiculosDeEjemplo:
    def __init__(self) -> None:
        self.vehiculos = VEHICULOS_DE_EJEMPLO.copy()
        self.estadias_presentes: dict[str, EstadiaPresente] = {}
        self.suscripciones: list[SuscripcionDeEjemplo] = []
        self.estadias_cerradas: list[EstadiaPresente] = []
        self.pagos: list[PagoDeEjemplo] = []

    def contratar_suscripcion_mensual(
        self, patente: str, fecha_inicio: datetime | None = None,
        *, fecha_pago: datetime | None = None,
    ) -> SuscripcionDeEjemplo:
        patente = validar_patente(patente)
        if patente not in self.vehiculos:
            raise ValueError(f"No existe vehículo registrado con patente {patente}.")
        inicio = fecha_inicio or datetime.now()
        mensual = CobroMensual()
        termino = mensual.calcular_fecha_termino(inicio)
        if any(
            sub.patente == patente and inicio < sub.fecha_termino and termino > sub.fecha_inicio
            for sub in self.suscripciones
        ):
            raise ValueError("El vehículo ya tiene una suscripción que se superpone con ese período.")
        resultado = mensual.calcular_cobro(inicio, termino)
        suscripcion = SuscripcionDeEjemplo(patente, inicio, termino, resultado.monto_total)
        self.suscripciones.append(suscripcion)
        self.pagos.append(PagoDeEjemplo(patente, fecha_pago or datetime.now(), "Mensual", resultado.monto_total))
        return suscripcion

    def buscar_vehiculo(self, patente: str) -> Vehiculo | None:
        return self.vehiculos.get(patente)

    def registrar_vehiculo(
        self, patente: str, nombre_responsable: str, telefono: str
    ) -> Vehiculo:
        patente = validar_patente(patente)
        nombre_responsable = nombre_responsable.strip()
        telefono = telefono.strip()

        if not nombre_responsable:
            raise ValueError("El nombre del responsable no puede estar vacío.")
        if len(telefono) < 6:
            raise ValueError("El teléfono de contacto no es válido.")
        if patente in self.vehiculos:
            raise ValueError(f"Ya existe un vehículo registrado con la patente {patente}.")

        vehiculo = Vehiculo(patente, nombre_responsable, telefono)
        self.vehiculos[patente] = vehiculo
        return vehiculo

    def registrar_ingreso(
        self,
        patente: str,
        modalidad_solicitada: str = "minuto",
        fecha_ingreso: datetime | None = None,
    ) -> EstadiaPresente:
        patente = validar_patente(patente)
        if patente not in self.vehiculos:
            raise ValueError(f"No existe vehículo registrado con patente {patente}.")
        if patente in self.estadias_presentes:
            raise ValueError(
                f"El vehículo {patente} ya tiene una estadía activa en el estacionamiento."
            )

        modalidad = MODALIDADES_INGRESO.get(modalidad_solicitada)
        if modalidad is None:
            raise ValueError(f"Modalidad de ingreso no disponible: {modalidad_solicitada}.")

        ingreso = fecha_ingreso or datetime.now()
        if any(
            sub.patente == patente
            and CobroMensual.esta_vigente(sub.fecha_inicio, sub.fecha_termino, ingreso)
            for sub in self.suscripciones
        ):
            modalidad = "Mensual"
        estadia = EstadiaPresente(patente, modalidad, ingreso)
        self.estadias_presentes[patente] = estadia
        return estadia

    def listar_presentes(self) -> tuple[EstadiaPresente, ...]:
        return tuple(self.estadias_presentes.values())

    def registrar_salida(
        self, patente: str, fecha_salida: datetime | None = None
    ) -> tuple[EstadiaPresente, ResultadoCobro]:
        patente = validar_patente(patente)
        if patente not in self.vehiculos:
            raise ValueError(f"No existe vehículo registrado con patente {patente}.")
        estadia = self.estadias_presentes.get(patente)
        if estadia is None:
            raise ValueError(
                f"El vehículo {patente} no tiene una estadía activa para registrar salida."
            )
        salida = fecha_salida or datetime.now()
        modalidades = {
            "Por minuto": CobroPorMinuto(), "Diaria": CobroDiario(), "Mensual": CobroMensual()
        }
        resultado = modalidades[estadia.modalidad].calcular_cobro(
            estadia.fecha_ingreso, salida, cubierto_por_mensual=estadia.modalidad == "Mensual"
        )
        cerrada = EstadiaPresente(
            patente, estadia.modalidad, estadia.fecha_ingreso, salida, resultado.monto_total
        )
        self.estadias_cerradas.append(cerrada)
        if estadia.modalidad != "Mensual":
            self.pagos.append(PagoDeEjemplo(patente, salida, resultado.modalidad, resultado.monto_total))
        del self.estadias_presentes[patente]
        return cerrada, resultado

    @staticmethod
    def _coincide(
        registro, fecha: datetime, patente: str, desde: date | None,
        hasta: date | None, modalidad: str,
    ) -> bool:
        return (
            (not patente or registro.patente == normalizar_patente(patente))
            and (desde is None or fecha.date() >= desde)
            and (hasta is None or fecha.date() <= hasta)
            and (not modalidad or registro.modalidad == modalidad)
        )

    def consultar_estadias(self, patente="", desde=None, hasta=None, modalidad=""):
        registros = self.estadias_cerradas + list(self.estadias_presentes.values())
        return tuple(sorted(
            (e for e in registros if self._coincide(e, e.fecha_ingreso, patente, desde, hasta, modalidad)),
            key=lambda e: e.fecha_ingreso, reverse=True,
        ))

    def consultar_pagos(self, patente="", desde=None, hasta=None, modalidad=""):
        return tuple(sorted(
            (p for p in self.pagos if self._coincide(p, p.fecha_pago, patente, desde, hasta, modalidad)),
            key=lambda p: p.fecha_pago, reverse=True,
        ))

    def consultar_recaudacion(self, patente="", desde=None, hasta=None, modalidad=""):
        desglose = {"Por minuto": 0, "Diaria": 0, "Mensual": 0}
        for pago in self.consultar_pagos(patente, desde, hasta, modalidad):
            desglose[pago.modalidad] += pago.monto
        return {"total": sum(desglose.values()), "desglose": desglose}


