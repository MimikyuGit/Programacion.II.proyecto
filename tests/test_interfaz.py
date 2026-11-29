"""Verificaciones de Tkinter con el servicio de prueba en memoria."""
from datetime import datetime, timedelta
import tkinter as tk

import pytest

from ui.app import Aplicacion
from ui.servicio_ejemplo import ServicioVehiculosDeEjemplo
from ui.vista_operaciones import VentanaSuscripcion


@pytest.fixture(scope="module")
def raiz():
    ventana = tk.Tk()
    ventana.withdraw()
    yield ventana
    ventana.destroy()


@pytest.fixture
def aplicacion(raiz):
    servicio = ServicioVehiculosDeEjemplo()
    app = Aplicacion(raiz, servicio)
    yield app
    for widget in raiz.winfo_children():
        widget.destroy()


def filas(tabla):
    return [tabla.item(item, "values") for item in tabla.get_children()]


def test_registro_y_busqueda_fuera_del_estacionamiento(aplicacion):
    vista = aplicacion.operaciones
    vista.patente_registro.set("jk-lm-56")
    vista.nombre_responsable.set("Ana Perez")
    vista.telefono.set("912345678")
    vista.registrar()
    vista.patente.set("jk lm56")
    vista.buscar()
    assert all(dato in vista.mensaje.get() for dato in ("JKLM56", "Ana Perez", "912345678"))
    assert not aplicacion.servicio.listar_presentes()
    vista.patente.set("ZZZZ99")
    vista.buscar()
    assert "912345678" not in vista.mensaje.get()
    vista.patente.set("")
    vista.buscar()
    assert "Ingresa una patente" in vista.mensaje.get()


def test_ingreso_salida_y_actualizacion_de_consultas(aplicacion):
    servicio = aplicacion.servicio
    vista = aplicacion.operaciones
    inicio = datetime(2026, 11, 27, 12)
    vista.registrar_ingreso = lambda patente, modalidad: servicio.registrar_ingreso(patente, modalidad, inicio)
    vista.registrar_salida = lambda patente: servicio.registrar_salida(patente, inicio + timedelta(seconds=70))
    vista.patente_ingreso.set("ABCD12")
    vista.ingresar()
    assert filas(vista.tabla_presentes) == [("ABCD12", "27/11/2026 12:00:00", "Por minuto")]
    vista.patente_ingreso.set("ABCD12")
    vista.ingresar()
    assert len(filas(vista.tabla_presentes)) == 1
    assert "activa" in vista.mensaje_ingreso.get()
    vista.patente_salida.set("ABCD12")
    vista.salir()
    assert "$60" in vista.mensaje_salida.get()
    assert not filas(vista.tabla_presentes)
    aplicacion.pestanas.select(aplicacion.consultas)
    aplicacion.ventana.update()
    assert len(filas(aplicacion.consultas.pagos)) == 1
    assert "$60" in aplicacion.consultas.total.get()
    vista.patente_salida.set("ABCD12")
    vista.salir()
    assert "activa" in vista.mensaje_salida.get()
    assert len(servicio.pagos) == 1


def test_formulario_mensual_y_errores(aplicacion):
    ventana = VentanaSuscripcion(aplicacion.ventana, aplicacion.servicio.contratar_suscripcion_mensual)
    ventana.patente.set("ABCD12")
    ventana.inicio.set("invalida")
    ventana.registrar()
    assert not aplicacion.servicio.suscripciones
    ventana.inicio.set("27/11/2026 12:00:00")
    ventana.registrar()
    assert "$85.000" in ventana.mensaje.get()
    ventana.registrar()
    assert "superpone" in ventana.mensaje.get()
    assert len(aplicacion.servicio.pagos) == 1
    ventana.patente.set("ZZZZ99")
    ventana.registrar()
    assert "No existe" in ventana.mensaje.get()
    ventana.destroy()


