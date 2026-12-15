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

## Pendiente antes de entregar como validado

- Ejecutar en Windows/VS Code, instalar Paho y confirmar conexión y topics reales con el profesor.
- Contrastar perfil de escritura (version, timeStamp/timestamp, fabricante/serie), frecuencia de mensajes, estados de seguridad y respuesta por actionId.
- Probar elevación y descenso físicamente, sin carga y en zona segura, bajo supervisión del profesor.
- Crear el repositorio Git/GitHub del alumno y actualizar esta bitácora con las pruebas efectivamente realizadas.
- Cuando exista el mapa, añadirlo en otra fase.

## Plantilla para nuevas entradas

`Fecha | Cambio real | Archivos modificados | Pruebas realizadas y resultados | Pendientes`.

No marcar como validada una función que solo esté implementada ni una prueba que no se haya ejecutado.
