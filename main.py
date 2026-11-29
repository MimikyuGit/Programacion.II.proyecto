"""Punto de entrada del sistema de gestión y cobro de estacionamiento."""
from __future__ import annotations

from database.conexion import SessionLocal, inicializar_bd
from domain import ServicioEstacionamiento


def crear_servicio() -> ServicioEstacionamiento:
    """Crea las tablas si no existen y devuelve el servicio conectado a SQLite."""
    inicializar_bd()
    return ServicioEstacionamiento(SessionLocal)


def main() -> None:
    servicio = crear_servicio()

    try:
        from ui.app import iniciar_app
    except ImportError:
        print(
            "La interfaz aún no está disponible (ui/app.py no define 'iniciar_app'). "
            "La base de datos quedó inicializada."
        )
        return

    iniciar_app(servicio)


if __name__ == "__main__":
    main()
