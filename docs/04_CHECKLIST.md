# 04 · Checklist de desarrollo y pruebas

## Evidencias de la primera versión

- [x] Requisitos, contrato, plan y diseño V3. Apertura y vistas en pantalla virtual registradas en la bitácora.
- [x] Comprobados en Windows Python 3.15.0, Tk 9.0, Paho MQTT 2.2.0 y 10/10 pruebas iniciales.
- [x] Primer commit 3447fa3 y repositorio privado de GitHub comprobados.
- [x] Manual y configuración privada excluidos de Git.
- [x] Auditoría local. Se reprodujeron recuperación de datos anteriores, demora en cola, falso reposo y autorización con avisos activos.

## Segunda iteración

Implementado significa que existe código. La prueba local verifica lógica aislada o presentación. Solo la comprobación presencial valida el comportamiento del T300.

| Requisito | Implementación | Verificación local de la revisión | Validación física |
|---|---|---|---|
| R01–R02 MQTT y presencia | Implementado | CONNACK, SUBACK, rechazo parcial, pérdidas y recuperación aislados | Pendiente |
| R03–R04 Batería y modo | Implementado | Valores inválidos, carga y modos bloqueantes comprobados | Pendiente |
| R05 Órdenes | Implementado | Actividad, estado incompleto y resultados por ID comprobados | Pendiente |
| R06 y R09 Coordenadas y vista | Implementado | Inicialización, ángulo, orden temporal y ventana V3 revisados | Pendiente |
| R07–R08 Plataforma | Implementado en solo lectura por defecto | Formato, permisos, cancelación, envío a doble local e incertidumbre comprobados | Pendiente |
| R10 Robustez | Implementado | Caducidad, mensajes retenidos, duplicados, JSON incorrecto y cola saturada comprobados | Pendiente |

- [x] 42/42 pruebas aisladas superadas en Windows el 15/12/2026 (10 originales y 32 nuevas). Compilación en memoria de los cuatro módulos y el archivo de pruebas.
- [x] A01 y A10 comprobados en Windows sin red, con los botones bloqueados y cambio de vista 2D/3D. A02–A09 y A12–A14 disponen de comprobaciones locales de lógica. A11 requiere supervisión presencial.
- [x] Captura real de la V3 desconectada, con perfil provisional, sin valores de demostración.
- [x] PDF de cuatro páginas revisado con la captura V3, la tabla del perfil y los criterios A01–A14.
- [x] Revisión de Git, credenciales vacías y exclusiones del manual y la configuración privada. Sin commit ni push.

## Tercera iteración · avisos y cancelación

| Requisito | Implementación | Verificación local | Validación física |
|---|---|---|---|
| R11 / A15 | Aviso ámbar y bloqueo en tres capas | Intento en MANUAL, motivos de rechazo y cambio durante la confirmación | Pendiente |
| R12 / A16 | Botón integrado, confirmación y mensaje PUDU | Orden compatible, ausencia de orden, perfil, tarea distinta y doble pulsación | Pendiente |
| R13 / A17–A18 | Seguimiento por ID y actividad | Respuesta tardía, rechazo, corte, plazo vencido y ausencia de reenvío | Pendiente |

- [x] 64/64 pruebas sin sockets, con los 42 casos de la revisión 5662607 y 22 nuevos.
- [x] Compilación en memoria y comprobación de la ventana a 1120 × 735 y 910 × 710. Avisos de los tres controles desconectados sin publicación.
- [x] Captura V3 y PDF de cinco páginas con A01–A18.

## Cuarta iteración · nitidez en Windows

- [x] R14 / A19. Medidas antes y después en el mismo equipo. De 96 DPI y 1536 × 864 virtuales a Per-Monitor V2 con 120 DPI y 1920 × 1080. Escala automática de Tk de 1,33465 a 1,66831.
- [x] R15 / A20. Tamaños inicial, mínimo y dos anchos intermedios, maximización y restauración. Sin recortes detectados en los textos y mandos revisados. Registro visible, avisos de los tres controles bloqueados y vistas 2D/3D comprobados sin conexión.

| Escala | Inicio, área cliente | Mínimo | Método |
|---|---|---|---|
| 100 % | 1120 × 735 | 910 × 710 | Tk a 96 DPI, área útil de prueba de 1920 × 1032 |
| 125 % | 1400 × 919 | 1138 × 888 | Windows a 120 DPI, área útil medida de 1920 × 1020 |
| 150 % | 1680 × 930 | 1365 × 930 | Tk a 144 DPI, área útil de prueba de 1920 × 1008 |

- [x] 74/74 pruebas unitarias sin sockets, con los 64 casos anteriores intactos y 10 nuevos en `tests/test_display.py`. Las verificaciones de ventana son adicionales a la suite.
- [x] R15 / A21. PNG real en solo lectura de 1402 × 958 píxeles. PDF de seis páginas renderizado y revisado. Imagen de portada extraída e idéntica en dimensiones y valores RGB.
- [ ] Verificar Windows al 100 % y 150 % en pantallas configuradas a esas escalas y el cambio en caliente entre monitores. La maximización se realizó siempre con el escritorio real al 125 %.

