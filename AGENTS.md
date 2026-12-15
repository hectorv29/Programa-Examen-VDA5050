# Instrucciones del proyecto para Codex / Antigravity

Lee README.md y todos los documentos de docs/ antes de modificar código. Revisa el manual PDF local de PUDU (18 páginas) como fuente primaria. Sigue el enfoque spec-driven: requisitos → contrato técnico → plan → implementación → pruebas → checklist y bitácora.

- Robot PUDU T300 real, broker 10.10.70.180:1883. Python/Tkinter/Paho. No simulador en la aplicación, ni valores de ejemplo mostrados como reales.
- Prioridad: lectura de batería, modo, órdenes, coordenadas, conexión MQTT/robot y escritura de elevación/descenso mediante instantActions pick/drop. Cuadrícula 2D/3D; mapa real y navegación quedan fuera de alcance hasta petición explícita.
- Comprueba el config.ini del robot si el alumno lo proporciona; no inventes identidad, credenciales, topic o versión. No envíes comandos físicos para probar hipótesis de protocolo. No amplíes alcance por iniciativa propia.
- No elimines protecciones de control: telemetría reciente, modo automático, inmóvil, sin tareas activas, seguridad confirmada y confirmación humana. Ningún reenvío automático ni publicación retenida. No declares que publicar implica ejecutar.
- No realices pruebas físicas desde Codex/Antigravity. Las pruebas unitarias no deben acceder al broker del aula. Las pruebas de hardware las hace el alumno con el profesor.
- Cambios pequeños, comentarios en español, sin dependencias innecesarias. Ejecuta las pruebas y anota resultados reales en docs/04_CHECKLIST.md y docs/05_BITACORA.md. Actualiza el plan si cambia el alcance.
- No subas el manual, datos del aula sensibles ni credenciales a un repositorio público. Conserva configuración privada fuera de Git.
