
from datetime import datetime, timedelta

import pytest

from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from database.conexion import Base

from database.operaciones import (
    crear_vehiculo,
    buscar_vehiculo,
    crear_estadia,
    buscar_estadia_activa,
    cerrar_estadia,
    crear_suscripcion,
    buscar_suscripcion_vigente,
    crear_pago,
    listar_pagos,
    listar_presentes
)

from reports.consultas import (
    filtrar_pagos,
    calcular_recaudacion,
    calcular_recaudacion_total
)


FECHA = datetime(2026, 11, 30, 10, 0)


@pytest.fixture
def bd(tmp_path):

    ruta = tmp_path / "prueba.db"

    engine = create_engine(f"sqlite:///{ruta}")

    @event.listens_for(engine, "connect")
    def activar_fk(conexion, registro):
        cursor = conexion.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    Sesion = sessionmaker(
        bind=engine,
        expire_on_commit=False
    )

    yield engine, Sesion

    engine.dispose()


@pytest.fixture
def vehiculo_id(bd):

    _, Sesion = bd

    with Sesion.begin() as sesion:

        vehiculo = crear_vehiculo(
            sesion,
            "ABCD11",
            "Juan Perez",
            "juan@ejemplo.cl"
        )

        return vehiculo.id


# Caso 6: impedir ingresos duplicados

def test_ingreso_duplicado(bd, vehiculo_id):

    _, Sesion = bd

    with Sesion.begin() as sesion:

        crear_estadia(
            sesion,
            vehiculo_id,
            FECHA,
            "minuto"
        )

    with pytest.raises(IntegrityError):

        with Sesion.begin() as sesion:

            crear_estadia(
                sesion,
                vehiculo_id,
                FECHA + timedelta(minutes=5),
                "diario"
            )

    with Sesion() as sesion:

        assert len(listar_presentes(sesion)) == 1


# Caso 7: persistencia de registros

def test_persistencia(bd, vehiculo_id):

    engine, Sesion = bd

    with Sesion.begin() as sesion:

        crear_estadia(
            sesion,
            vehiculo_id,
            FECHA,
            "minuto"
        )

    ruta = engine.url
    engine.dispose()

    nuevo_engine = create_engine(ruta)
    NuevaSesion = sessionmaker(bind=nuevo_engine)

    try:

        with NuevaSesion() as sesion:

            vehiculo = buscar_vehiculo(
                sesion, "ABCD11"
            )

            assert vehiculo is not None
            assert vehiculo.responsable == "Juan Perez"

            estadia = buscar_estadia_activa(
                sesion, vehiculo.id
            )

            assert estadia is not None
            assert estadia.ingreso == FECHA

    finally:

        nuevo_engine.dispose()


# Caso 8: recaudacion mensual sin duplicados

def test_recaudacion_mensual(bd, vehiculo_id):

    _, Sesion = bd

    with Sesion.begin() as sesion:

        suscripcion = crear_suscripcion(
            sesion, vehiculo_id, FECHA
        )

        crear_pago(
            sesion,
            importe=40000,
            fecha=FECHA,
            modalidad="mensual",
            suscripcion_id=suscripcion.id
        )

        for i in range(2):

            ingreso = FECHA + timedelta(days=i+1)

            estadia = crear_estadia(
                sesion,
                vehiculo_id,
                ingreso,
                "mensual"
            )

            cerrar_estadia(
                sesion,
                estadia,
                ingreso + timedelta(hours=1)
            )

        pagos = listar_pagos(sesion)

        assert len(pagos) == 1

        assert calcular_recaudacion_total(pagos) == 40000

        resultado = calcular_recaudacion(pagos)

        assert resultado["mensual"] == 40000
        assert resultado["total"] == 40000


# Rollback de una salida si el pago falla

def test_rollback_salida(bd, vehiculo_id):

    _, Sesion = bd

    with Sesion.begin() as sesion:

        crear_estadia(
            sesion,
            vehiculo_id,
            FECHA,
            "minuto"
        )

    with pytest.raises(IntegrityError):

        with Sesion.begin() as sesion:

            estadia = buscar_estadia_activa(
                sesion, vehiculo_id
            )

            cerrar_estadia(
                sesion,
                estadia,
                FECHA + timedelta(hours=1)
            )

            crear_pago(
                sesion,
                importe=-100,
                fecha=FECHA,
                modalidad="minuto",
                estadia_id=estadia.id
            )

    with Sesion() as sesion:

        estadia = buscar_estadia_activa(
            sesion, vehiculo_id
        )

        assert estadia is not None
        assert estadia.salida is None
        assert len(listar_pagos(sesion)) == 0


