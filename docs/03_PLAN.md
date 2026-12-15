# 03 · Plan de programación

1. **Definir alcance**: traducir enunciado a requisitos R01–R10, delimitar extras y recopilar referencias del manual.
2. **Definir contrato**: topics, identidad, campos de lectura, payload de acciones, caducidad y protección del control.
3. **Preparar proyecto**: configuración, dependencias, separación en cuatro módulos, exclusiones de Git.
4. **Implementar telemetría**: callbacks MQTT, cola de eventos, lectura de estado, heartbeat y pose, reconexión.
5. **Implementar plataforma**: `pick`/`drop`, confirmación humana, bloqueo de acciones simultáneas y seguimiento por actionId.
6. **Implementar interfaz**: paneles oscuros, indicadores, coordenadas, diagnóstico, vistas 2D/3D y modelo esquemático.
7. **Verificar sin hardware**: pruebas unitarias, compilación y apertura de UI desconectada. No crear un modo de simulación para la aplicación.
8. **Versionar**: primer commit y publicación privada desde VS Code por parte del alumno.
9. **Validar en aula**: confirmar configuración, instalar Paho, probar lectura, seguridad y acciones bajo supervisión, registrar resultados y corregir incompatibilidades del firmware.
10. **Extras (otra fase)**: importar mapa real; después movimiento entre puntos y misiones si se solicitan.

No avanzar a navegación hasta completar las pruebas de la plataforma y contar con el mapa del aula.
