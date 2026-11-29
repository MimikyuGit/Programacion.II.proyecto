import tkinter as tk
from tkinter import messagebox, ttk
import traceback

from ui.vista_consultas import VistaConsultas
from ui.vista_operaciones import VentanaBusqueda


class Aplicacion:
    def __init__(self, ventana: tk.Tk, servicio) -> None:
        self.ventana = ventana
        self.servicio = servicio
        ventana.title("Gestión de estacionamiento")
        ventana.geometry("900x720")
        ventana.minsize(760, 520)
        ventana.report_callback_exception = self.mostrar_error
        self.pestanas = ttk.Notebook(ventana)
        self.pestanas.pack(fill="both", expand=True)
        operaciones = ttk.Frame(self.pestanas)
        self.pestanas.add(operaciones, text="Operaciones")
        operaciones.rowconfigure(0, weight=1)
        operaciones.columnconfigure(0, weight=1)
        canvas = tk.Canvas(operaciones, highlightthickness=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        barra = ttk.Scrollbar(operaciones, orient="vertical", command=canvas.yview)
        barra.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=barra.set)
        contenido = ttk.Frame(canvas)
        item = canvas.create_window((0, 0), window=contenido, anchor="nw")
        contenido.bind("<Configure>", lambda evento: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda evento: canvas.itemconfigure(item, width=evento.width))
        self.operaciones = VentanaBusqueda(
            contenido, servicio.buscar_vehiculo, servicio.registrar_vehiculo,
            servicio.registrar_ingreso, servicio.listar_presentes, servicio.registrar_salida,
            servicio.contratar_suscripcion_mensual,
        )
        self.consultas = VistaConsultas(self.pestanas, servicio)
        self.pestanas.add(self.consultas, text="Historial y recaudación")
        self.pestanas.bind("<<NotebookTabChanged>>", self.actualizar_consultas)

    def actualizar_consultas(self, evento=None):
        if self.pestanas.select() == str(self.consultas):
            self.consultas.actualizar()

    def mostrar_error(self, tipo, error, traza):
        traceback.print_exception(tipo, error, traza)
        messagebox.showerror(
            "Error de operación", "No se pudo completar la operación. Revisa los datos e inténtalo de nuevo.",
            parent=self.ventana,
        )


def iniciar_app(servicio, session_factory=None):
    from database.conexion import SessionLocal
    from ui.servicio_sqlite import ServicioInterfazSQLite

    ventana = tk.Tk()
    Aplicacion(ventana, ServicioInterfazSQLite(servicio, session_factory or SessionLocal))
    ventana.mainloop()


def main():
    from main import crear_servicio

    iniciar_app(crear_servicio())


if __name__ == "__main__":
    main()
