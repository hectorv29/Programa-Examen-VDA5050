# 01 · Especificaciones del problema

**Proyecto:** Programa Examen VDA5050  
**Equipo:** PUDU T300 con elevación  
**Fecha inicial:** 15/12/2026  
**Broker del aula:** 10.10.70.180 · TCP 1883

## Objetivo

Desarrollar una interfaz de escritorio en Python que permita supervisar y actuar sobre el PUDU T300 real mediante MQTT y la adaptación VDA5050 del fabricante. Debe ser fácil de demostrar en clase, legible y estable, sin depender de un simulador.

## Alcance obligatorio

| ID | Requisito | Resultado esperado |
|---|---|---|
| R01 | Conexión MQTT | Mostrar por separado el estado del broker. |
| R02 | Conexión PUDU | Indicar presencia y pérdida de heartbeat del robot. |
| R03 | Batería | Mostrar porcentaje recibido y si está cargando. |
| R04 | Modo | Mostrar MANUAL o AUTOMATIC y otros modos si llegan. |
| R05 | Ejecución | Mostrar orden, último nodo, actividad y estado de acciones. |
| R06 | Coordenadas | Mostrar X, Y y theta reales; no mostrar pose no inicializada como válida. |
| R07 | Elevación | Flecha arriba que ejecuta la acción `pick`. |
| R08 | Descenso | Flecha abajo que ejecuta la acción `drop`. |
| R09 | Vista | Cuadrícula 2D y proyección 3D con modelo esquemático del T300. |
| R10 | Robustez | UI sin bloqueo por red, reconexión, datos caducados y errores visibles; ninguna acción automática. |

## Ideas de interfaz

```text
┌───────────────────────────────────────────────────────────┐
│ PUDU / T300    CONTROL VDA5050        Broker   [Conectar]  │
├──────────────┬──────────────┬──────────────┬───────────────┤
│ MQTT         │ Robot        │ Batería      │ Modo          │
├──────────────┴──────────────┴──────────────┴───────────────┤
│ Posición en el mapa    [Centrar] [2D] [3D]│ Orden actual │
│                                            ├─────────────┤
│        Cuadrícula + representación T300    │ ↑ Elevar    │
│        Posición real, sin plano inventado  │ ↓ Descender │
│                                            │ Acción      │
│                                            ├─────────────┤
│ X / Y / θ · Mapa · antigüedad              │ Diagnóstico │
└────────────────────────────────────────────┴─────────────┘
```

Paleta: fondo `#0C1421`, paneles `#162337`, acento azul `#316EA8`; verde para conexión confirmada, ámbar para espera/bloqueo. Tipografía Segoe UI. Ventana principal única y adaptación a portátiles. Referencia visual: [PUDU T300 con elevación](https://www.pudurobotics.com/es/products/pudut300) (sección de producto y fotos del modelo). Dimensiones del fabricante 835 × 500 × 1350 mm; la versión WTIDL1 declara elevación de 60 mm. El modelo visual incluye base rectangular, plataforma, mástil y cabezal. Es una representación aproximada, no un CAD ni un cálculo de colisiones.

## Fuera de alcance en esta entrega

- Importación y calibración del mapa físico del aula (falta el archivo de mapa).
- Movimiento entre puntos, nodos y aristas; órdenes de navegación.
- Misiones de carga y descarga combinadas con desplazamiento, cambio de mapa y carga de batería.
- Control directo de velocidad, desbloqueo de motores o sustitución del sistema de seguridad.

La cuadrícula de coordenadas inicial facilita la posterior integración del mapa sin añadir una simulación.

## Fuentes y restricciones

- Enunciado del profesor transmitido por el alumno.
- Manual suministrado: `VDA5050 Instruction Manual.pdf`, páginas 2, 4–5, 10, 12–18.
- Página oficial del PUDU T300: referencia de forma y dimensiones.
- La configuración del robot real y su comportamiento deben confirmarse en el aula.
