# 03 · Plan de programación

## Punto de partida · 15/12/2026

Primera versión realizada. Requisitos R01–R10, contrato, cuatro módulos, UI V3 y 10 pruebas del modelo. Entorno Windows con Paho y repositorio privado comprobados. Auditoría local completada. Queda pendiente toda validación de hardware.

## Segunda iteración · orden de trabajo

| Fase | Trabajo | Criterio de cierre | Estado |
|---|---|---|---|
| 1 | Revisar especificaciones, contrato, plan, checklist y bitácora | Distinguir hipótesis y hechos de la auditoría | Documentado |
| 2 | Corregir MQTT, telemetría y permisos | A01–A02, A08–A09 y A12–A14 sin datos reutilizados | Implementado y probado localmente |
| 3 | Revisar lecturas, acciones y diagnóstico | A03–A07 con perfil PUDU provisional bloqueado | Lógica local revisada, contraste físico pendiente |
| 4 | Ampliar pruebas y verificar V3 en Windows sin red | Pruebas aisladas, sintaxis y A10 comprobados | 42/42, sintaxis y vistas correctas |
| 5 | Actualizar documentación, PDF, captura y revisar Git | Evidencias locales, archivos de Aules coherentes y sin secretos | PDF y PNG revisados. Cambios locales para revisión |
| 6 | Contrastar configuración y validar lectura en aula | Registrar frecuencias, identidad, permisos y datos reales | Pendiente de aula |
| 7 | Validar plataforma con el profesor | A06–A09 y A11 con evidencias físicas y actionId | Pendiente de aula |

Si el firmware difiere, revisar primero el contrato, adaptar solo lo confirmado, repetir las pruebas y anotar resultados. Mapa, rutas y misiones quedan aplazados hasta petición explícita.

## Tercera iteración · avisos y cancelación

Se parte de la revisión 5662607 con 42 pruebas. Se mantienen pendientes las fases presenciales anteriores.

| Paso | Trabajo y criterio de cierre | Estado |
|---|---|---|
| 1 | Revisar las pp. 5, 8–9 y 13–15 y definir R11–R13 y A15–A18 antes del código | Documentado |
| 2 | Separar controles comunes y requisitos específicos de plataforma y cancelación. Validar también al publicar | Implementado y probado localmente |
| 3 | Integrar el aviso ámbar y el botón en V3 con seguimiento por actionId | Implementado y revisado sin red |
| 4 | Mantener las 42 pruebas y ampliar la regresión sin red. Revisar la interfaz y las entregas | 64/64 pruebas. PDF y captura actualizados |
| 5 | Verificar con el profesor la compatibilidad de cada tipo de orden, las respuestas y la cancelación efectiva | Pendiente de aula |

## Cuarta iteración · nitidez en Windows

Partida en 39d2432. Se limita el cambio a presentación, pruebas y documentación. Se mantienen MQTT, VDA5050 y las condiciones de envío.

1. Medir resolución lógica y física, contexto DPI, escala de Tk y marco de la ventana antes de modificar la V3. Definir R14–R15 y A19–A21.
2. Configurar el proceso antes de Tk, limitar la geometría al área útil y ajustar fuentes, iconos y dibujo del Canvas.
3. Conservar las 64 pruebas y añadir cobertura gráfica. Verificar los tres factores, el redimensionado y las vistas, indicando qué se observa directamente en Windows.
4. Capturar la ventana desconectada, insertar sus píxeles originales en el PDF y revisar las páginas. Registrar las evidencias en el checklist y la bitácora.

**Cierre local del 15/12/2026.** Pasos 1–4 completados. Pasaron 74/74 pruebas. El portátil permaneció al 125 %. Se reprodujeron las otras dos escalas en Tk. Quedan pendientes el contraste físico al 100 % y 150 %, el cambio entre monitores y las fases de aula.

## Quinta iteración · inicio desde el Explorador

