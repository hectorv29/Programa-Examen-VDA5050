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
