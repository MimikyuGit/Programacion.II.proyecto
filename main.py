"""Punto de entrada del sistema de gestión y cobro de estacionamiento."""
from __future__ import annotations

from database.conexion import SessionLocal, inicializar_bd
from domain import ServicioEstacionamiento
from ui.app import iniciar_app


def crear_servicio() -> ServicioEstacionamiento:
    """Crea las tablas si no existen y devuelve el servicio conectado a SQLite."""
    inicializar_bd()
    return ServicioEstacionamiento(SessionLocal)


def main() -> None:
    servicio = crear_servicio()

    iniciar_app(servicio)


if __name__ == "__main__":
    main()
