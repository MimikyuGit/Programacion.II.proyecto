
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.modelos import (
    Vehiculo,
    Estadia,
    SuscripcionMensual,
    Pago
)



# Operaciones CRUD para la entidad Vehiculo


def crear_vehiculo(
    sesion: Session,
    patente: str,
    responsable: str,
    contacto: str
):
    vehiculo = Vehiculo(
        patente=patente,
        responsable=responsable,
        contacto=contacto
    )

    sesion.add(vehiculo)
    sesion.flush()

    return vehiculo


def buscar_vehiculo(sesion: Session, patente: str):
    consulta = select(Vehiculo).where(
        Vehiculo.patente == patente
    )

    return sesion.scalars(consulta).first()


def listar_vehiculos(sesion: Session):
    consulta = select(Vehiculo).order_by(
        Vehiculo.patente
    )

    return sesion.scalars(consulta).all()


def actualizar_vehiculo(
    sesion: Session,
    patente: str,
    responsable: str,
    contacto: str
):
    vehiculo = buscar_vehiculo(sesion, patente)

    if vehiculo is None:
        return None

    vehiculo.responsable = responsable
    vehiculo.contacto = contacto

    sesion.flush()

    return vehiculo


# Operaciones CRUD para la entidad Estadia


def crear_estadia(
    sesion: Session,
    vehiculo_id: int,
    ingreso: datetime,
    modalidad: str
):
    estadia = Estadia(
        vehiculo_id=vehiculo_id,
        ingreso=ingreso,
        salida=None,
        modalidad=modalidad
    )

    sesion.add(estadia)
    sesion.flush()

    return estadia


def buscar_estadia_activa(
    sesion: Session,
    vehiculo_id: int
):
    consulta = select(Estadia).where(
        Estadia.vehiculo_id == vehiculo_id,
        Estadia.salida.is_(None)
    )

    return sesion.scalars(consulta).first()


def cerrar_estadia(
    sesion: Session,
    estadia: Estadia,
    salida: datetime
):
    estadia.salida = salida

    sesion.flush()

    return estadia


def listar_presentes(sesion: Session):
    consulta = select(Estadia).where(
        Estadia.salida.is_(None)
    ).order_by(Estadia.ingreso)

    return sesion.scalars(consulta).all()


def listar_estadias(sesion: Session):
    consulta = select(Estadia).order_by(
        Estadia.ingreso.desc()
    )

    return sesion.scalars(consulta).all()



# Operaciones CRUD para la entidad SuscripcionMensual

def crear_suscripcion(
    sesion: Session,
    vehiculo_id: int,
    inicio: datetime
):
    termino = inicio + timedelta(days=30)

    if buscar_suscripcion_superpuesta(
        sesion, vehiculo_id, inicio, termino
    ) is not None:
        raise ValueError(
            "Existe una suscripcion superpuesta"
        )

    suscripcion = SuscripcionMensual(
        vehiculo_id=vehiculo_id,
        inicio=inicio,
        termino=termino
    )

    sesion.add(suscripcion)
    sesion.flush()

    return suscripcion


def buscar_suscripcion_vigente(
    sesion: Session,
    vehiculo_id: int,
    fecha: datetime
):
    consulta = select(SuscripcionMensual).where(
        SuscripcionMensual.vehiculo_id == vehiculo_id,
        SuscripcionMensual.inicio <= fecha,
        SuscripcionMensual.termino > fecha
    )

    return sesion.scalars(consulta).first()


def buscar_suscripcion_superpuesta(
    sesion: Session,
    vehiculo_id: int,
    inicio: datetime,
    termino: datetime
):
    consulta = select(SuscripcionMensual).where(
        SuscripcionMensual.vehiculo_id == vehiculo_id,
        SuscripcionMensual.inicio < termino,
        SuscripcionMensual.termino > inicio
    )

    return sesion.scalars(consulta).first()


def listar_suscripciones(sesion: Session):
    consulta = select(SuscripcionMensual).order_by(
        SuscripcionMensual.inicio.desc()
    )

    return sesion.scalars(consulta).all()



# Operaciones CRUD para la entidad Pago


def crear_pago(
    sesion: Session,
    importe: int,
    fecha: datetime,
    modalidad: str,
    estadia_id: int | None = None,
    suscripcion_id: int | None = None
):
    pago = Pago(
        importe=importe,
        fecha=fecha,
        modalidad=modalidad,
        estadia_id=estadia_id,
        suscripcion_id=suscripcion_id
    )

    sesion.add(pago)
    sesion.flush()

    return pago


def buscar_pago_estadia(
    sesion: Session,
    estadia_id: int
):
    consulta = select(Pago).where(
        Pago.estadia_id == estadia_id
    )

    return sesion.scalars(consulta).first()


def buscar_pago_suscripcion(
    sesion: Session,
    suscripcion_id: int
):
    consulta = select(Pago).where(
        Pago.suscripcion_id == suscripcion_id
    )

    return sesion.scalars(consulta).first()


def listar_pagos(sesion: Session):
    consulta = select(Pago).order_by(
        Pago.fecha.desc()
    )

    return sesion.scalars(consulta).all()
