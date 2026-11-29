"""Pruebas de cobros, suscripciones y consultas.

Ejecutar desde la raíz del proyecto:  pytest tests/casos_verificacion.py
Usan una BD SQLite en memoria, no tocan estacionamiento.db.
"""
from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine, event, func
from sqlalchemy.orm import sessionmaker

from database import modelos
from database.conexion import Base
from domain import (
    CobroDiario,
    CobroMensual,
    CobroPorMinuto,
    ReglaNegocioError,
    ServicioEstacionamiento,
)

T0 = datetime(2026, 11, 1, 10, 0)
PATENTE = "AB1234"


@pytest.fixture()
def session_factory():
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def _fk(dbapi_connection, _):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture()
def svc(session_factory):
    servicio = ServicioEstacionamiento(session_factory)
    servicio.registrar_vehiculo(PATENTE, "Ana Pérez", "912345678")
    return servicio


def _pagos(session_factory):
    with session_factory() as s:
        return s.query(modelos.Pago).all()


# ---------------- Modalidades (funciones puras de cobro) ----------------
def test_minuto_redondea_hacia_arriba():
    m = CobroPorMinuto(30)
    assert m.calcular_cobro(T0, T0 + timedelta(minutes=45)).monto_total == 1350
    assert m.calcular_cobro(T0, T0 + timedelta(seconds=61)).monto_total == 60


def test_minuto_cobra_minimo_un_minuto():
    assert CobroPorMinuto(30).calcular_cobro(T0, T0).monto_total == 30


def test_diario_redondea_por_dia_iniciado():
    d = CobroDiario(12000)
    assert d.calcular_cobro(T0, T0 + timedelta(hours=5)).monto_total == 12000
    assert d.calcular_cobro(T0, T0 + timedelta(days=1)).monto_total == 12000
    assert d.calcular_cobro(T0, T0 + timedelta(days=1, seconds=1)).monto_total == 24000


def test_salida_anterior_al_ingreso_falla():
    with pytest.raises(ValueError):
        CobroPorMinuto().calcular_cobro(T0, T0 - timedelta(minutes=1))


def test_tarifa_invalida_falla():
    with pytest.raises(ValueError):
        CobroPorMinuto(0)


def test_cubierto_por_mensual_cobra_cero():
    r = CobroPorMinuto().calcular_cobro(T0, T0 + timedelta(hours=3), cubierto_por_mensual=True)
    assert r.monto_total == 0


def test_vigencia_mensual_incluye_inicio_y_excluye_termino():
    termino = CobroMensual.calcular_fecha_termino(T0)
    assert termino == T0 + timedelta(days=30)
    assert CobroMensual.esta_vigente(T0, termino, T0)
    assert CobroMensual.esta_vigente(T0, termino, termino - timedelta(seconds=1))
    assert not CobroMensual.esta_vigente(T0, termino, termino)
    assert not CobroMensual.esta_vigente(T0, termino, T0 - timedelta(seconds=1))


# ---------------- Vehículos ----------------
def test_patente_se_normaliza_y_rechaza_duplicados(svc):
    with pytest.raises(ReglaNegocioError):
        svc.registrar_vehiculo("ab-12 34", "Otra", "987654321")


def test_registrar_con_datos_invalidos_falla(svc):
    with pytest.raises(ValueError):
        svc.registrar_vehiculo("", "Ana", "912345678")
    with pytest.raises(ValueError):
        svc.registrar_vehiculo("ZZ9999", "", "912345678")
    with pytest.raises(ValueError):
        svc.registrar_vehiculo("ZZ9999", "Ana", "123")


# ---------------- Ingreso y salida ----------------
def test_ingreso_y_salida_por_minuto_genera_pago(svc, session_factory):
    svc.registrar_ingreso(PATENTE, "minuto", T0)
    estadia, r = svc.registrar_salida(PATENTE, T0 + timedelta(minutes=45))
    assert r.monto_total == 1350
    assert estadia.monto_cobrado == 1350
    pagos = _pagos(session_factory)
    assert [(p.modalidad, p.importe) for p in pagos] == [("minuto", 1350)]


def test_ingreso_duplicado_falla(svc):
    svc.registrar_ingreso(PATENTE, "minuto", T0)
    with pytest.raises(ReglaNegocioError):
        svc.registrar_ingreso(PATENTE, "minuto", T0 + timedelta(minutes=5))


def test_ingreso_de_vehiculo_no_registrado_falla(svc):
    with pytest.raises(ReglaNegocioError):
        svc.registrar_ingreso("NOEXISTE1", "minuto", T0)


def test_salida_sin_estadia_activa_falla(svc):
    with pytest.raises(ReglaNegocioError):
        svc.registrar_salida(PATENTE, T0)


