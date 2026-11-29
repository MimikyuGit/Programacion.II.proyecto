# Evidencia de verificación de la interfaz

La integración con SQLite se completó el 29 de noviembre de 2026. Las secciones fechadas el 27 describen las pruebas previas con el servicio de ejemplo. Los resultados actuales se detallan al final.

## Salida de vehículos — 27 de noviembre de 2026

Piero implementó el formulario de salida, el resumen de duración, modalidad e importe, y la actualización de vehículos presentes. Se usaron estadías en memoria y las clases de cobro del dominio de Vixo.

La verificación automatizada accionó el botón de salida en una ventana Tkinter con fechas controladas.

| Caso | Resultado observado |
| --- | --- |
| Estadía por minuto de 61 segundos | Duración 0:01:01, modalidad Por minuto e importe $60. |
| Estadía diaria de 61 segundos | Modalidad Diaria e importe $12.000. |
| Salida aceptada | El vehículo desaparece de la tabla de presentes. |
| Patente vacía, inválida o desconocida | Se muestra un error y se conservan los presentes. |
| Repetir salida | Se informa que el vehículo carece de una estadía activa. |
| Salida anterior al ingreso | El servicio de prueba rechaza la fecha y conserva la estadía activa. |
| Duración cero por minuto | Se aplica el mínimo de $30. |
| Estadía diaria de un día y un segundo | Se cobran dos días, $24.000. |

La integración del servicio completo con SQLite queda pendiente de alinear los campos del servicio y del ORM. Estas verificaciones corresponden a datos simulados y cálculos del dominio. Los datos de la demostración se pierden al cerrar la aplicación.

## Suscripción mensual y cobertura — 27 de noviembre de 2026

Se implementó una ventana de contratación en `ui/vista_operaciones.py`, conectada al servicio de prueba en memoria. Se reutiliza `CobroMensual` del dominio para el término, la vigencia y el cálculo. Se verificaron el formulario y la tabla en Tkinter con fechas controladas.

| Caso | Resultado observado |
| --- | --- |
| Contratación con patente registrada | Período de 30 días e importe de $85.000. |
| Fecha incorrecta o patente desconocida | Mensaje de error sin registrar una suscripción. |
| Período superpuesto | Se rechaza y se conserva la suscripción original. |
| Ingreso al inicio de la vigencia | Se aplica Mensual y se muestra en la tabla. |
| Salida posterior al vencimiento de una estadía cubierta | Importe adicional de $0 y retiro de la tabla. |
| Nuevo ingreso justo al término | Se aplica por minuto y se cobra su mínimo al salir inmediatamente. |
| Nueva suscripción que empieza al terminar la anterior | Se acepta sin superposición. |

Las verificaciones usan datos en memoria. El pago de contratación persistido y la recaudación mensual se comprobarán al integrar SQLite y los reportes.

## Implementación de la interfaz y pruebas reproducibles

La ventana principal se implementa en `ui/app.py`. Las operaciones se presentan en `ui/vista_operaciones.py` y las consultas en `ui/vista_consultas.py`. Las vistas reciben operaciones del servicio para que puedan probarse independientemente del almacenamiento. El servicio de ejemplo está en `ui/servicio_ejemplo.py` y reutiliza el cálculo de las modalidades de dominio. Las fórmulas de cobro se ejecutan mediante el método común `calcular_cobro`.

Las tablas de consulta muestran estadías activas y cerradas, pagos y recaudación total y desglosada. Los filtros de fechas se aplican al ingreso para las estadías y al registro del pago para pagos y recaudación. La contratación registra un solo pago mensual en memoria y las salidas cubiertas cierran por $0. El procesamiento de demostración se sustituirá por las consultas y funciones de reportes del equipo al integrar la persistencia.

Se ejecutó `python -m pytest tests/test_interfaz.py -q -p no:cacheprovider`. El resultado fue **10 pruebas aprobadas** usando ventanas Tkinter y fechas predefinidas. Los escenarios reproducibles se encuentran en ese archivo.

