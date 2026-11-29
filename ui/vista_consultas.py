from datetime import datetime
import tkinter as tk
from tkinter import ttk

from domain.servicio_cobro import ReglaNegocioError


def pesos(importe: int) -> str:
    return f"${importe:,}".replace(",", ".")


class VistaConsultas(ttk.Frame):
    def __init__(self, parent: tk.Misc, servicio) -> None:
        super().__init__(parent, padding=16)
        self.servicio = servicio
        self.patente = tk.StringVar(master=self)
        self.desde = tk.StringVar(master=self)
        self.hasta = tk.StringVar(master=self)
        self.modalidad = tk.StringVar(master=self, value="Todas")
        self.mensaje = tk.StringVar(master=self)
        self.total = tk.StringVar(master=self)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        filtros = ttk.Frame(self)
        filtros.grid(row=0, column=0, sticky="ew")
        campos = (
            ("Patente", self.patente),
            ("Desde (DD/MM/AAAA)", self.desde),
            ("Hasta (DD/MM/AAAA)", self.hasta),
        )
        for columna, (texto, variable) in enumerate(campos):
            filtros.columnconfigure(columna, weight=1)
            ttk.Label(filtros, text=texto).grid(row=0, column=columna, sticky="w", padx=4)
            entrada = ttk.Entry(filtros, textvariable=variable, width=19)
            entrada.grid(row=1, column=columna, sticky="ew", padx=4)
            entrada.bind("<Return>", lambda evento: self.actualizar())
        ttk.Label(filtros, text="Modalidad").grid(row=0, column=3, sticky="w", padx=4)
        ttk.Combobox(
            filtros, textvariable=self.modalidad, state="readonly", width=14,
            values=("Todas", "Por minuto", "Diaria", "Mensual"),
        ).grid(row=1, column=3, padx=4)
        ttk.Button(filtros, text="Consultar", command=self.actualizar).grid(row=2, column=2, sticky="e", pady=10)
        ttk.Button(filtros, text="Limpiar filtros", command=self.limpiar).grid(row=2, column=3, padx=4)
        ttk.Label(self, textvariable=self.mensaje, wraplength=730).grid(row=1, column=0, sticky="w", pady=(0, 8))
        self.pestanas = ttk.Notebook(self)
        self.pestanas.grid(row=2, column=0, sticky="nsew")
        self.estadias = self._tabla("Estadías", (
            ("patente", "Patente", 90), ("ingreso", "Ingreso", 160),
            ("salida", "Salida", 160), ("modalidad", "Modalidad", 110), ("importe", "Importe", 100),
        ))
        self.pagos = self._tabla("Pagos", (
            ("patente", "Patente", 90), ("fecha", "Registro del pago", 170),
            ("modalidad", "Modalidad", 130), ("importe", "Importe", 100),
        ))
        self.recaudacion = self._tabla("Recaudación", (
            ("modalidad", "Modalidad", 180), ("importe", "Recaudado", 150),
        ))
        ttk.Label(self, textvariable=self.total).grid(row=3, column=0, sticky="e", pady=12)
        ttk.Label(
            self, text="Fechas inclusivas. Estadías por fecha de ingreso. Pagos y recaudación por fecha de registro.",
            wraplength=730,
        ).grid(row=4, column=0, sticky="w")
        self.actualizar()

    def _tabla(self, titulo, columnas):
        pagina = ttk.Frame(self.pestanas, padding=8)
        pagina.rowconfigure(0, weight=1)
        pagina.columnconfigure(0, weight=1)
        self.pestanas.add(pagina, text=titulo)
        tabla = ttk.Treeview(pagina, columns=tuple(c[0] for c in columnas), show="headings")
        for clave, texto, ancho in columnas:
            tabla.heading(clave, text=texto)
            tabla.column(clave, width=ancho, minwidth=80)
        tabla.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(pagina, orient="vertical", command=tabla.yview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(pagina, orient="horizontal", command=tabla.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        tabla.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        return tabla

    def limpiar(self):
        self.patente.set("")
        self.desde.set("")
        self.hasta.set("")
        self.modalidad.set("Todas")
        self.actualizar()

    def actualizar(self):
        try:
            desde = datetime.strptime(self.desde.get().strip(), "%d/%m/%Y").date() if self.desde.get().strip() else None
            hasta = datetime.strptime(self.hasta.get().strip(), "%d/%m/%Y").date() if self.hasta.get().strip() else None
        except ValueError:
            self.mensaje.set("Revisa las fechas. Usa DD/MM/AAAA o deja el campo vacío.")
            return
        if desde is not None and hasta is not None and desde > hasta:
            self.mensaje.set("La fecha desde debe ser anterior o igual a la fecha hasta.")
            return
        filtros = dict(
            patente=self.patente.get().strip(), desde=desde, hasta=hasta,
            modalidad="" if self.modalidad.get() == "Todas" else self.modalidad.get(),
        )
        try:
            estadias = self.servicio.consultar_estadias(**filtros)
            pagos = self.servicio.consultar_pagos(**filtros)
            resumen = self.servicio.consultar_recaudacion(**filtros)
        except (ValueError, ReglaNegocioError) as error:
            self.mensaje.set(str(error))
            return
        for tabla in (self.estadias, self.pagos, self.recaudacion):
            tabla.delete(*tabla.get_children())
        for e in estadias:
            self.estadias.insert("", "end", values=(
                e.patente, e.fecha_ingreso.strftime("%d/%m/%Y %H:%M:%S"),
                e.fecha_salida.strftime("%d/%m/%Y %H:%M:%S") if e.fecha_salida else "Dentro",
                e.modalidad, pesos(e.monto_cobrado) if e.monto_cobrado is not None else "Pendiente",
            ))
        for p in pagos:
            self.pagos.insert("", "end", values=(
                p.patente, p.fecha_pago.strftime("%d/%m/%Y %H:%M:%S"), p.modalidad, pesos(p.monto),
            ))
        for modalidad, importe in resumen["desglose"].items():
            self.recaudacion.insert("", "end", values=(modalidad, pesos(importe)))
        self.total.set(f"Total recaudado con estos filtros: {pesos(resumen['total'])}")
        self.mensaje.set(f"{len(estadias)} estadías y {len(pagos)} pagos encontrados.")
