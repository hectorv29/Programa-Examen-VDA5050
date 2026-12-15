# 04 · Checklist de desarrollo y pruebas

## Implementación

- [x] Especificaciones del problema y diseño de pantalla.
- [x] Documento spec-driven y plan.
- [x] Broker 10.10.70.180:1883 configurable.
- [x] Topics e identidad configurables.
- [x] Cliente MQTT y reconexión programados (integración pendiente).
- [x] Indicadores independientes MQTT/robot.
- [x] Lectura batería, modo, orden, seguridad y pose.
- [x] Flechas para `pick` y `drop` con confirmación.
- [x] Seguimiento de `actionId`; timeout y ausencia de reenvío automático.
- [x] Cuadrícula 2D/3D, zoom, centrado y orientación.
- [x] UI oscura y diagnóstico.
- [x] Revisión visual v2: grafito, azul, estados diferenciados, cabecera sin referencias académicas y comprobación de vistas en pantalla virtual.
- [x] Revisión visual v3: elevar en verde y descender en rojo; tonos atenuados cuando el control está bloqueado.
- [x] Pruebas unitarias locales (10/10) y compilación Python.
- [x] Apertura de UI desconectada y cambio 2D/3D sin hardware.
- [ ] Instalar dependencia Paho en el portátil de clase.
- [ ] Inicializar Git en carpeta del alumno y crear repositorio privado en GitHub.

## Validación física en el aula (no realizada)

| Prueba | Resultado esperado | Resultado real |
|---|---|---|
| TCP 1883 | Puerto accesible desde red aula | Pendiente |
| MQTT | CONNACK y SUBACK correctos | Pendiente |
| Robot | Heartbeat ONLINE de identidad correcta | Pendiente |
| Lectura | % batería y modo coinciden con pantalla PUDU | Pendiente |
| Orden | Estado real y actividad coinciden | Pendiente |
| Coordenadas | X/Y/theta coinciden con telemetría; vista 2D/3D consistente | Pendiente |
| Manual | Flechas bloqueadas | Pendiente |
| Automático seguro | Flechas disponibles solo sin maniobra/tarea/carga y con seguridad reportada | Pendiente |
| Elevar | Un pick, subida física y resultado confirmado | Pendiente |
| Descender | Un drop, bajada física y resultado confirmado | Pendiente |
| Conexión perdida | Bloqueo, sin reenvío; datos no vigentes no se muestran como actuales | Pendiente |
| Reconexión | Se recupera lectura; no se ordena nada por sí solo | Pendiente |

No provocar condiciones de peligro para probar bloqueos. Verificar los casos peligrosos con las pruebas unitarias y con procedimientos autorizados por el profesor. El control de seguridad real corresponde al robot.

## Extras aplazados

- [ ] Recibir plano/mapa físico.
- [ ] Calibrar coordenadas del plano.
- [ ] Definir puntos y navegación.
- [ ] Misiones de carga y descarga con movimiento.
