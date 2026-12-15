# 05 · Bitácora de desarrollo

| Fecha | Trabajo realizado | Resultado |
|---|---|---|
| 15/12/2026 | Revisión del manual PUDU suministrado (18 páginas) y enunciado del profesor. | Identificados topics, mensajes, acciones y diferencias en cabeceras. |
| 15/12/2026 | Consulta ficha oficial T300. | Dimensiones 835 × 500 × 1350 mm; referencia visual del modelo con elevación. |
| 15/12/2026 | Definición del alcance y contrato técnico; programación del modelo de telemetría, MQTT, interfaz y proyección del robot. | Primera versión de código completa, pendiente de integración. |
| 15/12/2026 | Redacción y consolidación de documentos spec-driven, plan y checklist de la primera versión. | Alcance básico documentado y extras aplazados. |
| 15/12/2026 | Pruebas unitarias con datos de prueba aislados del programa y sin broker. | 10 de 10 superadas; ver tests/test_protocol.py. |
| 15/12/2026 | Compilación y prueba de arranque de la ventana con pantalla virtual, tamaño mínimo y cambio a 3D. | Correcta apertura; flechas deshabilitadas sin conexión. Inspección visual de ventana y renderizado de ambas vistas con una pose de prueba aislada, no incluida en la aplicación. |
| 15/12/2026 | Intento de instalar Paho en el entorno de ejecución. | No disponible en su índice de paquetes. No se ha probado la comunicación real. |
| 15/12/2026 | Revisión visual v2: paleta grafito y azul, cabecera, indicadores de estado, botones inactivos y cuadrícula; eliminado el pie académico. | main.py y map_view.py. Compilación, 10 pruebas unitarias y revisión visual en pantalla virtual (2D/3D, desconectado). Sin cambios en MQTT ni en el protocolo. |
| 15/12/2026 | Revisión visual v3: colores semánticos verde/rojo para plataforma, atenuados cuando no está disponible. | main.py, spec-driven y checklist actualizados; 10/10 pruebas unitarias, compilación, apertura y cambio 2D/3D verificados; captura real desconectada. Sin cambios en comunicación ni validaciones. |
| 15/12/2026 | Auditoría posterior en Windows. | Python 3.15.0, Tk 9.0, Paho 2.2.0 y 10/10 pruebas. GitHub privado y master coincidente con 3447fa3. Sin acceso al broker. |
| 15/12/2026 | Casos aislados de auditoría. | Se reprodujeron reutilización de estado al recuperar ONLINE, pérdida sin marcar incertidumbre, antigüedad incorrecta en cola, cambios de modo pendientes, falso reposo, avisos permisivos y retroceso de mensajes. La p. 10 omite blockingType en drop. |
| 15/12/2026 | Revisión previa de docs/01 a 05. | Contrato de recuperación y de escritura, prioridades, criterios y evidencias separados antes de cambiar código. |
| 15/12/2026 | Correcciones en protocol.py, mqtt_link.py, main.py y config.ini. | Perfil provisional de solo lectura, revisión por topic y tiempo, recuperación con datos nuevos, diagnóstico, seguimiento por ID y autorización ligada a la acción. Se conserva la V3. |
| 15/12/2026 | Ampliación de tests/test_protocol.py. | Primera ejecución ampliada de 38 casos con un fallo y un error de preparación. Se renovó el heartbeat en la prueba de caducidad independiente y se cambió la configuración temporal a lectura en memoria. Después pasaron 38/38. |
| 15/12/2026 | Revisión de casos límite y prueba final. | Se añadieron cuatro casos sobre cabeceras contradictorias, acción pendiente, reconexión y pérdida del transporte. Pasaron 42/42 (10 originales y 32 nuevas) con sockets bloqueados. Compilación en memoria correcta de los cuatro módulos y el archivo de pruebas. |
| 15/12/2026 | Interfaz en Windows y captura PUDU_T300_interfaz_v3.png. | Pantalla de 1536 × 864 puntos lógicos. Ventana de 1120 × 735, mínimo 910 × 710 y vistas 2D/3D. Se ajustó la posición inicial para evitar la barra de tareas. Captura final de 1402 × 959 píxeles sin telemetría y con ambas flechas bloqueadas. |
| 15/12/2026 | Actualización de README, PROMPT_CONTINUACION, docs/01 a 05 y SpecDriven_PUDU_T300.pdf. | Cuatro páginas renderizadas y revisadas, con captura y criterios A01–A14. Se ajustó la compresión del PDF para que Git lo trate como binario. Sin cambios en dependencias, sin acceso al broker y sin maniobras. |
| 15/12/2026 | Revisión de Git. | Se comprobaron los 14 archivos de la revisión. El manual y config.local.ini quedan excluidos. Credenciales vacías en la configuración distribuida. Commit y push aplazados para revisión del alumno. |
| 15/12/2026 | Inicio de la tercera iteración sobre 5662607. | Revisión de las pp. 5, 8–9 y 13–15 del manual. Antes del código, docs/01, 02 y 03 incorporaron R11–R13, A15–A18 y el plan de trabajo. |
| 15/12/2026 | Avisos y cancelación en main.py, protocol.py y mqtt_link.py. | Aviso ámbar integrado al pulsar un control deshabilitado. Se revalida el modo al publicar. La cancelación usa TaskAction, HARD y parámetros vacíos. Se distingue envío, espera, rechazo, incertidumbre y confirmación por ID con cese de actividad. |
| 15/12/2026 | Ampliación de tests/test_protocol.py. | Se conservaron 42 pruebas y pasaron 20 nuevas. Se añadieron otras dos sobre pérdida de conexión con respuesta parcial y reaparición de actividad. Resultado final de 64/64 con sockets bloqueados. Compilación en memoria correcta. |
| 15/12/2026 | Revisión de la V3 en Windows sin red. | Al añadir el botón, el registro quedaba reducido en el tamaño mínimo. Se ajustaron márgenes internos y se comprobó el diagnóstico en 910 × 710 y 1120 × 735. Pulsar los tres controles desconectados mostró el aviso sin publicar. El mensaje de MANUAL se comprobó en pruebas aisladas. |
| 15/12/2026 | Documentación y Aules. | Actualizados README, PROMPT_CONTINUACION, especificaciones, contrato, plan, checklist y bitácora. Captura PNG de 1402 × 959 con los tres controles bloqueados y PDF de cinco páginas revisadas. Sin conexiones al aula, pruebas físicas, commit ni push. |
| 15/12/2026 | Cuarta iteración desde 39d2432. Revisión del manual y definición de R14–R15, A19–A21 y plan antes del código. | El proceso original no reconocía DPI. Windows ampliaba una ventana de 1120 × 735 desde 96 DPI a una pantalla de 1920 × 1080 al 125 %. Se reprodujo el marco anterior de 1402 × 959. |
| 15/12/2026 | Configuración previa a Tk y revisión de main.py y map_view.py. | Per-Monitor V2 confirmado a 120 DPI. Tk 9.0.4 pasó de 1,33465 a 1,66831 píxeles por punto sin forzar su escala. Se ajustaron Segoe UI, contraste, iconos, paneles, indicadores, rejilla, ejes y proyección. |
| 15/12/2026 | Pruebas gráficas sin conexión. | Se descartaron los SVG en los botones por el tramado de Tk al bloquearlos. Al 150 % faltaba altura para el registro. Se ajustaron márgenes y se repitieron los ensayos al 125 % real y al 100 % y 150 % en Tk. Pasaron las comprobaciones de tamaño mínimo, inicial, intermedios, maximizado y restauración. |
| 15/12/2026 | Pruebas de regresión y entrega para Aules. | 64 pruebas anteriores y 10 nuevas superadas sin sockets. Captura de la propia ventana con PrintWindow y marco visible de 1402 × 958. PDF revisado en sus seis páginas e imagen verificada píxel a píxel. Sin cambios en Windows, MQTT, protocolo ni permisos. Sin commit ni push. |
| 15/12/2026 | Quinta iteración sobre 87699e8. Definición de R16 y A22–A23 y planificación antes del BAT. | Añadido Abrir PUDU T300.bat en la raíz. Usa pythonw del entorno local y comprueba módulos sin abrir MQTT. El arranque posterior de main.py mantiene la configuración habitual. |
| 15/12/2026 | Pruebas de arranque en Windows. | El primer aislamiento también bloqueó la consulta local del nombre del equipo al importar Paho. Se permitió esa consulta local y se mantuvo el bloqueo de sockets, inicio MQTT y publicaciones. Dos aperturas correctas a 120 DPI sin consola permanente. Cuatro ausencias detectadas en carpetas temporales. |
| 15/12/2026 | Regresión y documentación del inicio. | 74/74 pruebas superadas. Sin cambios en los módulos, el entorno real ni los requisitos de instalación. Sin conexión al broker, órdenes, commit ni push. |
| 15/12/2026 | Sexta iteración sobre 87699e8. Contrato R17, A24–A26 y plan antes del cambio. | Ocho botones con color normal, hover, hundimiento y foco. Transición Tk de 100 ms. Selección de vista persistente. El lanzador se conserva intacto. |
| 15/12/2026 | Pruebas de botones y regresión. | Cuatro casos iniciales detectaron una activación de teclado diferida en Tk 9.0.4. Se sustituyó por activación única inmediata de Espacio. 79/79 pruebas en total. Ratón, teclado, pulsaciones rápidas, bloqueo y liberación fuera verificados sin red. |
| 15/12/2026 | Captura y PDF de Aules. | PNG real desconectado de 1402 × 958. PDF de seis páginas con resumen de la sexta iteración. Diseño V3, protocolo y protecciones conservados. Sin commit ni push. |

## Pendiente antes de entregar como validado

- Confirmar conexión y topics reales con el profesor.
- Contrastar perfil de escritura (version, timeStamp/timestamp, fabricante/serie), frecuencia de mensajes, estados de seguridad y respuesta por actionId.
- Confirmar qué tareas admite cancelOrder, cómo responde la APK y cómo acreditar la cancelación con el profesor. La página 9 no aporta un parámetro de destino orderId.
- Probar elevación y descenso físicamente, sin carga y en zona segura, bajo supervisión del profesor.
- Actualizar esta bitácora con las pruebas efectivamente realizadas.
- Cuando exista el mapa, añadirlo en otra fase.

## Plantilla para nuevas entradas

`Fecha | Cambio real | Archivos modificados | Pruebas realizadas y resultados | Pendientes`.

No marcar como validada una función que solo esté implementada ni una prueba que no se haya ejecutado.
