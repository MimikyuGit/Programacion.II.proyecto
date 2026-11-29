from datetime import datetime, timedelta
import tkinter as tk

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from database.conexion import Base
from database.modelos import Pago
from domain.servicio_cobro import ServicioEstacionamiento
from ui.app import Aplicacion
from ui.servicio_sqlite import ServicioInterfazSQLite
from ui.vista_operaciones import VentanaSuscripcion


@pytest.fixture(scope="module")
def raiz_sqlite():
    raiz = tk.Tk()
    raiz.withdraw()
    yield raiz
    raiz.destroy()


@pytest.fixture
def conexion(tmp_path):
    url = f"sqlite:///{(tmp_path / 'prueba.db').as_posix()}"
    engine = create_engine(url)

    @event.listens_for(engine, "connect")
    def claves_foraneas(dbapi, registro):
        dbapi.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    interfaz = ServicioInterfazSQLite(ServicioEstacionamiento(factory), factory)
    yield interfaz, url
    engine.dispose()


@pytest.fixture
def app_sqlite(raiz_sqlite, conexion):
    app = Aplicacion(raiz_sqlite, conexion[0])
    yield app
    for widget in raiz_sqlite.winfo_children():
        widget.destroy()


def test_flujo_tkinter_guarda_y_recupera_despues_de_reabrir(app_sqlite, conexion):
    vista = app_sqlite.operaciones
    vista.patente_registro.set("ab-cd 12")
    vista.nombre_responsable.set("Ana Perez")
    vista.telefono.set("912345678")
    vista.registrar()
    vista.patente.set("ABCD12")
    vista.buscar()
    assert "Ana Perez" in vista.mensaje.get() and "912345678" in vista.mensaje.get()
    t = datetime(2026, 11, 29, 12)
    vista.registrar_ingreso = lambda p, m: app_sqlite.servicio.registrar_ingreso(p, m, t)
    vista.registrar_salida = lambda p: app_sqlite.servicio.registrar_salida(p, t + timedelta(seconds=70))
    vista.patente_ingreso.set("ABCD12")
    vista.ingresar()
    assert len(vista.tabla_presentes.get_children()) == 1
    vista.patente_salida.set("ABCD12")
    vista.salir()
    assert "$60" in vista.mensaje_salida.get()
    app_sqlite.consultas.actualizar()
    assert app_sqlite.consultas.total.get().endswith("$60")
    engine = create_engine(conexion[1])
    try:
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        reabierto = ServicioInterfazSQLite(ServicioEstacionamiento(factory), factory)
        assert reabierto.buscar_vehiculo("ABCD12").telefono == "912345678"
        assert not reabierto.listar_presentes()
        assert reabierto.consultar_estadias()[0].monto_cobrado == 60
        assert len(reabierto.consultar_pagos()) == 1
        assert reabierto.consultar_recaudacion()["total"] == 60
    finally:
        engine.dispose()


def test_mensual_desde_formulario_cubre_y_guarda_un_pago(app_sqlite):
    servicio = app_sqlite.servicio
    servicio.registrar_vehiculo("ABCD12", "Ana", "912345678")
    t = datetime(2026, 11, 29, 12)
    formulario = VentanaSuscripcion(app_sqlite.ventana, servicio.contratar_suscripcion_mensual)
    formulario.patente.set("ABCD12")
    formulario.inicio.set("29/11/2026 12:00:00")
    formulario.registrar()
    assert "$85.000" in formulario.mensaje.get()
    formulario.registrar()
    assert "superpone" in formulario.mensaje.get()
    assert servicio.registrar_ingreso("ABCD12", "diaria", t).modalidad == "Mensual"
    cerrada, resultado = servicio.registrar_salida("ABCD12", t + timedelta(days=31))
    assert resultado.monto_total == 0 and cerrada.monto_cobrado == 0
    assert len(servicio.consultar_pagos()) == 1
    assert servicio.consultar_recaudacion()["desglose"]["Mensual"] == 85000
    assert servicio.registrar_ingreso("ABCD12", "diaria", t + timedelta(days=32)).modalidad == "Diaria"
    formulario.destroy()


def test_filtros_sqlite_y_pago_mensual_por_fecha_de_registro(app_sqlite):
    servicio = app_sqlite.servicio
    servicio.registrar_vehiculo("ABCD12", "Ana", "912345678")
    registro = datetime(2026, 11, 29, 23, 59)
    servicio.registrar_ingreso("ABCD12", "minuto", registro)
    servicio.registrar_salida("ABCD12", registro + timedelta(minutes=2))
    servicio.servicio.contratar_suscripcion_mensual(
        "ABCD12", registro + timedelta(days=10), fecha_pago=registro,
    )
    consulta = app_sqlite.consultas
    consulta.patente.set("ab-cd 12")
    consulta.desde.set("29/11/2026")
    consulta.hasta.set("29/11/2026")
    consulta.modalidad.set("Mensual")
    consulta.actualizar()
    assert len(consulta.pagos.get_children()) == 1
    assert not consulta.estadias.get_children()
    assert consulta.total.get().endswith("$85.000")
    consulta.modalidad.set("Todas")
    consulta.desde.set("30/11/2026")
    consulta.hasta.set("30/11/2026")
    consulta.actualizar()
    assert consulta.total.get().endswith("$60")
    consulta.limpiar()
    assert consulta.total.get().endswith("$85.060")


def test_fallo_de_pago_revierte_salida(conexion):
    servicio = conexion[0]
    t = datetime(2026, 11, 29, 12)
    servicio.registrar_vehiculo("ABCD12", "Ana", "912345678")
    servicio.registrar_ingreso("ABCD12", "minuto", t)

    def fallar(mapper, connection, target):
        raise RuntimeError("Fallo de pago de prueba")

    event.listen(Pago, "before_insert", fallar)
    try:
        with pytest.raises(RuntimeError):
            servicio.registrar_salida("ABCD12", t + timedelta(minutes=1))
    finally:
        event.remove(Pago, "before_insert", fallar)
    assert len(servicio.listar_presentes()) == 1
    assert not servicio.consultar_pagos()
    assert servicio.consultar_estadias()[0].fecha_salida is None
