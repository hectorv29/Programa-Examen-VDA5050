# 02 · Especificación técnica (spec-driven)

## Arquitectura mínima

`main.py` (Tkinter) coordina `protocol.py` (estado y validaciones) y `mqtt_link.py` (Paho, MQTT TCP). `map_view.py` dibuja una cuadrícula y un modelo orientado. La comunicación se ejecuta en el hilo de Paho; los callbacks colocan eventos en una cola, consumida cada 200 ms por Tkinter. Se consumen hasta 300 eventos por ciclo. Si se llena la cola de 600, se cierra la sesión, se invalida la telemetría y se pide reconectar. Las pruebas automáticas bloquean los sockets.

## Diseño de interfaz y alcance

Una pantalla en modo oscuro (grafito y azul), con tarjetas de conexión MQTT, conexión del robot, batería y modo de operación. Vista de posición 2D/3D y coordenadas X/Y/θ; panel lateral de órdenes, plataforma y diagnóstico. El botón de elevar es verde y el de descender rojo, con flechas y texto; los colores se atenúan cuando están bloqueados. El motivo del bloqueo se indica debajo. El rojo de descenso identifica la acción, no una parada de emergencia.

La cuadrícula muestra únicamente coordenadas reales recibidas. El mapa de instalaciones, la simulación, la navegación y las misiones de carga y descarga quedan fuera de esta entrega. En Windows se han superado 74 pruebas aisladas y se ha revisado la interfaz desconectada. La validación física sigue pendiente.

### Renderizado de la V3 en Windows · R14 y R15

Antes de crear la primera ventana, `create_root()` solicita Per-Monitor DPI Awareness V2 y respeta la política existente si el proceso ya está configurado. En sistemas antiguos se intenta usar los DPI del sistema. Se conserva el valor automático de `tk scaling`. Tk convierte los puntos de Segoe UI. Para la geometría de inicio y los elementos del Canvas se redondean los píxeles según la relación entre los DPI de Tk y 96. La ventana se limita al área de trabajo, reservando espacio para su marco. Si la altura útil es escasa, se reducen márgenes. El zoom y el dibujo del modelo mantienen las coordenadas en metros.

Los símbolos de los mandos se dibujan como texto para conservar el contraste del estado deshabilitado. Los indicadores y ejes se trazan en el Canvas. Los iconos de cabecera y ventana se generan a su tamaño de destino. La escala se calcula al abrir la aplicación. La migración en caliente entre monitores con DPI distintos no está validada.

### Inicio desde el Explorador · R16

`Abrir PUDU T300.bat` toma como directorio de trabajo la carpeta del propio archivo y entrecomilla las rutas. Comprueba `main.py`, la configuración base y el entorno local. Verifica en un proceso breve que el intérprete de la carpeta puede importar Tkinter, los módulos de la aplicación y la API de Paho necesaria. Importar `main` no ejecuta su función de inicio.

Si la comprobación es correcta, inicia `.venv\Scripts\pythonw.exe` con `main.py` sin esperar al cierre de la interfaz. Se ejecuta la versión guardada en disco, sin consultar GitHub. Se mantienen `create_root()`, la configuración y el intento normal de conexión. En caso de fallo de preparación, muestra una indicación en la consola, espera una tecla y devuelve un código de error. No recurre a Python global ni instala paquetes.

### Respuesta visual de los botones · R17

Los ocho controles usan botones nativos de Tk. Las transiciones de color duran unos 100 ms y se ejecutan sin bloquear el bucle de la ventana. Pulsar oscurece el fondo y hunde el relieve dentro del mismo borde. El foco usa el contorno de teclado nativo. 2D o 3D conserva su acento azul al salir el cursor.

El refresco de telemetría respeta el estado activo. Se cancelan las transiciones al bloquear, ocultar o destruir el control. En Tk 9.0.4 el espacio se vincula a una activación inmediata y única para evitar repeticiones diferidas al mantenerlo, y que un cambio de estado pendiente reactive un mando.

### Respuesta visual de los botones · R17

