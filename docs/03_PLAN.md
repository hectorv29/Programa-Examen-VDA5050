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
