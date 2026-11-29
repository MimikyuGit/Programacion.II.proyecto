from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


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


def normalizar_patente(patente: str) -> str:
    return patente.strip().upper().replace("-", "").replace(" ", "")


def etiqueta_modalidad(modalidad: str) -> str:
    return {"minuto": "Por minuto", "diario": "Diaria", "mensual": "Mensual"}.get(modalidad, modalidad)