Mantener los botones nativos de Tk, el clic y el comando original. Aplicar una transición de fondo de unos 100 ms mediante el bucle de Tk. La pulsación usa un tono más oscuro y relieve hundido, con el mismo tamaño exterior. El foco de teclado debe distinguirse del azul que identifica la vista seleccionada. La disponibilidad sigue dependiendo exclusivamente de las comprobaciones existentes.

En Tk 9.0.4 se observó que la activación diferida de teclado restaura el estado anterior aunque el botón se haya bloqueado durante la espera. Espacio debe usar una única invocación nativa inmediata por pulsación habilitada, sin repetir al mantener la tecla ni dejar otro comando programado. La liberación y la pérdida de foco solo restauran la presentación.

El refresco periódico debe respetar una pulsación en curso. Al bloquear u ocultar un botón o al destruirlo, cancelar los cambios de color pendientes. Ningún efecto puede invocar comandos, publicar mensajes, abrir diálogos ni añadir esperas a la lógica de control.

## Contrato de comunicación y recuperación

La configuración de p. 2 del manual propone `robot/state`, `robot/visualization`, `robot/connection`, `robot/instantActions` y valores de identidad `T300`, `001`. El manual deja estos campos configurables. El broker del aula es 10.10.70.180, puerto TCP 1883, y sustituye el host del ejemplo. Se solicitan QoS 0 para state y visualization y QoS 1 para connection como criterio de integración VDA 2.0 (§6.2), pendiente de verificar con la APK. Se verifica el identificador de la solicitud, la cantidad de respuestas del SUBACK y la autorización de cada topic. Se aceptan solo mensajes de la identidad y topic configurados. Client ID único, sesión limpia, reconexión con espera creciente, MQTT 3.1.1 por TCP sin TLS, limitado a la red del aula.

| Topic | Dirección | Campos principales |
|---|---|---|
| state | robot → interfaz | batteryState.batteryCharge, charging; operatingMode; orderId; driving; paused; nodeStates; edgeStates; actionStates; lastNodeId; forkState.forkHeight; errors; safetyState; agvPosition |
| visualization | robot → interfaz | agvPosition.x, y, theta, positionInitialized, mapId |
| connection | robot → interfaz | connectionState (ONLINE, OFFLINE, CONNECTIONBROKEN) |
| instantActions | interfaz → robot | `pick`, `drop` y `cancelOrder` |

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

El perfil distribuido solo permite lectura. `write_confirmed` solo se reconoce en `config.local.ini` con todos los campos privados indicados en README. La APK y el cliente usan esquemas INI distintos. Para escribir se exige una configuración privada explícita del destino, identidad, topics y formato de comandos, cotejada con el profesor. La confirmación humana queda vinculada a la maniobra elegida y a la revisión del estado. Caduca a los 15 s o al recibir un nuevo state, perder la conexión o iniciar el envío. Comprobar de nuevo la cola, la conexión y todas las protecciones antes de publicar. Para la plataforma se exige AUTOMATIC, driving y paused falsos, batería entre 0 y 100 sin carga eléctrica, eStop NONE, fieldViolation falso, listas de nodos, aristas y errores vacías, y acciones anteriores terminales con identificadores únicos. No probar variantes mediante maniobras.

QoS 0 y retain=false para no retransmitir una acción física automáticamente al reconectar. No se considera entrega garantizada; se observa el `actionId` en `state.actionStates`. `FINISHED` y `FAILED` se muestran según el robot. No se deduce el éxito por altura, tiempos ni confirmación de publicación. Acción incierta bloquea el control hasta resolución. No se publica automáticamente al arrancar, al conectar o al cerrar. Una pérdida de señal, error de publicación o espera superior a 90 s deja el resultado incierto. Hace falta un estado terminal correlacionado o revisión física explícita del operador con condiciones vigentes. El seguimiento reside en memoria durante la sesión.

### Bloqueos y cancelación de la orden actual

R11. Un intento sobre un control deshabilitado solo explica el bloqueo durante seis segundos en el panel central. En MANUAL el aviso ámbar integrado lleva el título «Orden no enviada.» y el texto «El robot se encuentra en modo manual. Cambia a modo automático para ejecutar órdenes.». Se distingue entre broker, robot, suscripciones, estado caducado o incompleto, modo, carga, tarea, parada, campo, errores y perfil. Las comprobaciones se repiten en la capa de publicación, aunque se invoque sin la interfaz.

