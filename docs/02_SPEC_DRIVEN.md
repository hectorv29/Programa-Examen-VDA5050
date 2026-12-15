# 02 · Especificación técnica (spec-driven)

## Arquitectura mínima

`main.py` (Tkinter) coordina `protocol.py` (estado y validaciones) y `mqtt_link.py` (Paho, MQTT TCP). `map_view.py` dibuja una cuadrícula y un modelo orientado. La comunicación se ejecuta en el hilo de Paho; los callbacks colocan eventos en una cola, consumida cada 200 ms por Tkinter. Se consumen hasta 300 eventos por ciclo. Si se llena la cola de 600, se cierra la sesión, se invalida la telemetría y se pide reconectar. Las pruebas automáticas bloquean los sockets.

## Diseño de interfaz y alcance

Una pantalla en modo oscuro (grafito y azul), con tarjetas de conexión MQTT, conexión del robot, batería y modo de operación. Vista de posición 2D/3D y coordenadas X/Y/θ; panel lateral de órdenes, plataforma y diagnóstico. El botón de elevar es verde y el de descender rojo, con flechas y texto; los colores se atenúan cuando están bloqueados. El motivo del bloqueo se indica debajo. El rojo de descenso identifica la acción, no una parada de emergencia.

La cuadrícula muestra únicamente coordenadas reales recibidas; no representa paredes ni obstáculos hasta importar el mapa. No hay simulación, navegación entre puntos ni misiones de carga y descarga en esta entrega. En Windows se han superado 42 pruebas aisladas y se ha revisado la interfaz desconectada. La validación física sigue pendiente.

## Contrato de comunicación y recuperación

La configuración de p. 2 del manual propone `robot/state`, `robot/visualization`, `robot/connection`, `robot/instantActions` y valores de identidad `T300`, `001`. El manual deja estos campos configurables. El broker del aula es 10.10.70.180, puerto TCP 1883, y sustituye el host del ejemplo. Se solicitan QoS 0 para state y visualization y QoS 1 para connection como criterio de integración VDA 2.0 (§6.2), pendiente de verificar con la APK. Se verifica el identificador de la solicitud, la cantidad de respuestas del SUBACK y la autorización de cada topic. Se aceptan solo mensajes de la identidad y topic configurados. Client ID único, sesión limpia, reconexión con espera creciente, MQTT 3.1.1 por TCP sin TLS, limitado a la red del aula.

| Topic | Dirección | Campos principales |
|---|---|---|
| state | robot → interfaz | batteryState.batteryCharge, charging; operatingMode; orderId; driving; paused; nodeStates; edgeStates; actionStates; lastNodeId; forkState.forkHeight; errors; safetyState; agvPosition |
| visualization | robot → interfaz | agvPosition.x, y, theta, positionInitialized, mapId |
| connection | robot → interfaz | connectionState (ONLINE, OFFLINE, CONNECTIONBROKEN) |
| instantActions | interfaz → robot | acciones `pick` y `drop` exclusivamente |

`state` se reporta típicamente cada 30 s y en cambios, según p. 12. La p. 2 da 10 s para visualization/connection mientras p. 17 indica 30 s como predeterminado. Se elige 75 s para caducidad inicial configurable y 90 s para resultado de acción; verificar periodos del equipo. No se considera `ONLINE` retenido ni estado/pose retenidos como telemetría reciente. El plazo se cuenta desde la recepción en Paho con reloj monotónico, incluyendo la espera en cola. Se exige `timestamp` con zona horaria y `headerId` entero sin signo de 32 bits. Se usa la mayor antigüedad entre la espera local y la diferencia UTC. El cliente rechaza un adelanto superior a 5 s. Los límites son decisiones locales pendientes de medir en aula. Se ordena por topic, admitiendo el paso del contador de su máximo a cero. Rechazar duplicados y retrocesos. No exigir una hora reciente al aviso de pérdida (última voluntad). Ante pérdida de MQTT, OFFLINE, CONNECTIONBROKEN o caducidad de ONLINE, invalidar estado y pose, cancelar permisos y marcar incierta la acción pendiente. Tras recuperar ONLINE, exigir datos nuevos. Una pose sin inicializar o fuera de rango no se dibuja.

La batería se muestra con la escala recibida (p. 2). `orderId` debe ser texto y puede estar vacío o persistir cuando la orden ya terminó. `lastNodeId` puede ser nulo. Pausa, movimiento, nodos, aristas y acciones determinan la actividad. Distinguir espera, inicio, ejecución, pausa y resultados terminales. Datos incompletos o desconocidos no equivalen a reposo. Si hay una acción local pendiente sin resultado correlacionado, se indica que falta confirmación. Dos estados distintos con la misma cabecera invalidan la lectura. Mostrar la altura bruta, sin suponer unidades. Interpretar avisos PUDU de las pp. 14–15 y bloquear ante errores activos, incluidos los de nivel warning.

### Acciones de elevación

Las pp. 5 y 9–10 permiten elevar con `pick` y bajar con `drop` por instantActions. Se usa una sola acción en `actions`, con `actionParameters: []`. No se publica en order.