# Rollback de una suscripcion si el pago falla

def test_rollback_suscripcion(bd, vehiculo_id):

    _, Sesion = bd

    with pytest.raises(IntegrityError):

        with Sesion.begin() as sesion:

            suscripcion = crear_suscripcion(
                sesion, vehiculo_id, FECHA
            )

            crear_pago(
                sesion,
                importe=-100,
                fecha=FECHA,
                modalidad="mensual",
                suscripcion_id=suscripcion.id
            )

    with Sesion() as sesion:

        assert buscar_suscripcion_vigente(
            sesion, vehiculo_id, FECHA
        ) is None

        assert len(listar_pagos(sesion)) == 0


# Evitar pagos mensuales duplicados

def test_pago_mensual_duplicado(bd, vehiculo_id):

    _, Sesion = bd

    with Sesion.begin() as sesion:

        suscripcion = crear_suscripcion(
            sesion, vehiculo_id, FECHA
        )

        sid = suscripcion.id

        crear_pago(
            sesion,
            importe=40000,
            fecha=FECHA,
            modalidad="mensual",
            suscripcion_id=sid
        )

    with pytest.raises(IntegrityError):

        with Sesion.begin() as sesion:

            crear_pago(
                sesion,
                importe=40000,
                fecha=FECHA,
                modalidad="mensual",
                suscripcion_id=sid
            )

    with Sesion() as sesion:

        assert len(listar_pagos(sesion)) == 1


# Suscripciones superpuestas

def test_suscripcion_superpuesta(bd, vehiculo_id):

    _, Sesion = bd

    with Sesion.begin() as sesion:

        crear_suscripcion(
            sesion, vehiculo_id, FECHA
        )

    with pytest.raises(ValueError):

        with Sesion.begin() as sesion:

            crear_suscripcion(
                sesion,
                vehiculo_id,
                FECHA + timedelta(days=10)
            )


# Vigencia de suscripciones

def test_vigencia_suscripcion(bd, vehiculo_id):

    _, Sesion = bd

    with Sesion.begin() as sesion:

        crear_suscripcion(
            sesion, vehiculo_id, FECHA
        )

        assert buscar_suscripcion_vigente(
            sesion, vehiculo_id, FECHA
        ) is not None

        assert buscar_suscripcion_vigente(
            sesion,
            vehiculo_id,
            FECHA + timedelta(days=30)
        ) is None


# Filtros y recaudacion

def test_filtros_y_recaudacion(bd, vehiculo_id):

    _, Sesion = bd

    with Sesion.begin() as sesion:

        estadia = crear_estadia(
            sesion,
            vehiculo_id,
            FECHA,
            "minuto"
        )

        salida = FECHA + timedelta(hours=1)

        cerrar_estadia(sesion, estadia, salida)

        crear_pago(
            sesion,
            importe=3000,
            fecha=salida,
            modalidad="minuto",
            estadia_id=estadia.id
        )

        pagos = listar_pagos(sesion)

        assert len(filtrar_pagos(
            pagos, patente="ABCD11"
        )) == 1

        assert len(filtrar_pagos(
            pagos, modalidad="diario"
        )) == 0

        assert len(filtrar_pagos(
            pagos, desde=salida
        )) == 1

        assert len(filtrar_pagos(
            pagos, hasta=FECHA
        )) == 0

        resultado = calcular_recaudacion(pagos)

        assert resultado["total"] == 3000
        assert resultado["minuto"] == 3000
        assert resultado["diario"] == 0
        assert resultado["mensual"] == 0


# Recaudacion sin pagos registrados

def test_recaudacion_vacia():

    resultado = calcular_recaudacion([])

    assert resultado["total"] == 0
    assert resultado["minuto"] == 0
    assert resultado["diario"] == 0
    assert resultado["mensual"] == 0