R12. Según las pp. 5 y 8–9, el T300 admite cancelar la tarea actual por instantActions. Se usa una acción con actionType `cancelOrder`, actionDescription `TaskAction`, blockingType `HARD`, actionParameters `[]` y actionId único. Se mantiene la cabecera del perfil confirmado. La p. 9 no envía orderId como parámetro. El cliente conserva el identificador de la orden para mostrarlo al operador y controlar cambios. Si el robot cambia de tarea antes de que se reciba el cambio, el cliente no puede garantizar a qué orden se aplicará la solicitud.

El manual no enumera todas las precondiciones. Como política conservadora, se exige estado válido, AUTOMATIC, perfil verificado para esta acción, batería válida sin carga eléctrica, seguridad libre, sin errores ni acciones no terminales ni solicitudes pendientes. Hace falta orderId no vacío y evidencia de ejecución por desplazamiento o nodos/aristas pendientes identificados. Es admisible una orden en movimiento o en pausa con recorrido pendiente. El identificador persistente o la pausa por sí solos no bastan. Se conserva el bloqueo de elevación y descenso durante una tarea. No se presupone que cancelOrder interrumpa pick o drop.

R13. El diálogo identifica la orden y requiere permiso explícito. Todo nuevo state invalida ese permiso. Se comunica por separado que Paho aceptó la solicitud y que se espera al robot. Se exige FINISHED del actionId de cancelación y cese de actividad de la orden, sin otra orden contradictoria. FAILED del ID correspondiente indica rechazo. Los códigos 90017 y 90019 ayudan al diagnóstico, sin atribuirlos por sí solos a esta solicitud. La pérdida de comunicación, el plazo agotado o un envío incierto bloquean nuevos intentos. Tras perder la conexión, un FINISHED anterior sin cese de actividad requiere nueva evidencia correlacionada. Si reaparece actividad, se retira la indicación anterior de éxito. No hay reenvío. Una revisión física nunca se presenta como confirmación del robot. Cancelar una tarea no es una parada de emergencia.

### Diagnóstico de telemetría real · R18

El 15/12/2026 una suscripción independiente de solo lectura al comodín `#`, autorizada por el profesor, duró 100 s en QoS 0. Se descartó inmediatamente cualquier mensaje que no identificara `T300 / 001` o que no tuviera ese identificador en el topic. Se localizaron los topics `VDA/V2.0.0/T300/001/robot/connection`, `.../robot/state` y `.../robot/visualization`. El estado publicó también `.../robot/order`; esa telemetría contenía identificadores de una orden, pero no se guarda ni se incorpora a la aplicación. La causa de la falta de lectura era el prefijo del topic que faltaba en config.ini.

La identidad coincide con el perfil distribuido: fabricante `T300`, serie `001`. Los mensajes observados usan `timestamp` en UTC, `headerId` entero y versión recibida `1.0.23.189128f@dev_v1`. visualization llegó cada 1,4–1,6 s y connection cada 10 s; state cada 11 s en esa ventana. El manual describe 10 s para visualization/connection en una tabla y 30 s como predeterminado en el texto, y 30 s para state. La frecuencia depende de la configuración de APK. La aplicación ya admite `timestamp` y no rechaza la versión recibida.

El `config.local.ini` ignorado por Git sobrescribe los tres topics entrantes observados y contiene el topic saliente esperado como candidato; `write_confirmed=false`. La interfaz se comprobó durante 35 s en recepción. Mostró ONLINE, batería 77 %, modo AUTOMATIC, forkHeight bruto 0, orden vacía, resultado de acción y posición inicializada en el mapa recibido. El state reportó `safetyState.eStop=MANUAL`.

### Perfil de escritura · evidencia y pendientes