## Quinta iteración · inicio desde el Explorador

- [x] R16 / A22. Lanzamiento del BAT desde otro directorio en el proyecto y en una copia temporal con espacios. Verificados `sys.executable`, entorno, ruta de `main.py` y directorio de trabajo.
- [x] La ventana de 1400 × 919 se mantuvo abierta a 120 DPI con Per-Monitor V2 tras terminar el BAT con código 0. El proceso de la interfaz no tenía consola.
- [x] R16 / A23. Sin main.py, config.ini, entorno virtual o Paho, el BAT mostró el aviso correspondiente, esperó una tecla y devolvió 1. Pruebas sobre carpetas temporales.
- [x] 74/74 pruebas unitarias originales superadas. Las verificaciones del BAT se realizaron aparte. Sin sockets de red ni publicaciones. Sin cambios en los módulos Python, las pruebas o las dependencias.
- [x] README y contrato actualizados. La apertura normal conserva el intento de conexión automática. No se validó la conexión física.

## Sexta iteración · respuesta visual de la V3

- [x] R17 / A24. Ocho botones con hover y transición de 100 ms, relieve hundido y fondo oscuro al pulsar, liberación y foco. La vista 2D/3D conserva el acento seleccionado al retirar el cursor.
- [x] A25. Cinco pruebas gráficas con eventos nativos. Se comprobaron el clic, tecla Espacio, pulsaciones rápidas, soltar fuera, el foco, el bloqueo durante la activación y la cancelación de transiciones.
- [x] A26. Confirmado que al bloquear los controles plataforma mantienen el estado deshabilitado y el aviso. La capa de publicación, MQTT y protocolo no se modificaron.
- [x] 79/79 pruebas unitarias superadas, sin broker. Las 74 anteriores se conservan.
- [x] DPI de 120, vista desconectada, ventana y tamaños originales comprobados. Captura PNG de 1402 × 958 y seis páginas del PDF revisadas. La imagen de portada coincide en RGB.

## Diagnóstico inicial · 15/12/2026, supersedido por exploración autorizada

- [x] Cliente Paho independiente y temporal, sin publicación, conectado a 10.10.70.180:1883.
- [x] CONNACK Success y SUBACK sin rechazo en los tres topics de la configuración base: connection QoS 1, state QoS 0 y visualization QoS 0.
- [x] 115 segundos acumulados de escucha. Cero mensajes recibidos. No se obtuvo JSON, fabricante, serie, versión, heartbeat, batería, modo, posición, frecuencia real ni estructura de órdenes.
- [x] No se amplió la suscripción a otros topics. No se probó ningún comando.
- [x] config.local.ini no existe; no se creó ni se copiaron credenciales. Escritura no confirmada.
- [x] Escucha inicial en los topics base sin mensajes. Se autorizó y realizó después una exploración #.
- [ ] Configurar escritura solo después de confirmar cada campo y destino con el profesor. Pruebas físicas corresponden al alumno.
- [x] Regresión local: 79/79 pruebas superadas con la red bloqueada.

## Lectura del T300 · R18, exploración autorizada

- [x] Comodín # temporal en QoS 0 durante 100 s, solo recepción. Se filtraron en memoria los candidatos T300/001. No se guardaron payloads de otros equipos.
- [x] Identidad observada T300 / 001. Topics de lectura con prefijo VDA/V2.0.0/T300/001/robot/.
- [x] connection ONLINE cada 10 s; visualization 1,4–1,6 s; state aproximadamente 11 s durante la ventana observada. Valores cambiantes en otra sesión.
- [x] Timestamp entrante timestamp ISO 8601 UTC, headerId entero y versión recibida 1.0.23.189128f@dev_v1.
- [x] Configuración local ignorada por Git sobrescribe los topics connection/state/visualization. Escritura no confirmada.
- [x] Interfaz recibió telemetría real durante 35 s. Batería, modo, orden, plataforma, seguridad y posición visibles.
- [x] Las tres acciones siguen bloqueadas ante `eStop=MANUAL`; `operatingMode=AUTOMATIC` no confirma el estado del E-stop.
- [x] Regresión actual: 80/80 pruebas unitarias, sin acceso al broker.
- [x] Profesor confirma que el T300 suele reportar `eStop=MANUAL` durante operación normal.
- [ ] Alumno y profesor validan elevación, descenso o cancelación en el robot según sus procedimientos.

## Perfil de escritura · R19

- [x] Manual PUDU, pp. 2 y 9–10, revisado: topic base, versión de ejemplo, timestamp, cabeceras y acciones.
- [x] Prefijo candidato `VDA/V2.0.0/T300/001/robot/instantActions` anotado únicamente en el `config.local.ini` ignorado por Git.
- [x] `write_confirmed=false`; no se publica ni se prueba una maniobra.
- [x] La V3 identifica el desacuerdo entre modo y eStop, y mantiene el bloqueo sin afirmar el estado físico real.
- [ ] Profesor/APK confirma topic completo y ACL de escritura.
- [ ] Profesor/APK confirma `version`, `timeStamp`/formato UTC y cabeceras manufacturer/serialNumber.
- [ ] Profesor confirma formato `actionId`/secuencia `headerId` y `blockingType` de `drop`.
- [ ] Completar claves privadas y activar escritura solo tras confirmación íntegra; realizar pruebas físicas posteriormente con el profesor.

