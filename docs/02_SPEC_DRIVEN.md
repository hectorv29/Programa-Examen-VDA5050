# 02 · Especificación técnica (spec-driven)

## Arquitectura mínima

`main.py` (Tkinter, presentación) → `protocol.py` (estado y validaciones) → `mqtt_link.py` (Paho, MQTT TCP). `map_view.py` dibuja una cuadrícula y un modelo orientado. La comunicación se ejecuta en el hilo de Paho; los callbacks colocan eventos en una cola, consumida cada 200 ms por Tkinter. Los tests del modelo son independientes de la red.

## Diseño de interfaz y alcance

Una pantalla en modo oscuro (grafito y azul), con tarjetas de conexión MQTT, conexión del robot, batería y modo de operación. Vista de posición 2D/3D y coordenadas X/Y/θ; panel lateral de órdenes, plataforma y diagnóstico. El botón de elevar es verde y el de descender rojo, con flechas y texto; los colores se atenúan cuando están bloqueados. El motivo del bloqueo se indica debajo. El rojo de descenso identifica la acción, no una parada de emergencia.

La cuadrícula muestra únicamente coordenadas reales recibidas; no representa paredes ni obstáculos hasta importar el mapa. No hay simulación, navegación entre puntos ni misiones de carga y descarga en esta entrega. Estado de validación: interfaz y pruebas unitarias locales; comunicación y maniobras con el robot físico pendientes de comprobación en el aula.

## Contrato de comunicación

La configuración de p. 2 del manual propone `robot/state`, `robot/visualization`, `robot/connection`, `robot/instantActions` y valores de identidad `T300`, `001`. El manual deja estos campos configurables. El broker del aula es 10.10.70.180, puerto TCP 1883, y sustituye el host del ejemplo. Se aceptan solo mensajes de la identidad y topic configurados. Client ID único, sesión limpia, reconexión con espera creciente, MQTT 3.1.1 TCP sin TLS por el enunciado; únicamente red de laboratorio.

| Topic | Dirección | Campos principales |
|---|---|---|
| state | robot → interfaz | batteryState.batteryCharge, charging; operatingMode; orderId; driving; paused; nodeStates; edgeStates; actionStates; lastNodeId; forkState.forkHeight; errors; safetyState; agvPosition |
| visualization | robot → interfaz | agvPosition.x, y, theta, positionInitialized, mapId |
| connection | robot → interfaz | connectionState (ONLINE, OFFLINE, CONNECTIONBROKEN) |
| instantActions | interfaz → robot | acciones `pick` y `drop` exclusivamente |

`state` se reporta típicamente cada 30 s y en cambios, según p. 12. La p. 2 da 10 s para visualization/connection mientras p. 17 indica 30 s como predeterminado. Se elige 75 s para caducidad inicial configurable y 90 s para resultado de acción; verificar periodos del equipo. No se considera `ONLINE` retenido ni estado/pose retenidos como telemetría reciente. Los tiempos se miden por recepción monotónica local, no por reloj del robot. El cliente no garantiza que un mensaje no retenido no esté retrasado por el emisor o la red.

### Acciones de elevación

Según p. 10, `pick` eleva y `drop` baja. Ambas se envían con `blockingType: HARD`, `actionParameters: []`, `actions` como lista. Ejemplo de forma (no es un mensaje listo para enviar manualmente):

```json
{
  "headerId": 0,
  "timeStamp": "<UTC ISO-8601 generado al enviar>",
  "version": "v1",
  "manufacturer": "T300",
  "serialNumber": "001",
  "actions": [{
    "actionType": "pick",
    "actionId": "<identificador único generado>",
    "actionDescription": "Lift",
    "blockingType": "HARD",
    "actionParameters": []
  }]
}
```

El ejemplo del manual usa cabecera con identidad vacía y `timeStamp`/`v1`, mientras sus mensajes de lectura emplean `timestamp`/`1.0.23`. La aplicación conserva el perfil de escritura y añade identidad configurada de manera predeterminada; puede adaptarse mediante configuración tras confirmar el perfil del equipo. No se realizan envíos de prueba al robot desde entornos de desarrollo.

QoS 0 y retain=false para no retransmitir una acción física automáticamente al reconectar. No se considera entrega garantizada; se observa el `actionId` en `state.actionStates`. `FINISHED` y `FAILED` se muestran según el robot. No se deduce el éxito por altura, tiempos ni confirmación de publicación. Acción incierta bloquea el control hasta resolución. No se publica automáticamente al arrancar, al conectar o al cerrar.

## Criterios de aceptación

| ID | Criterio |
|---|---|
| A01 | Sin broker/robot: no hay datos inventados; ambas flechas deshabilitadas. |
| A02 | Broker y robot son indicadores independientes. ONLINE fresco y de identidad exacta habilita la lectura cuando llega state. |
| A03 | Batería y modo coinciden con el robot; en carga se informa. |
| A04 | Orden y actividad reflejan campos de state, no solo el orderId, que puede persistir. |
| A05 | Pose inicializada, finita y reciente se muestra en 2D y 3D; theta se convierte de rad a grados. |
| A06 | Con datos de seguridad completos y permiso del operador, una pulsación confirmada de cada flecha produce un solo comando en el topic correcto. |
| A07 | Se confirma el resultado por el actionId correspondiente; no se confunde con otro. |
| A08 | No se permite actuar en manual, movimiento, carga, pausa, E-stop, campo ocupado, tareas pendientes o datos incompletos/antiguos. |
| A09 | En desconexión o timeout se bloquean las flechas y no hay reenvío automático. |
| A10 | La aplicación se abre sin mapa real y permite cambio de vista sin generar órdenes. |
| A11 | En clase, las pruebas físicas se ejecutan con profesor, equipo inmóvil y área libre; registrar resultado en bitácora. |

## Futuro: mapa real

Cuando se aporte el mapa, determinar formato, unidades, origen, resolución, orientación y correspondencia con mapId. No asumir que píxeles equivalen a metros. Después añadir nodos identificados y rutas de `order` en una fase separada, con sus propias pruebas y autorización.
