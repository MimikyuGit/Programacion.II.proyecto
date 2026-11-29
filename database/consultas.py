from sqlalchemy.orm import joinedload

from database.modelos import Estadia, Pago, SuscripcionMensual


def listar_estadias(session_factory):
    with session_factory() as session:
        return session.query(Estadia).options(joinedload(Estadia.vehiculo)).order_by(Estadia.ingreso.desc()).all()


def listar_pagos(session_factory):
    with session_factory() as session:
        return session.query(Pago).options(
            joinedload(Pago.estadia).joinedload(Estadia.vehiculo),
            joinedload(Pago.suscripcion).joinedload(SuscripcionMensual.vehiculo),
        ).order_by(Pago.fecha.desc()).all()