1. Partir de 87699e8, verificar el entorno y el arranque actual y definir R16 y A22–A23.
2. Añadir únicamente un BAT en la raíz, con rutas relativas al propio archivo, comprobaciones previas y apertura sin consola permanente.
3. Probar desde otro directorio con la red bloqueada. Comprobar la ventana, el intérprete, High DPI y el cierre del BAT. Probar ausencias en una carpeta temporal sin tocar el entorno de trabajo.
4. Ejecutar las 74 pruebas existentes, comprobar la integridad del código y registrar el uso, los resultados y los límites en la documentación.

**Cierre local del 15/12/2026.** Completados los cuatro pasos. Dos aperturas aisladas y cuatro casos de error comprobados en Windows. Las 74 pruebas anteriores siguen pasando.

## Sexta iteración · respuesta visual de la V3

1. Revisar los eventos de Tk y el refresco de la interfaz. Definir R17 y A24–A26 antes de cambiar el código.
2. Aplicar el comportamiento visual común sin sustituir el comando nativo ni modificar el lanzador, MQTT o las protecciones.
3. Mantener las 74 pruebas. Añadir comprobaciones de interacción, foco, bloqueo, pulsaciones rápidas, cierre y escala. Aislar el transporte en las pruebas de ventana.
4. Verificar las dimensiones, capturar la V3 desconectada y contrastar el PNG con la imagen del PDF. Registrar resultados y revisar con Git.

**Cierre local del 15/12/2026.** Completados los cuatro pasos. Cinco pruebas nativas nuevas y 74/74 existentes. Ratón, teclado, bloqueo, salida del cursor, tamaño y foco revisados en Tk. PNG de 1402 × 958 y PDF de seis páginas actualizados. Sin broker, órdenes, commit ni push.

## Diagnóstico de telemetría y lectura real · R18

1. Suscribirse en solo lectura durante al menos 90 s a los topics base y, con autorización del profesor, realizar una escucha temporal QoS 0 a `#`. Filtrar en memoria el robot T300 asignado y descartar el resto.
2. Comparar identidad, prefijos, cabeceras, timestamps, frecuencia y campos de lectura observados con el manual, sin conservar payloads ajenos ni publicar mensajes.
3. Sobrescribir únicamente los tres topics de lectura en `config.local.ini`, ignorado por Git, y comprobar en la interfaz las lecturas actuales.
4. Mantener `write_confirmed=false`; confirmar por separado con el profesor destino y formato de escritura antes de habilitar maniobras.
5. Registrar el motivo de los bloqueos y dejar la validación física al alumno con el profesor.

**Resultado local 15/12/2026.** La escucha autorizada localizó `VDA/V2.0.0/T300/001/robot/{connection,state,visualization}`. La interfaz recibió lectura real; batería, modo automático, estado de orden, altura de plataforma, seguridad y pose se procesaron. El profesor confirmó que el T300 suele reportar `eStop=MANUAL` en operación; VDA define ese valor como reconocimiento de parada pendiente. Se conserva el bloqueo a la espera de una señal PUDU fiable que resuelva la discordancia.

## Preparación de escritura sin maniobras · R19

1. Contrastar pp. 2 y 9–10 del manual, la identidad de telemetría y la configuración actual del equipo.
2. Dejar el topic completo esperado en la configuración privada como candidato inferido y mantener `write_confirmed=false`.
3. Explicar en la V3 que `eStop=MANUAL` requiere reconocimiento según VDA y que AUTOMATIC no comprueba el estado físico. Mantener bloqueadas las acciones.
4. Solicitar al profesor/APK un indicador fiable del E-stop físico y mensajes anonimizados de los clientes del aula.
5. Confirmar topic/ACL, versión, timestamp, identidad, `actionId`, secuencia `headerId`, `blockingType` y QoS con esos datos.
6. Completar y habilitar el perfil solo si se verifica toda la seguridad y el formato. Conservar las 80 pruebas existentes; maniobras físicas quedan para el alumno y profesor.