| Escenario | Resultado esperado y obtenido |
| --- | --- |
| Registro y búsqueda por patente normalizada | Nombre y teléfono visibles aunque el vehículo esté fuera. |
| Ingreso, rechazo de duplicado y salida de 70 segundos | Una estadía activa, fecha visible y cobro de $60. |
| Cambio a consultas después de una salida | Historial, pago y total actualizados. |
| Contratación mensual y errores | $85.000 y rechazo de fecha incorrecta, patente desconocida y superposición. |
| Estadía mensual que termina después del vencimiento | Salida por $0 y una sola recaudación de $85.000. |
| Ingreso justo al término de la suscripción | Se aplica la modalidad por minuto solicitada. |
| Estadía que cruza medianoche | Historial filtrado por ingreso y pago filtrado por su fecha de registro. |
| Pago mensual antes del inicio de la vigencia | Se incluye en el período de registro del pago. |
| Rango invertido, fecha inexistente y búsqueda sin resultados | Mensajes claros o tablas vacías con recaudación $0. |
| Patentes vacías, inválidas y desconocidas en ingreso y salida | Se conservan las estadías existentes y se muestran errores. |

## Estado previo a la integración

El servicio de dominio y los modelos ORM aún utilizan nombres diferentes para campos y modalidades. La aplicación de demostración arranca con datos en memoria. La persistencia al reiniciar, las transacciones reales, las consultas con SQLAlchemy y el procesamiento funcional de Jara se verificarán al compatibilizar esos módulos. El UML sigue pendiente de Vixo. Este informe recoge la evidencia de interfaz y se completará con los resultados de esas verificaciones del equipo.

## Integración con SQLite — 29 de noviembre de 2026

Se incorporó el cambio de Vixo que compatibiliza servicio y modelos y añade pruebas y UML. La aplicación inicia desde `main.py`, que crea el servicio real y llama a `iniciar_app`. El adaptador `ui/servicio_sqlite.py` convierte los nombres del ORM en los campos que necesitan las pantallas. Las estructuras compartidas se encuentran en `ui/datos.py`.

Los historiales se leen mediante SQLAlchemy en `database/consultas.py`. Las funciones puras `filtrar_registros` y `resumir_recaudacion`, en `reports/consultas.py`, reciben todos los datos y criterios, sin modificar registros ni consultar la base. Utilizan `filter`, `map`, `reduce` y `lambda` en las consultas reales de la aplicación. Se corrigió la fecha del pago mensual para que se registre al contratar, independientemente del inicio de la vigencia.

Se ejecutó `python -m pytest tests/test_interfaz.py tests/casos_verificacion.py tests/test_integracion_sqlite.py -q -p no:cacheprovider`. El resultado fue **39 pruebas aprobadas**, incluyendo las 25 de Vixo, las 10 de interfaz y 4 nuevas de integración.

| Verificación con SQLite | Resultado esperado y obtenido |
| --- | --- |
| Registro, búsqueda, ingreso y salida desde Tkinter | Contacto visible y 70 segundos cobrados como $60, con pago en el reporte. |
| Reapertura mediante una conexión nueva al archivo | Vehículo, estadía y pago recuperados con los mismos importes. |
| Contratación desde el formulario, superposición y salida después de vencer | Mensaje de rechazo al superponer, salida cubierta por $0 y un solo pago mensual. |
| Fechas de ingreso y pago distintas | Historial y recaudación respetan la fecha correspondiente a cada registro. |
| Pago mensual anterior al comienzo de la vigencia | Incluido en la recaudación de la fecha de contratación. |
| Error al guardar el pago de una salida | Se revierte la salida y la estadía permanece activa, sin pago parcial. |

Las pruebas SQLite usan archivos temporales y las verificaciones de dominio usan bases en memoria. El servicio de ejemplo se conserva para probar la interfaz independientemente de la persistencia. Los tres comandos de ejecución documentados utilizan el servicio real.