def test_mensual_cubre_hasta_salida_y_recauda_una_vez(aplicacion):
    servicio = aplicacion.servicio
    inicio = datetime(2026, 11, 27, 12)
    sub = servicio.contratar_suscripcion_mensual("ABCD12", inicio, fecha_pago=inicio)
    assert sub.fecha_termino == inicio + timedelta(days=30)
    assert servicio.registrar_ingreso("ABCD12", "diaria", inicio).modalidad == "Mensual"
    vista = aplicacion.operaciones
    vista.registrar_salida = lambda patente: servicio.registrar_salida(patente, sub.fecha_termino + timedelta(days=1))
    vista.patente_salida.set("ABCD12")
    vista.salir()
    assert "$0" in vista.mensaje_salida.get()
    aplicacion.consultas.actualizar()
    assert len(filas(aplicacion.consultas.pagos)) == 1
    assert "$85.000" in aplicacion.consultas.total.get()
    assert servicio.registrar_ingreso("ABCD12", "minuto", sub.fecha_termino).modalidad == "Por minuto"


def test_filtros_por_patente_fechas_y_modalidad(aplicacion):
    servicio = aplicacion.servicio
    inicio = datetime(2026, 11, 27, 23, 59)
    servicio.registrar_ingreso("ABCD12", "minuto", inicio)
    servicio.registrar_salida("ABCD12", inicio + timedelta(minutes=2))
    servicio.registrar_ingreso("EFGH34", "diaria", inicio)
    servicio.registrar_salida("EFGH34", inicio + timedelta(minutes=3))
    consulta = aplicacion.consultas
    consulta.patente.set("ab-cd 12")
    consulta.modalidad.set("Por minuto")
    consulta.desde.set("27/11/2026")
    consulta.hasta.set("27/11/2026")
    consulta.actualizar()
    assert len(filas(consulta.estadias)) == 1
    assert not filas(consulta.pagos)
    assert consulta.total.get().endswith("$0")
    consulta.desde.set("28/11/2026")
    consulta.hasta.set("28/11/2026")
    consulta.actualizar()
    assert not filas(consulta.estadias)
    assert len(filas(consulta.pagos)) == 1
    assert consulta.total.get().endswith("$60")
    consulta.limpiar()
    assert len(filas(consulta.pagos)) == 2
    assert consulta.total.get().endswith("$12.060")


def test_fecha_pago_mensual_independiente_de_vigencia(aplicacion):
    servicio = aplicacion.servicio
    registro = datetime(2026, 11, 27, 12)
    servicio.contratar_suscripcion_mensual("ABCD12", registro + timedelta(days=10), fecha_pago=registro)
    consulta = aplicacion.consultas
    consulta.desde.set("27/11/2026")
    consulta.hasta.set("27/11/2026")
    consulta.actualizar()
    assert len(filas(consulta.pagos)) == 1
    assert consulta.total.get().endswith("$85.000")


def test_filtros_invalidos_y_sin_resultados(aplicacion):
    consulta = aplicacion.consultas
    consulta.desde.set("31/02/2026")
    consulta.actualizar()
    assert "Revisa las fechas" in consulta.mensaje.get()
    consulta.desde.set("28/11/2026")
    consulta.hasta.set("27/11/2026")
    consulta.actualizar()
    assert "anterior o igual" in consulta.mensaje.get()
    consulta.limpiar()
    consulta.patente.set("ZZZZ99")
    consulta.actualizar()
    assert not filas(consulta.estadias) and not filas(consulta.pagos)
    assert consulta.total.get().endswith("$0")


@pytest.mark.parametrize("patente", ["", "%%%%", "ZZZZ99"])
def test_entrada_incorrecta_conserva_estadia(aplicacion, patente):
    servicio = aplicacion.servicio
    servicio.registrar_ingreso("ABCD12")
    vista = aplicacion.operaciones
    vista.actualizar_presentes()
    vista.patente_ingreso.set(patente)
    vista.ingresar()
    vista.patente_salida.set(patente)
    vista.salir()
    assert len(filas(vista.tabla_presentes)) == 1
    assert vista.mensaje_ingreso.get() and vista.mensaje_salida.get()
