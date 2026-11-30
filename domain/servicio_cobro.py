from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
from typing import Iterator

from sqlalchemy.orm import Session, joinedload

from domain.modalidades import (
    CobroDiario,
    CobroMensual,
    CobroPorMinuto,
    ModalidadCobro,
    ResultadoCobro,
)
from domain.vehiculo import Vehiculo

from reports.consultas import (
    filtrar_estadias,
    filtrar_pagos,
    calcular_recaudacion,
    transformar_estadias,
    transformar_pagos,
)


class ReglaNegocioError(Exception):
    pass


class ServicioEstacionamiento:
    def __init__(
        self,
        session_factory,
        *,
        tarifa_minuto: int = 30,
        tarifa_diaria: int = 12000,
        tarifa_mensual: int = 85000,
    ) -> None:
        self._session_factory = session_factory
        self._modalidades: dict[str, ModalidadCobro] = {
            "minuto": CobroPorMinuto(tarifa_minuto),
            "diario": CobroDiario(tarifa_diaria),
            "mensual": CobroMensual(tarifa_mensual),
        }

    @property
    def modalidad_mensual(self) -> CobroMensual:
        return self._modalidades["mensual"]

    def obtener_modalidad(self, clave: str) -> ModalidadCobro:
        if not isinstance(clave, str):
            raise ValueError("La modalidad debe indicarse como texto.")
        normalizada = clave.strip().lower()
        alias = {
            "minuto":     "minuto",
            "por minuto": "minuto",
            "diaria":     "diario",
            "diario":     "diario",
            "mensual":    "mensual",
        }
        clave_final = alias.get(normalizada)
        if clave_final is None:
            raise ValueError(f"Modalidad de cobro no reconocida: {clave!r}")
        return self._modalidades[clave_final]

    @contextmanager
    def _transaccion(self) -> Iterator[Session]:
        session: Session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    # ------------------------------------------------------------------
    # Registrar vehículo
    # ------------------------------------------------------------------
    def registrar_vehiculo(
        self,
        patente: str,
        nombre_responsable: str,
        telefono: str,
        *,
        modelo_vehiculo_cls=None,
    ):
        vehiculo_dominio = Vehiculo(patente, nombre_responsable, telefono)
        if modelo_vehiculo_cls is None:
            from database.modelos import Vehiculo as ModeloVehiculo
            modelo_vehiculo_cls = ModeloVehiculo

        with self._transaccion() as session:
            existente = (
                session.query(modelo_vehiculo_cls)
                .filter(modelo_vehiculo_cls.patente == vehiculo_dominio.patente)
                .first()
            )
            if existente is not None:
                raise ReglaNegocioError(
                    f"Ya existe un vehículo registrado con la patente {vehiculo_dominio.patente}."
                )

            # Campos del modelo de BD: responsable / contacto
            nuevo = modelo_vehiculo_cls(
                patente=vehiculo_dominio.patente,
                responsable=vehiculo_dominio.nombre_responsable,
                contacto=vehiculo_dominio.telefono,
            )
            session.add(nuevo)
            session.flush()
            session.refresh(nuevo)
            return nuevo

    # ------------------------------------------------------------------
    # Contratar suscripción mensual
    # ------------------------------------------------------------------
    def contratar_suscripcion_mensual(
        self,
        patente: str,
        fecha_inicio: datetime | None = None,
        *,
        fecha_pago: datetime | None = None,
        modelo_vehiculo_cls=None,
        modelo_suscripcion_cls=None,
        modelo_pago_cls=None,
    ):
        vehiculo_tmp = Vehiculo(patente, "Temporal", "000000")
        patente_limpia = vehiculo_tmp.patente
        inicio = fecha_inicio or datetime.now()
        termino = self.modalidad_mensual.calcular_fecha_termino(inicio)

        if modelo_vehiculo_cls is None or modelo_suscripcion_cls is None or modelo_pago_cls is None:
            from database.modelos import Pago, SuscripcionMensual, Vehiculo as ModeloVehiculo
            modelo_vehiculo_cls = modelo_vehiculo_cls or ModeloVehiculo
            modelo_suscripcion_cls = modelo_suscripcion_cls or SuscripcionMensual
            modelo_pago_cls = modelo_pago_cls or Pago

        with self._transaccion() as session:
            vehiculo = (
                session.query(modelo_vehiculo_cls)
                .filter(modelo_vehiculo_cls.patente == patente_limpia)
                .first()
            )
            if vehiculo is None:
                raise ReglaNegocioError(f"No existe vehículo con patente {patente_limpia}.")

            suscripciones = (
                session.query(modelo_suscripcion_cls)
                .filter(modelo_suscripcion_cls.vehiculo_id == vehiculo.id)
                .all()
            )
            for sub in suscripciones:
                # Campos del modelo de BD: inicio / termino
                se_solapa = inicio < sub.termino and termino > sub.inicio
                if se_solapa:
                    raise ReglaNegocioError(
                        f"El vehículo {patente_limpia} ya tiene una suscripción mensual "
                        f"que se superpone con el período solicitado."
                    )

            resultado = self.modalidad_mensual.calcular_cobro(inicio, termino)

            # Campos del modelo de BD: inicio / termino / monto_pagado
            suscripcion = modelo_suscripcion_cls(
                vehiculo_id=vehiculo.id,
                inicio=inicio,
                termino=termino,
                monto_pagado=resultado.monto_total,
            )
            session.add(suscripcion)
            session.flush()

            # Campos del modelo de BD: importe / fecha (sin vehiculo_id)
            pago = modelo_pago_cls(
                estadia_id=None,
                suscripcion_id=suscripcion.id,
                modalidad="mensual",
                importe=resultado.monto_total,
                fecha=fecha_pago or datetime.now(),
            )
            session.add(pago)
            session.flush()
            session.refresh(suscripcion)
            return suscripcion

    # ------------------------------------------------------------------
    # Registrar ingreso
    # ------------------------------------------------------------------
    def registrar_ingreso(
        self,
        patente: str,
        modalidad_solicitada: str = "minuto",
        fecha_ingreso: datetime | None = None,
        *,
        modelo_vehiculo_cls=None,
        modelo_estadia_cls=None,
        modelo_suscripcion_cls=None,
    ):
        vehiculo_tmp = Vehiculo(patente, "Temporal", "000000")
        patente_limpia = vehiculo_tmp.patente
        ingreso = fecha_ingreso or datetime.now()

        if modelo_vehiculo_cls is None or modelo_estadia_cls is None or modelo_suscripcion_cls is None:
            from database.modelos import Estadia, SuscripcionMensual, Vehiculo as ModeloVehiculo
            modelo_vehiculo_cls = modelo_vehiculo_cls or ModeloVehiculo
            modelo_estadia_cls = modelo_estadia_cls or Estadia
            modelo_suscripcion_cls = modelo_suscripcion_cls or SuscripcionMensual

        with self._transaccion() as session:
            vehiculo = (
                session.query(modelo_vehiculo_cls)
                .filter(modelo_vehiculo_cls.patente == patente_limpia)
                .first()
            )
            if vehiculo is None:
                raise ReglaNegocioError(f"No existe vehículo registrado con patente {patente_limpia}.")

            # Campo del modelo de BD: salida (antes fecha_salida)
            estadia_activa = (
                session.query(modelo_estadia_cls)
                .filter(
                    modelo_estadia_cls.vehiculo_id == vehiculo.id,
                    modelo_estadia_cls.salida.is_(None),
                )
                .first()
            )
            if estadia_activa is not None:
                raise ReglaNegocioError(
                    f"El vehículo {patente_limpia} ya tiene una estadía activa en el estacionamiento."
                )

            suscripciones = (
                session.query(modelo_suscripcion_cls)
                .filter(modelo_suscripcion_cls.vehiculo_id == vehiculo.id)
                .all()
            )
            # Campos del modelo de BD: inicio / termino
            tiene_mensual_vigente = any(
                CobroMensual.esta_vigente(sub.inicio, sub.termino, ingreso)
                for sub in suscripciones
            )

            if tiene_mensual_vigente:
                modalidad_aplicada = "mensual"
                cubierto_por_mensual = True
            else:
                modalidad_obj = self.obtener_modalidad(modalidad_solicitada)
                if isinstance(modalidad_obj, CobroMensual):
                    raise ReglaNegocioError(
                        "El vehículo no posee una suscripción mensual vigente al momento del ingreso."
                    )
                modalidad_aplicada = modalidad_obj.nombre
                cubierto_por_mensual = False

            # Campos del modelo de BD: ingreso / salida / cubierto_por_mensual / monto_cobrado
            estadia = modelo_estadia_cls(
                vehiculo_id=vehiculo.id,
                ingreso=ingreso,
                salida=None,
                modalidad=modalidad_aplicada,
                cubierto_por_mensual=cubierto_por_mensual,
                monto_cobrado=None,
            )
            session.add(estadia)
            session.flush()
            session.refresh(estadia)
            return estadia

    # ------------------------------------------------------------------
    # Registrar salida
    # ------------------------------------------------------------------
    def registrar_salida(
        self,
        patente: str,
        fecha_salida: datetime | None = None,
        *,
        modelo_vehiculo_cls=None,
        modelo_estadia_cls=None,
        modelo_pago_cls=None,
    ) -> tuple[object, ResultadoCobro]:
        vehiculo_tmp = Vehiculo(patente, "Temporal", "000000")
        patente_limpia = vehiculo_tmp.patente
        salida = fecha_salida or datetime.now()

        if modelo_vehiculo_cls is None or modelo_estadia_cls is None or modelo_pago_cls is None:
            from database.modelos import Estadia, Pago, Vehiculo as ModeloVehiculo
            modelo_vehiculo_cls = modelo_vehiculo_cls or ModeloVehiculo
            modelo_estadia_cls = modelo_estadia_cls or Estadia
            modelo_pago_cls = modelo_pago_cls or Pago

        with self._transaccion() as session:
            vehiculo = (
                session.query(modelo_vehiculo_cls)
                .filter(modelo_vehiculo_cls.patente == patente_limpia)
                .first()
            )
            if vehiculo is None:
                raise ReglaNegocioError(f"No existe vehículo registrado con patente {patente_limpia}.")

            # Campo del modelo de BD: salida (antes fecha_salida)
            estadia = (
                session.query(modelo_estadia_cls)
                .filter(
                    modelo_estadia_cls.vehiculo_id == vehiculo.id,
                    modelo_estadia_cls.salida.is_(None),
                )
                .first()
            )
            if estadia is None:
                raise ReglaNegocioError(
                    f"El vehículo {patente_limpia} no tiene una estadía activa para registrar salida."
                )

            # Campo del modelo de BD: ingreso (antes fecha_ingreso)
            if salida < estadia.ingreso:
                raise ValueError("La fecha de salida no puede ser anterior a la fecha de ingreso.")

            modalidad_obj = self.obtener_modalidad(estadia.modalidad)
            resultado = modalidad_obj.calcular_cobro(
                estadia.ingreso,
                salida,
                cubierto_por_mensual=bool(estadia.cubierto_por_mensual),
            )

            # Campos del modelo de BD: salida / monto_cobrado
            estadia.salida = salida
            estadia.monto_cobrado = resultado.monto_total

            # Si la estadía es mensual cubierta, el cobro es $0:
            # NO se crea un Pago porque el CHECK (importe > 0) lo rechazaría.
            # El pago ya fue registrado al contratar la suscripción.
            if resultado.monto_total > 0:
                # Campos del modelo de BD: importe / fecha (sin vehiculo_id)
                pago = modelo_pago_cls(
                    estadia_id=estadia.id,
                    suscripcion_id=None,
                    modalidad=resultado.modalidad,
                    importe=resultado.monto_total,
                    fecha=salida,
                )
                session.add(pago)
                session.flush()

            # Sin este flush, la salida a $0 (mensual cubierta) se pierde en el refresh.
            session.flush()
            session.refresh(estadia)
            return estadia, resultado

    # ------------------------------------------------------------------
    # Consultas para la interfaz
    # ------------------------------------------------------------------
    def buscar_vehiculo(self, patente: str, *, modelo_vehiculo_cls=None):
        """Devuelve el vehículo registrado con esa patente, o None si no existe."""
        patente_limpia = Vehiculo(patente, "Temporal", "000000").patente
        if modelo_vehiculo_cls is None:
            from database.modelos import Vehiculo as ModeloVehiculo
            modelo_vehiculo_cls = ModeloVehiculo

        with self._transaccion() as session:
            return (
                session.query(modelo_vehiculo_cls)
                .filter(modelo_vehiculo_cls.patente == patente_limpia)
                .first()
            )

    def listar_presentes(self, *, modelo_estadia_cls=None) -> list:
        """Estadías sin salida (vehículos presentes), con el vehículo ya cargado.

        Ordenadas por ingreso, de la más antigua a la más reciente.
        """
        if modelo_estadia_cls is None:
            from database.modelos import Estadia
            modelo_estadia_cls = Estadia

        with self._transaccion() as session:
            return (
                session.query(modelo_estadia_cls)
                .options(joinedload(modelo_estadia_cls.vehiculo))
                .filter(modelo_estadia_cls.salida.is_(None))
                .order_by(modelo_estadia_cls.ingreso)
                .all()
            )

    def obtener_suscripcion_vigente(
        self,
        patente: str,
        fecha: datetime | None = None,
        *,
        modelo_vehiculo_cls=None,
        modelo_suscripcion_cls=None,
    ):
        """Suscripción mensual vigente de la patente en `fecha` (por defecto ahora), o None."""
        patente_limpia = Vehiculo(patente, "Temporal", "000000").patente
        referencia = fecha or datetime.now()
        if modelo_vehiculo_cls is None or modelo_suscripcion_cls is None:
            from database.modelos import SuscripcionMensual, Vehiculo as ModeloVehiculo
            modelo_vehiculo_cls = modelo_vehiculo_cls or ModeloVehiculo
            modelo_suscripcion_cls = modelo_suscripcion_cls or SuscripcionMensual

        with self._transaccion() as session:
            return (
                session.query(modelo_suscripcion_cls)
                .join(
                    modelo_vehiculo_cls,
                    modelo_suscripcion_cls.vehiculo_id == modelo_vehiculo_cls.id,
                )
                .filter(
                    modelo_vehiculo_cls.patente == patente_limpia,
                    modelo_suscripcion_cls.inicio <= referencia,
                    modelo_suscripcion_cls.termino > referencia,
                )
                .first()
            )
    
    # ------------------------------------------------------------------
    # Reportes y programacion funcional
    # ------------------------------------------------------------------

    def consultar_estadias(
        self,
        patente=None,
        desde=None,
        hasta=None,
        modalidad=None
    ):
        from database.modelos import Estadia

        with self._transaccion() as session:

            estadias = (
                session.query(Estadia)
                .options(joinedload(Estadia.vehiculo))
                .order_by(Estadia.ingreso.desc())
                .all()
            )

            filtradas = filtrar_estadias(
                estadias,
                patente=patente,
                desde=desde,
                hasta=hasta,
                modalidad=modalidad
            )

            return transformar_estadias(filtradas)


    def consultar_pagos(
        self,
        patente=None,
        desde=None,
        hasta=None,
        modalidad=None
    ):
        from database.modelos import Pago

        with self._transaccion() as session:

            pagos = (
                session.query(Pago)
                .order_by(Pago.fecha.desc())
                .all()
            )

            filtrados = filtrar_pagos(
                pagos,
                patente=patente,
                desde=desde,
                hasta=hasta,
                modalidad=modalidad
            )

            return transformar_pagos(filtrados)


    def consultar_recaudacion(
        self,
        desde=None,
        hasta=None
    ):
        from database.modelos import Pago

        with self._transaccion() as session:

            pagos = session.query(Pago).all()

            return calcular_recaudacion(
                pagos,
                desde=desde,
                hasta=hasta
            )
