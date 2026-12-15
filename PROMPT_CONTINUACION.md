# Continuación del proyecto en VS Code

Trabaja en «Programa Examen VDA5050» con la interfaz V3 y los cambios locales existentes. Comprueba primero el estado de Git. El repositorio privado ya existe. No hagas commit ni push sin autorización.

Lee AGENTS.md, README.md, todos los documentos de docs/ y el manual local de PUDU de 18 páginas. Aplica la secuencia del profesor. Revisa requisitos, contrato técnico y plan antes del código. Después ejecuta las pruebas aisladas y registra los resultados reales en checklist y bitácora.

La cuarta iteración parte de 39d2432. Pasaron 74 pruebas en Windows (64 anteriores y 10 gráficas). Usa create_root() antes de App para conservar la gestión DPI, también en la revisión sin red descrita en README. Se midió el 125 % real en 1920 × 1080 y se probaron 100 % y 150 % dentro de Tk. Queda por contrastar el cambio entre pantallas físicas. Los archivos de Aules son docs/SpecDriven_PUDU_T300.pdf (seis páginas) y docs/PUDU_T300_interfaz_v3.png (1402 × 958). El trabajo presencial de las fases 6 y 7 sigue pendiente. Mantén separadas implementación, verificación sin red y validación física.

La quinta iteración añade «Abrir PUDU T300.bat» en la raíz. Conserva el inicio normal con intento de conexión automática. Para revisiones sin broker usa el comando de README con autoconnect=False. Se verificaron dos aperturas aisladas y cuatro fallos de preparación. Las 74 pruebas siguen pasando.

La sexta iteración añade estados hover, pressed, released y focus en los ocho botones, con transiciones Tk de 100 ms. Se conserva el comando nativo. Espacio activa una sola vez. Las 79 pruebas pasan sin broker. Se actualizaron la captura V3 y el PDF de seis páginas. El lanzador sigue intacto.

El siguiente paso es contrastar con el alumno y el profesor la configuración real de la APK y muestras anonimizadas de connection, state y visualization. Verifica identidad, topics, permisos, hora UTC, secuencias, frecuencias, batería, modos, órdenes, seguridad y posición. El broker del aula es 10.10.70.180:1883. Los datos de identidad, topics y cabeceras distribuidos son provisionales. Guarda las claves privadas fuera de Git.

Mantén el perfil en solo lectura mientras quede alguna duda. Para instantActions contrasta las pp. 8–10, en particular blockingType de drop, manufacturer, serialNumber, version, timeStamp, formato de actionId y respuesta en actionStates. No pruebes variantes con el equipo ni deduzcas ejecución de una publicación. No abras conexiones al aula ni hagas pruebas físicas desde Codex. Las maniobras son exclusivas del alumno con el profesor.

Conserva las protecciones, la confirmación humana vigente, el bloqueo de acciones inciertas y la ausencia de reenvíos y publicaciones retenidas. Mantén los cuatro módulos, la paleta y distribución V3. No añadas simulación, telemetría ficticia, mapa real, navegación ni misiones. Si cambia el contrato, sincroniza el PDF con el Markdown y revisa la captura antes de entregar.
