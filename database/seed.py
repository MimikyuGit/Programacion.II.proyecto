
from datetime import datetime, timedelta

from database.conexion import (
    SessionLocal,
    inicializar_bd
)

from database.operaciones import (
    crear_vehiculo,
    buscar_vehiculo,
    crear_estadia,
    cerrar_estadia,
    crear_suscripcion,
    crear_pago
)


def generar_datos():

    inicializar_bd()

    fecha = datetime.now().replace(microsecond=0)

    with SessionLocal.begin() as sesion:

        # Vehiculo con cobro por minuto

        if buscar_vehiculo(sesion, "ABCD11") is None:

            v1 = crear_vehiculo(
                sesion,
                "ABCD11",
                "Juan Perez",
                "juan@ejemplo.cl"
            )

            e1 = crear_estadia(
                sesion,
                v1.id,
                fecha - timedelta(hours=2),
                "minuto"
            )

            cerrar_estadia(
                sesion,
                e1,
                fecha - timedelta(hours=1)
            )

            crear_pago(
                sesion,
                importe=3000,
                fecha=e1.salida,
                modalidad="minuto",
                estadia_id=e1.id
            )

        # Vehiculo con cobro diario

        if buscar_vehiculo(sesion, "EFGH22") is None:

            v2 = crear_vehiculo(
                sesion,
                "EFGH22",
                "Maria Soto",
                "maria@ejemplo.cl"
            )

            e2 = crear_estadia(
                sesion,
                v2.id,
                fecha - timedelta(days=2),
                "diario"
            )

            cerrar_estadia(
                sesion,
                e2,
                fecha - timedelta(days=1)
            )

            crear_pago(
                sesion,
                importe=5000,
                fecha=e2.salida,
                modalidad="diario",
                estadia_id=e2.id
            )

        # Vehiculo con suscripcion mensual

        if buscar_vehiculo(sesion, "JKLM33") is None:

            v3 = crear_vehiculo(
                sesion,
                "JKLM33",
                "Pedro Silva",
                "pedro@ejemplo.cl"
            )

            suscripcion = crear_suscripcion(
                sesion,
                v3.id,
                fecha - timedelta(days=5)
            )

            crear_pago(
                sesion,
                importe=40000,
                fecha=suscripcion.inicio,
                modalidad="mensual",
                suscripcion_id=suscripcion.id
            )

            e3 = crear_estadia(
                sesion,
                v3.id,
                fecha - timedelta(hours=3),
                "mensual"
            )

            cerrar_estadia(
                sesion,
                e3,
                fecha - timedelta(hours=1)
            )

        # Vehiculo actualmente estacionado

        if buscar_vehiculo(sesion, "NPQR44") is None:

            v4 = crear_vehiculo(
                sesion,
                "NPQR44",
                "Ana Torres",
                "ana@ejemplo.cl"
            )

            crear_estadia(
                sesion,
                v4.id,
                fecha - timedelta(minutes=30),
                "minuto"
            )

    print("Datos de ejemplo generados correctamente.")


if __name__ == "__main__":
    generar_datos()