El manual, p. 2, configura `interfaceName=VDA`, `majorVersion=V2.0.0`, manufacturer `T300`, serialNumber `001` y topic genérico `robot/instantActions`. La escucha autorizada confirmó ese prefijo completo para los tres topics entrantes. Por tanto, `VDA/V2.0.0/T300/001/robot/instantActions` es el topic esperado por derivación. Se anotó como candidato en `config.local.ini`, con `write_confirmed=false`; el destino de publicación y su ACL todavía requieren confirmación del profesor/APK. No se publicó.

| Campo | Evidencia del manual / datos leídos | Estado para el equipo del aula |
|---|---|---|
| Identidad | Lectura real y APK: manufacturer `T300`, serial `001`; ejemplos de comandos p. 9–10 dejan ambos campos vacíos | Confirmar si los comandos deben enviar identidad vacía o explícita |
| Topic | APK p. 2: `robot/instantActions`; prefijo de lectura observado `VDA/V2.0.0/T300/001/robot/` | Candidato derivado; profesor debe confirmar topic y permiso de publicación |
| Versión de comando | Ejemplos instantActions p. 9–10: `v1`; la APK declara `majorVersion=V2.0.0` | Confirmar que el firmware activo requiere `v1`; no copiar versión de telemetría |
| Timestamp | Ejemplos de escritura: `timeStamp`, ISO 8601 UTC con `Z`; telemetría recibida usa `timestamp` | Confirmar nombre de campo y formato aceptado por APK |
| actionId | Ejemplos numéricos secuenciales; el programa genera UUID hexadecimal único | Confirmar formato permitido y política de unicidad/headerId |
| blockingType | `pick=HARD`, `cancelOrder=HARD`; ejemplo de `drop` instantáneo lo omite | `pick` y cancelación documentados; confirmar si `drop` debe omitirlo o usar HARD |
| actionParameters | Los ejemplos de `pick`, `drop` y `cancelOrder` usan lista vacía | Confirmado por el manual; verificar cualquier requisito añadido por la configuración local |
| QoS / retain | La aplicación prevé QoS 0 y retain=false para evitar que una acción se repita tras reconectar | Confirmar que el broker recibe ese nivel; mantener retain=false y sin reintentos |

La configuración privada mantiene `write_confirmed=false`. El cargador exige que todas las claves del perfil estén declaradas localmente cuando se habilite, de modo que no basta con cambiar la bandera. No usar formatos alternativos para experimentar con el robot.

### Discordancia del indicador E-stop · R20

El profesor informa que el T300 suele publicar `operatingMode=AUTOMATIC` junto con `safetyState.eStop=MANUAL` mientras opera normalmente. La especificación oficial VDA 5050 2.0.0 define `eStop=MANUAL` como una parada que requiere reconocimiento manual en el vehículo; `operatingMode=AUTOMATIC` describe el control por parte del master y no es una señal de que el E-stop esté liberado. Por tanto, el reporte del firmware no corresponde al significado definido por VDA, aunque el robot acepte órdenes de otros programas.

El manual PUDU no documenta otro indicador inequívoco del circuito de emergencia. El state recibido contiene `safetyState.eStop` y `fieldViolation`; este último solo indica la violación del campo de protección. La lista `errors` puede ayudar al diagnóstico, pero su ausencia no confirma el estado del circuito de parada. No se encontró una señal alternativa que permita reemplazar `eStop` con seguridad. El programa mantiene el bloqueo y ahora presenta el estado como seguridad no confirmada, sin afirmar que el paro físico esté activado ni ignorar `eStop=MANUAL`.

Para levantar este bloqueo hace falta una definición oficial del firmware/APK que identifique una señal fiable de parada física liberada, o una corrección/configuración PUDU que publique el valor VDA correspondiente. Que otros programas publiquen órdenes no demuestra por sí solo el estado de seguridad del circuito.

### Comparación de mensajes de escritura