def test_salida_anterior_al_ingreso_no_cierra_la_estadia(svc):
    svc.registrar_ingreso(PATENTE, "minuto", T0)
    with pytest.raises(ValueError):
        svc.registrar_salida(PATENTE, T0 - timedelta(minutes=1))
    assert len(svc.listar_presentes()) == 1


def test_modalidad_mensual_sin_suscripcion_falla(svc):
    with pytest.raises(ReglaNegocioError):
        svc.registrar_ingreso(PATENTE, "mensual", T0)


def test_modalidad_desconocida_falla(svc):
    with pytest.raises(ValueError):
        svc.registrar_ingreso(PATENTE, "semanal", T0)


# ---------------- Suscripciones ----------------
def test_suscripcion_genera_un_pago_mensual(svc, session_factory):
    sub = svc.contratar_suscripcion_mensual(PATENTE, T0)
    assert sub.monto_pagado == 85000
    assert sub.termino == T0 + timedelta(days=30)
    assert [(p.modalidad, p.importe) for p in _pagos(session_factory)] == [("mensual", 85000)]


def test_suscripcion_solapada_falla_y_no_deja_pagos_extra(svc, session_factory):
    svc.contratar_suscripcion_mensual(PATENTE, T0)
    with pytest.raises(ReglaNegocioError):
        svc.contratar_suscripcion_mensual(PATENTE, T0 + timedelta(days=10))
    assert len(_pagos(session_factory)) == 1


def test_suscripcion_consecutiva_es_valida(svc):
    primera = svc.contratar_suscripcion_mensual(PATENTE, T0)
    segunda = svc.contratar_suscripcion_mensual(PATENTE, primera.termino)
    assert segunda.inicio == primera.termino


def test_salida_cubierta_por_mensual_cierra_en_cero_sin_nuevo_pago(svc, session_factory):
    svc.contratar_suscripcion_mensual(PATENTE, T0)
    ingreso = T0 + timedelta(days=2)
    estadia = svc.registrar_ingreso(PATENTE, "minuto", ingreso)
    assert estadia.modalidad == "mensual" and estadia.cubierto_por_mensual

    salida = ingreso + timedelta(hours=3)
    cerrada, r = svc.registrar_salida(PATENTE, salida)
    assert r.monto_total == 0
    assert cerrada.salida == salida
    assert cerrada.monto_cobrado == 0
    assert svc.listar_presentes() == []
    # Solo el pago de la suscripción; la salida a $0 no crea otro.
    assert [(p.modalidad, p.importe) for p in _pagos(session_factory)] == [("mensual", 85000)]


def test_suscripcion_vencida_no_cubre_el_ingreso(svc):
    sub = svc.contratar_suscripcion_mensual(PATENTE, T0)
    estadia = svc.registrar_ingreso(PATENTE, "diario", sub.termino)
    assert estadia.modalidad == "diario" and not estadia.cubierto_por_mensual


def test_recaudacion_no_duplica_pagos(svc, session_factory):
    svc.contratar_suscripcion_mensual(PATENTE, T0)
    svc.registrar_ingreso(PATENTE, "minuto", T0 + timedelta(days=1))
    svc.registrar_salida(PATENTE, T0 + timedelta(days=1, hours=1))
    svc.registrar_ingreso(PATENTE, "diario", T0 + timedelta(days=40))
    svc.registrar_salida(PATENTE, T0 + timedelta(days=40, hours=2))
    with session_factory() as s:
        total = s.query(func.sum(modelos.Pago.importe)).scalar()
        cantidad = s.query(func.count(modelos.Pago.id)).scalar()
    assert total == 85000 + 12000
    assert cantidad == 2


# ---------------- Consultas para la UI ----------------
def test_buscar_vehiculo(svc):
    v = svc.buscar_vehiculo("ab-1234")
    assert v is not None and v.patente == PATENTE and v.responsable == "Ana Pérez"
    assert svc.buscar_vehiculo("NOEXISTE1") is None


def test_listar_presentes_incluye_vehiculo_y_excluye_salidas(svc):
    svc.registrar_vehiculo("CD5678", "Luis Soto", "922222222")
    svc.registrar_ingreso(PATENTE, "minuto", T0)
    svc.registrar_ingreso("CD5678", "diario", T0 + timedelta(minutes=5))
    presentes = svc.listar_presentes()
    assert [e.vehiculo.patente for e in presentes] == [PATENTE, "CD5678"]

    svc.registrar_salida(PATENTE, T0 + timedelta(minutes=30))
    assert [e.vehiculo.patente for e in svc.listar_presentes()] == ["CD5678"]


def test_obtener_suscripcion_vigente(svc):
    assert svc.obtener_suscripcion_vigente(PATENTE, T0) is None
    sub = svc.contratar_suscripcion_mensual(PATENTE, T0)
    assert svc.obtener_suscripcion_vigente(PATENTE, T0 + timedelta(days=5)).id == sub.id
    assert svc.obtener_suscripcion_vigente(PATENTE, sub.termino) is None