## Compatibilidad del indicador E-stop · R20

- [x] VDA 5050 2.0.0 define `eStop=MANUAL` como parada pendiente de reconocimiento manual en el vehículo.
- [x] El state PUDU no expone en los mensajes observados otro indicador inequívoco del E-stop físico; `fieldViolation` no es equivalente.
- [x] Interbloqueo conservado; la interfaz indica seguridad no confirmada cuando recibe `AUTOMATIC` + `eStop=MANUAL`.
- [x] `pick`, `drop` y `cancelOrder` generados en memoria desde el perfil actual; ninguna publicación MQTT. Perfil indica `write_confirmed=false`.
- [ ] Profesor/APK identifica y documenta una señal fiable de E-stop físico liberado o corrige la semántica publicada.
- [ ] Comparar los JSON anonimizados de pick, drop y cancelOrder de los programas de aula antes de habilitar escritura.

- [x] Suite completa: 80/80 pruebas superadas sin broker; se conservaron los 80 casos.
- [x] Perfil privado carga los cuatro topics esperados y mantiene `write_confirmed=false`; no se importan credenciales.
- [x] `git diff --check` sin errores de espacio en blanco.

## Ajuste de `eStop=MANUAL` por indicación del usuario · 15/12/2026

- [x] Eliminada en `protocol.py` (`Telemetry.guard`) la restricción que bloqueaba el envío de órdenes cuando `safetyState.eStop == 'MANUAL'`. Se mantienen los bloqueos para `AUTOACK`, `REMOTE`, `fieldViolation=True`, valores inválidos/incompletos y `operatingMode != 'AUTOMATIC'`.
- [x] Actualizada en `main.py` la etiqueta de parada de emergencia para `MANUAL` a `MANUAL · control en manual`.
- [x] Actualizadas las pruebas en `tests/test_protocol.py` (`test_pudu_t300_prefixed_topics_and_firmware_header` y `test_safety`) y ejecutada la suite completa: **80/80 pruebas superadas** sin broker (`.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v`).
- [x] Habilitada la configuración operativa en `config.ini` (`VDA/V2.0.0/T300/001/robot/...`, `drop_blocking=HARD`, `write_confirmed=true`) y `protocol.py` para ejecución directa tras clonar el repositorio sin depender de `config.local.ini` (conservando credenciales y manual fuera de Git). Suite completa: **80/80 pruebas superadas**.
- [x] `git diff --check` sin errores.

La validación física en el aula sigue pendiente.

## Validación física en el aula (no realizada)

| Prueba | Resultado esperado | Resultado real |
|---|---|---|
| Configuración | APK, fabricante, serie, exclusividad de topics y acceso autorizados | Pendiente |
| Tiempo y formato | Reloj UTC, headerId, cadencia de cada topic y escala de batería contrastados | Pendiente |
| Perfil de escritura | Revisar p. 10, identidad, versión, hora, UUID, blockingType y respuesta por ID sin probar variantes | Pendiente |
| TCP 1883 | Puerto accesible desde red aula | Pendiente |
| MQTT | CONNACK y SUBACK correctos | Pendiente |
| Robot | Heartbeat ONLINE de identidad correcta | Pendiente |
| Lectura | % batería y modo coinciden con pantalla PUDU | Pendiente |
| Orden | Estado real y actividad coinciden | Pendiente |
| Coordenadas | X/Y/theta coinciden con telemetría; vista 2D/3D consistente | Pendiente |
| Manual | Los tres controles bloqueados y aviso ámbar exacto sin publicación | Pendiente |
| Cancelación | Verificar clases de tarea compatibles, autorización, estado, respuesta por ID y cese efectivo con el profesor | Pendiente |
| Cancelación incierta | Revisar registros autorizados de cortes o falta de respuesta, sin provocar fallos físicos | Pendiente |
| Automático seguro | Flechas disponibles solo sin maniobra/tarea/carga y con seguridad reportada | Pendiente |
| Elevar | Un pick, subida física y resultado confirmado | Pendiente |
| Descender | Un drop, bajada física y resultado confirmado | Pendiente |
| Conexión perdida | Bloqueo, sin reenvío; datos no vigentes no se muestran como actuales | Pendiente |
| Reconexión | Se exige ONLINE y telemetría posterior, sin reenvíos | Pendiente |

No provocar condiciones de peligro para probar bloqueos. Verificar los casos peligrosos con las pruebas unitarias y con procedimientos autorizados por el profesor. El control de seguridad real corresponde al robot.

## Extras aplazados

- [ ] Recibir plano/mapa físico.
- [ ] Calibrar coordenadas del plano.
- [ ] Definir puntos y navegación.
- [ ] Misiones de carga y descarga con movimiento.