El generador actual coincide con los ejemplos PUDU en `timeStamp`, `version=v1`, las descripciones (`Lift`, `DropOff`, `TaskAction`) y `actionParameters=[]`. Difiere en que envía identidad explícita `T300/001` frente a los ejemplos vacíos, genera `actionId` hexadecimal UUID frente a IDs numéricos de ejemplo y añade `blockingType=HARD` a `drop` frente a su omisión en p. 10. `headerId` empieza en 0 por proceso y se incrementa; VDA requiere incremento por topic, pero no se verificó si el robot acepta reinicio tras abrir la aplicación. La generación se puede probar localmente, pero no afirmar compatibilidad con los programas de compañeros sin sus JSON publicados o una exportación de configuración anonimizada. El perfil sigue deshabilitado.

## Criterios de aceptación

| ID | Criterio |
|---|---|
| A01 | Sin conexión, los indicadores carecen de valores ficticios y los tres controles están bloqueados. |
| A02 | El broker y el robot tienen indicadores independientes. La lectura requiere ONLINE vigente de la identidad exacta y un state posterior. |
| A03 | La batería y el modo coinciden con el equipo, teniendo en cuenta la escala de la APK. Se indica si está cargando. |
| A04 | La actividad se calcula con state aunque persista el orderId de una tarea finalizada. |
| A05 | La posición inicializada, finita y reciente se muestra en 2D y 3D. El ángulo pasa de radianes a grados. |
| A06 | Con datos de seguridad completos y permiso del operador, una pulsación confirmada de cada flecha produce un solo comando en el topic correcto. |
| A07 | Únicamente el actionId correspondiente permite asociar el resultado a la maniobra. |
| A08 | Las flechas se bloquean en manual, movimiento, carga, pausa, E-stop, campo ocupado, tareas pendientes o datos incompletos o antiguos. |
| A09 | En desconexión o timeout se bloquean las flechas y no hay reenvío automático. |
| A10 | La aplicación se abre sin mapa real y permite cambio de vista sin generar órdenes. |
| A11 | El alumno prueba el equipo inmóvil con el profesor y el área despejada. El resultado se anota en la bitácora. |
| A12 | Tras pérdida y nuevo ONLINE, estado y posición anteriores siguen invalidados hasta recibir datos posteriores. |
| A13 | El perfil provisional, una confirmación vencida, cambios de estado, cola pendiente o datos de control inválidos bloquean el envío. |
| A14 | Duplicados y mensajes retrasados no renuevan la vigencia. Se identifica cada suscripción rechazada. |
| A15 | En MANUAL los tres controles explican el bloqueo en ámbar y ninguna ruta de envío publica. |
| A16 | Solo una orden activa compatible permite confirmar una solicitud de cancelación, ligada al estado vigente. |
| A17 | El cliente distingue espera, rechazo y cancelación confirmada por ID y cese de actividad. |
| A18 | Una desconexión o un plazo vencido mantienen el bloqueo y nunca generan otra cancelación. |
| A19 | En el portátil, la ventana detecta la resolución física y los DPI actuales sin virtualización a 96 DPI. |
| A20 | A 96, 120 y 144 DPI se comprueban tamaño inicial, mínimo y maximizado, textos, controles, avisos y vistas 2D/3D sin red. |
| A21 | El PNG conserva los píxeles de la ventana real sin datos de prueba. La imagen extraída del PDF coincide en dimensiones y píxeles RGB. |
| A22 | Desde otro directorio y con espacios en la ruta, se abre la V3 local con pythonw del entorno. El BAT termina mientras la ventana permanece abierta y mantiene High DPI. |
| A23 | Si faltan main.py, la configuración base, el entorno o una dependencia, el BAT indica cómo proceder y evita iniciar la aplicación. |
| A24 | Los ocho botones distinguen hover, pulsación, liberación y foco sin variar de tamaño. La selección de vista permanece visible al salir el cursor. |
| A25 | Ratón y espacio activan una sola vez. Soltar fuera cancela el clic. Las pulsaciones rápidas, el bloqueo y el cierre no dejan transiciones activas ni tareas diferidas. |
| A26 | Los tres mandos bloqueados siguen atenuados y muestran el aviso previsto, sin confirmación, publicación ni ejecución. |
| A27 | CONNACK/SUBACK no se muestran como robot online. Solo mensajes actuales aceptados por identidad y topic confirman conexión y telemetría. |
| A28 | La configuración local declara el topic candidato con escritura desactivada; cada campo del comando queda completo y confirmado antes de habilitarlo. AUTOMATIC con eStop=MANUAL se explica como seguridad sin confirmar y bloquea los tres controles. |

