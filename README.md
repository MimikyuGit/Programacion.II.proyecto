# Sistema de Gestión y Cobro de Estacionamiento

Aplicación de escritorio desarrollada en **Python** para administrar el ingreso y la salida de vehículos de un estacionamiento, gestionar suscripciones mensuales, calcular cobros y consultar reportes de ingresos recaudados.

Proyecto integrador desarrollado para la asignatura **Programación 2** — Departamento de Ingeniería Informática, **Universidad Católica de Temuco (UCT)**.

---

## Equipo de Desarrollo

| Integrante | Usuario de GitHub |
| :--- | :--- |
| **Vicente Barrientos** | [@MimikyuGit](https://github.com/MimikyuGit) |
| **Piero Soto** | [@PieroSotoUCT](https://github.com/PieroSotoUCT) |
| **Benjamin Jara** | [@Benjaminjarabecker](https://github.com/Benjaminjarabecker) |

---

## Tecnologías y Requisitos

* **Lenguaje:** Python 3.10 o superior
* **Interfaz Gráfica:** Tkinter
* **ORM y Base de Datos:** SQLAlchemy + SQLite
* **Paradigmas aplicados:** Programación Orientada a Objetos

## Estado de la interfaz

Las pantallas de operaciones, suscripción mensual, historial y recaudación funcionan con un servicio de prueba en memoria. Al cerrar se pierden los registros de la demostración. La integración con el servicio real, SQLite y el procesamiento funcional de Jara está pendiente de compatibilizar sus operaciones y modelos.

| Integrante | Distribución de tareas |
| --- | --- |
| Vicente Barrientos | Modalidades, reglas de negocio, integración en `main.py`, verificaciones de cobro y UML. |
| Benjamin Jara | SQLAlchemy, SQLite, consultas, procesamiento funcional de reportes y datos persistentes de ejemplo. |
| Piero Soto | Tkinter, pruebas de interacción, README e informe con las evidencias del equipo. |

---

## Cómo Ejecutar el Proyecto

Desde la raíz del repositorio, ejecuta:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m ui.busqueda
```

En la ventana de búsqueda, escribe una patente y haz clic en **Buscar** o presiona Enter. Esta versión usa datos de ejemplo.

También puedes ejecutar `python -m ui.app`. La pestaña **Operaciones** permite buscar, registrar, ingresar y retirar vehículos. El botón **Suscripción mensual** abre su formulario. La barra vertical permite recorrer las operaciones en ventanas pequeñas.

| Patente | Resultado esperado |
| :--- | :--- |
| `ABCD12` | Muestra el Toyota Yaris. |
| `EFGH34` | Muestra el Hyundai Accent. |
| `ZZZZ99` | Indica que no se encontró el vehículo. |
| Campo vacío | Pide ingresar una patente. |

### Probar el registro de vehículos

1. En **Registro de vehículos**, ingresa una patente nueva como `JK-LM-56`, un nombre como `Ana Pérez` y un teléfono como `912345678`. Haz clic en **Registrar**. La confirmación muestra la patente normalizada `JKLM56`.
2. Busca `JKLM56` para comprobar que aparece el vehículo. Si intentas registrarlo de nuevo, verás el aviso de patente duplicada.
3. Prueba con la patente vacía, el nombre vacío o un teléfono de menos de seis caracteres para ver el mensaje correspondiente.

### Probar el ingreso al estacionamiento

1. En **Ingreso al estacionamiento**, ingresa `ABCD12`, selecciona **Por minuto** y haz clic en **Registrar ingreso**. La confirmación y la tabla **Vehículos presentes** muestran la modalidad aplicada.
2. Ingresa `EFGH34` con **Diaria**. Ambos vehículos deben aparecer en la tabla con sus respectivas modalidades.
3. Intenta ingresar `ABCD12` de nuevo o usa `ZZZZ99`. La ventana avisa que el vehículo ya está dentro o que la patente no está registrada. La tabla conserva solo los ingresos aceptados.

Los registros y los ingresos de esta demostración se guardan en memoria y se pierden al cerrar la aplicación.

### Probar la salida del estacionamiento

1. Registra el ingreso de `ABCD12` por minuto. En **Salida del estacionamiento**, escribe esa patente y pulsa **Registrar salida**. Se muestran duración, modalidad e importe, y el vehículo desaparece de **Vehículos presentes**.
2. Repite con `EFGH34` en modalidad diaria. Las tarifas actuales del dominio son $30 por minuto iniciado y $12.000 por día iniciado, con una unidad mínima.
3. Repite una salida o prueba una patente vacía, inválida o desconocida. Se muestra el aviso correspondiente y los vehículos presentes se conservan.

La salida usa estadías simuladas en memoria y las clases de cobro de `domain/modalidades.py`. La integración del servicio completo con SQLite está pendiente.

### Probar la suscripción mensual

1. Abre **Suscripción mensual**, escribe una patente registrada y revisa la fecha y hora de inicio en formato `DD/MM/AAAA HH:MM:SS`.
2. Pulsa **Contratar**. Aparecen el período de 30 días y el importe de $85.000 definido en el dominio. El inicio está incluido y el término está excluido.
3. Registra un ingreso dentro de la vigencia. La modalidad aplicada y la tabla muestran **Mensual**, aunque hayas seleccionado por minuto o diaria.
4. Registra la salida. El importe adicional es **$0** y el vehículo desaparece de la tabla.
5. Intenta contratar otra suscripción superpuesta, usar una patente desconocida o una fecha incorrecta. La ventana muestra el error.

Las suscripciones y sus pagos de contratación se guardan en memoria y aparecen en la consulta de pagos. La persistencia en SQLite queda pendiente de integración.

### Consultar historiales y recaudación

1. Abre **Historial y recaudación** después de realizar operaciones. Los resultados se actualizan al entrar en esa pestaña.
2. Puedes filtrar por patente, modalidad y fechas con formato `DD/MM/AAAA`. Los campos vacíos permiten consultar todos los registros. Pulsa **Consultar** para aplicar los filtros o **Limpiar filtros** para restablecerlos.
3. Revisa las pestañas **Estadías**, **Pagos** y **Recaudación**. Las estadías activas muestran **Dentro** y su importe **Pendiente**. Las finalizadas muestran la fecha de salida y el importe.
4. El filtro de estadías usa la fecha de ingreso. Pagos y recaudación usan la fecha de registro del pago. Ambos días del rango están incluidos. La recaudación muestra el total y el desglose de las tres modalidades con los mismos filtros.
5. Una suscripción genera un pago mensual al contratar. Las salidas cubiertas aparecen por $0 en estadías y conservan ese único pago mensual.

### Tarifas de la demostración

| Modalidad | Tarifa |
| --- | --- |
| Por minuto | $30 CLP por minuto iniciado, mínimo un minuto. |
| Diaria | $12.000 CLP por bloque de 24 horas iniciado, mínimo un bloque. |
| Mensual | $85.000 CLP por 30 días consecutivos. |

### Verificar la interfaz

Desde la raíz, con el entorno activado, ejecuta `python -m pytest tests/test_interfaz.py -q`. Estas pruebas necesitan una sesión gráfica con Tkinter disponible. Comprueban registro y búsqueda, ingreso y salida, suscripción, errores y filtros, actualización de tablas y recaudación mensual con el servicio de prueba. Los datos se generan dentro de cada prueba.

### Módulos de la interfaz y conexión pendiente

| Módulo | Responsabilidad |
| --- | --- |
| `ui/app.py` | Ventana principal, navegación y actualización de consultas. Recibe el servicio en `Aplicacion(ventana, servicio)`. |
| `ui/vista_operaciones.py` | Formularios, tabla de presentes y mensajes de operaciones. |
| `ui/vista_consultas.py` | Filtros y presentación de historiales y recaudación. |
| `ui/servicio_ejemplo.py` | Datos y operaciones en memoria para desarrollar y probar las vistas. |
| `ui/busqueda.py` | Entrada compatible con el comando de ejecución anterior. |

Para integrar el servicio real, este debe ofrecer `buscar_vehiculo`, `registrar_vehiculo`, `registrar_ingreso`, `listar_presentes`, `registrar_salida` y `contratar_suscripcion_mensual`, además de `consultar_estadias`, `consultar_pagos` y `consultar_recaudacion`. Las tres consultas reciben `patente`, `desde`, `hasta` y `modalidad`. Las fechas de filtro son objetos `date` o `None`, y una modalidad vacía incluye todas.

Las estadías devueltas exponen `patente`, `fecha_ingreso`, `fecha_salida`, `modalidad` y `monto_cobrado`. Los pagos exponen `patente`, `fecha_pago`, `modalidad` y `monto`. La recaudación devuelve un diccionario con `total` y `desglose`, cuyas claves son `Por minuto`, `Diaria` y `Mensual`. Los resultados del servicio de ejemplo muestran estos campos y se usan en las pruebas. Los errores esperados pueden comunicarse mediante `ValueError` o `ReglaNegocioError`.