| Campo | Manual PUDU | Decisión provisional |
|---|---|---|
| blockingType | pick usa HARD. drop lo omite en p. 10 y usa HARD dentro de order en p. 7 | Confirmar HARD u omisión para drop instantáneo. |
| manufacturer / serialNumber | Vacíos en los comandos de p. 10. T300 / 001 de ejemplo en p. 2 | Preferir identidad explícita. Solo admitir cabecera vacía tras confirmar el perfil y topic exclusivo. |
| version | v1 en escritura, 1.0.23 en ejemplos recibidos, V2.0.0 como majorVersion de configuración | No deducir la versión de escritura de la lectura. |
| timeStamp | timeStamp en escritura y timestamp en respuestas | UTC ISO 8601. Confirmar las mayúsculas. |
| actionId | Cadenas numéricas de ejemplo | UUID hexadecimal único de la aplicación, pendiente de verificar. |
| headerId | Entero | Contador por topic de salida de 32 bits. |

El perfil distribuido solo permite lectura. `write_confirmed` solo se reconoce en `config.local.ini` con todos los campos privados indicados en README. La APK y el cliente usan esquemas INI distintos. Para escribir se exige una configuración privada explícita del destino, identidad, topics y formato de comandos, cotejada con el profesor. La confirmación humana queda vinculada a la maniobra elegida y a la revisión del estado. Caduca a los 15 s o al recibir un nuevo state, perder la conexión o iniciar el envío. Comprobar de nuevo la cola, la conexión y todas las protecciones antes de publicar. Se exige AUTOMATIC, driving y paused falsos, batería entre 0 y 100 sin carga eléctrica, eStop NONE, fieldViolation falso, listas de nodos, aristas y errores vacías, y acciones anteriores terminales con identificadores únicos. No probar variantes mediante maniobras.

QoS 0 y retain=false para no retransmitir una acción física automáticamente al reconectar. No se considera entrega garantizada; se observa el `actionId` en `state.actionStates`. `FINISHED` y `FAILED` se muestran según el robot. No se deduce el éxito por altura, tiempos ni confirmación de publicación. Acción incierta bloquea el control hasta resolución. No se publica automáticamente al arrancar, al conectar o al cerrar. Una pérdida de señal, error de publicación o espera superior a 90 s deja el resultado incierto. Hace falta un estado terminal correlacionado o revisión física explícita del operador con condiciones vigentes. El seguimiento reside en memoria durante la sesión.

## Criterios de aceptación

| ID | Criterio |
|---|---|
| A01 | Sin conexión, los indicadores carecen de valores ficticios y ambas flechas están bloqueadas. |
| A02 | El broker y el robot tienen indicadores independientes. La lectura requiere ONLINE vigente de la identidad exacta y un state posterior. |
| A03 | La batería y el modo coinciden con el equipo, teniendo en cuenta la escala de la APK. Se indica si está cargando. |
| A04 | La actividad se calcula con state aunque persista el orderId de una tarea finalizada. |
| A05 | La posición inicializada, finita y reciente se muestra en 2D y 3D. El ángulo pasa de radianes a grados. |
| A06 | Con datos de seguridad completos y permiso del operador, una pulsación confirmada de cada flecha produce un solo comando en el topic correcto. |
| A07 | Únicamente el actionId correspondiente permite asociar el resultado a la maniobra. |
| A08 | No se permite actuar en manual, movimiento, carga, pausa, E-stop, campo ocupado, tareas pendientes o datos incompletos/antiguos. |
| A09 | En desconexión o timeout se bloquean las flechas y no hay reenvío automático. |
| A10 | La aplicación se abre sin mapa real y permite cambio de vista sin generar órdenes. |
| A11 | El alumno prueba el equipo inmóvil con el profesor y el área despejada. El resultado se anota en la bitácora. |
| A12 | Tras pérdida y nuevo ONLINE, estado y posición anteriores siguen invalidados hasta recibir datos posteriores. |
| A13 | El perfil provisional, una confirmación vencida, cambios de estado, cola pendiente o datos de control inválidos bloquean el envío. |
| A14 | Duplicados y mensajes retrasados no renuevan la vigencia. Se identifica cada suscripción rechazada. |

## Evidencias y validación pendiente

El 15/12/2026 se ejecutaron 10 pruebas originales y 32 nuevas en Windows con Python 3.15.0, Tk 9.0 y Paho 2.2.0. Se probaron en aislamiento los cortes, el orden temporal, los callbacks, la presentación del estado de órdenes, los bloqueos y la correlación de resultados. La captura V3 documenta A01 y se comprobó el cambio de vista de A10 sin conexión.

En el aula, cotejar primero la configuración del T300, la hora, las frecuencias y las lecturas. Solo el alumno con el profesor podrá validar A11 y las acciones en un equipo inmóvil, sin carga, con zona libre y parada física accesible. Registrar por separado aceptación local, respuesta del robot y movimiento observado. Los resultados físicos siguen pendientes en 04_CHECKLIST.md.

Fuentes principales: manual PUDU suministrado (pp. 2–5, 7, 9–10 y 12–18) y [VDA 5050, versión 2.0.0, §6.2](https://github.com/VDA5050/VDA5050/blob/2.0.0/VDA5050_EN_V1.md#MchsaQ) como contraste para QoS.

## Futuro: mapa real

Cuando se aporte el mapa, determinar formato, unidades, origen, resolución, orientación y correspondencia con mapId. No asumir que píxeles equivalen a metros. Después añadir nodos identificados y rutas de `order` en una fase separada, con sus propias pruebas y autorización.