## Evidencias y validación pendiente

El 15/12/2026 se ejecutaron 10 pruebas originales y 32 nuevas en la segunda iteración en Windows con Python 3.15.0, Tk 9.0 y Paho 2.2.0. Se probaron en aislamiento los cortes, el orden temporal, los callbacks, la presentación del estado de órdenes, los bloqueos y la correlación de resultados. La captura V3 documenta A01 y se comprobó el cambio de vista de A10 sin conexión.

La tercera iteración añade 22 casos y conserva las 42 pruebas anteriores. Resultado de la suite completa en Windows el 15/12/2026: 64/64 sin sockets. Se probaron el bloqueo manual, el cambio de orden o de modo durante el diálogo, el contrato de la p. 9, la correlación, el rechazo, la pérdida de conexión y la prevención de duplicados. Se revisó el aviso en los tres controles deshabilitados con MQTT desconectado. Las condiciones de cancelación son decisiones conservadoras del cliente pendientes de contraste con el firmware.

La cuarta iteración conserva esas 64 pruebas y añade 10 de DPI y dibujo. Pasaron las 74 con sockets bloqueados. En Windows, Python 3.15.0 y Tk 9.0.4, la ventana pasó de 96 DPI virtualizados a 120 DPI reales. El escritorio pasó de 1536 × 864 lógicos a 1920 × 1080 visibles para Tk. La escala medida de Tk pasó de 1,33465 a 1,66831 píxeles por punto. Se comprobó el 125 % real y se reprodujeron 96 y 144 DPI dentro de Tk, con el área útil correspondiente. El PNG nativo y la imagen del PDF coinciden en los 1402 × 958 píxeles RGB.

La quinta iteración conserva las 74 pruebas. Se ejecutó el BAT desde un directorio distinto, tanto en el proyecto como en una copia temporal con espacios en la ruta y un entorno funcional. En ambos casos se comprobó el intérprete local, la ventana visible a 120 DPI y la salida del BAT sin consola persistente. Solo durante la prueba se interceptó el inicio MQTT y se bloquearon sockets y publicaciones. Se verificaron por separado los avisos por ausencia de main.py, config.ini, entorno y Paho.

La sexta iteración añade cinco pruebas nativas de botones y conserva las 74 anteriores. Se comprobaron Enter/Leave, pulsación y liberación, arrastrar fuera, espacio del teclado, clics rápidos, foco, bloqueo y cancelación de temporizadores. En Tk 9.0.4 se corrigió una activación diferida al pulsar espacio, que podía dejar un control bloqueado en estado activo. La suite se ejecuta con red bloqueada. Las pruebas gráficas usaron la ventana de Windows a 120 DPI.

La suscripción # autorizada localizó la familia de topics y corrigió la lectura sin cambiar el protocolo. La aplicación confirmó telemetría real durante una prueba de 35 s. Pasaron 80/80 pruebas locales con la suite sin red. Las acciones físicas y el formato de escritura siguen sin validar.

En el aula, cotejar primero la configuración del T300, la hora, las frecuencias y las lecturas. Solo el alumno con el profesor podrá validar A11 y las acciones en un equipo inmóvil, sin carga, con zona libre y parada física accesible. Registrar por separado aceptación local, respuesta del robot y movimiento observado. Los resultados físicos siguen pendientes en 04_CHECKLIST.md.

Fuentes principales: manual PUDU suministrado (pp. 2–5, 7–10 y 12–18) y [VDA 5050, versión 2.0.0, §6.2](https://github.com/VDA5050/VDA5050/blob/2.0.0/VDA5050_EN_V1.md#MchsaQ) como contraste para QoS.

## Futuro: mapa real

Cuando se aporte el mapa, determinar formato, unidades, origen, resolución, orientación y correspondencia con mapId. No asumir que píxeles equivalen a metros. Después añadir nodos identificados y rutas de `order` en una fase separada, con sus propias pruebas y autorización.
