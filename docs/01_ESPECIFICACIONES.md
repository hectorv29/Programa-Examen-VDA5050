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
| R07 | Elevación | Flecha arriba que solicita `pick` y comprueba el resultado por `actionId`. |
| R08 | Descenso | Flecha abajo que solicita `drop` y comprueba el resultado por `actionId`. |
| R09 | Vista | Cuadrícula 2D y proyección 3D con modelo esquemático del T300. |
| R10 | Robustez | UI sin bloqueo por red, reconexión, datos caducados y errores visibles; ninguna acción automática. |
| R11 | Aviso de bloqueo | Explicar en ámbar por qué se impide cada intento, sin publicar en MANUAL ni con protecciones incumplidas. |
| R12 | Cancelación | Añadir «⏹ Cancelar orden» al panel de ejecución. Solicitar cancelOrder solo para una orden activa compatible y con permiso humano. |
| R13 | Resultado de cancelación | Diferenciar solicitud, espera, rechazo, incertidumbre y cancelación acreditada por el robot. |
| R14 | Nitidez en Windows | Dibujar la V3 a la resolución de la pantalla, sin ampliar una imagen de la ventana ni cambiar el escalado del sistema. |
| R15 | Adaptación y entrega | Mantener textos, controles y diagnóstico visibles en ventana y maximizada. Entregar la captura nativa sin pérdidas en PNG y PDF. |
| R16 | Arranque desde el Explorador | Abrir el main.py local con doble clic en «Abrir PUDU T300.bat», sin VS Code ni consola permanente. Usar el entorno del proyecto y explicar los fallos de preparación. |
| R17 | Respuesta de los botones | Distinguir reposo, paso del cursor, pulsación, liberación, foco de teclado y bloqueo en los ocho botones de la V3. Conservar la vista seleccionada y los avisos. |
| R18 | Telemetría real verificada | No declarar operativo el enlace al robot hasta recibir mensajes vigentes de la identidad confirmada por los topics autorizados. Mantener el perfil de escritura bloqueado mientras falten destino o formato confirmados por el profesor. |
| R19 | Escritura pendiente de validación | Preparar el perfil privado solo con datos comprobados. Mantener `write_confirmed=false` hasta que el profesor valide topic, cabecera y formato completo. |
| R20 | Seguridad PUDU/VDA | No interpretar `eStop=MANUAL` como una señal normal ni anular su bloqueo sin una fuente fiable del estado físico. Explicar la discordancia entre el reporte normal indicado por el profesor y el significado VDA de reconocimiento manual pendiente. |

## Condiciones de aceptación tras la auditoría del 15/12/2026

- R01–R02. Distinguir conexión MQTT, permisos por topic y presencia del equipo asignado. Cada recuperación exige un ONLINE vigente y telemetría posterior.
- R03–R06. Mostrar solo datos reales y vigentes. Indicar actividad desconocida ante estados incompletos. Comparar la batería reportada con la escala configurada en la APK y verificar la orientación del mapa.
- R07–R08. Arrancar en solo lectura con la configuración distribuida. Exigir perfil y destinatario confirmados en privado, estado completo, robot automático e inmóvil, sin pausa, carga eléctrica, tareas ni errores activos, seguridad confirmada y permiso humano vigente. No repetir acciones ni deducir ejecución de la publicación.
- R09–R10. Conservar la V3. Una pérdida de señal, datos contradictorios o una cola atrasada no deben autorizar el control. Identificar fallos de conexión y mantener bloqueado un resultado incierto.
- R11. Al intentar interactuar en MANUAL, mostrar «Orden no enviada.» y «El robot se encuentra en modo manual. Cambia a modo automático para ejecutar órdenes.». Diferenciar la pérdida de MQTT, la del robot, telemetría, tareas, carga, perfil y seguridad.
- R12–R13. El botón rojo oscuro con texto blanco se atenúa cuando no está disponible. Conservar las condiciones de plataforma. Cancelar se refiere a la tarea actual del T300, sin iniciar rutas, interrumpir acciones instantáneas de plataforma ni sustituir la parada física.
- R19–R20. Mostrar por separado el modo operativo y la señal eStop. Si el T300 informa AUTOMATIC y eStop=MANUAL, explicar que VDA interpreta MANUAL como reconocimiento pendiente, la seguridad no se puede confirmar y las acciones siguen bloqueadas hasta validar el significado PUDU.
- Implementación, prueba local y validación física se registran por separado en 04_CHECKLIST.md. Las maniobras solo se validan en aula con el profesor.

## Interfaz V3

```text
┌───────────────────────────────────────────────────────────┐
│ PUDU / T300    CONTROL VDA5050        Broker   [Conectar]  │
├──────────────┬──────────────┬──────────────┬───────────────┤
│ MQTT         │ Robot        │ Batería      │ Modo          │
├──────────────┴──────────────┴──────────────┴───────────────┤
│ Posición en el mapa    [Centrar] [2D] [3D]│ Orden actual │
│                                            │ ⏹ Cancelar  │
│                                            ├─────────────┤
│        Cuadrícula + representación T300    │ ↑ Elevar    │
│        Posición real, sin plano inventado  │ ↓ Descender │
│                                            │ Acción      │
│                                            ├─────────────┤
│ X / Y / θ · Mapa · antigüedad              │ Diagnóstico │
└────────────────────────────────────────────┴─────────────┘
```

Paleta: fondo `#111318`, paneles `#1B1E25`, acento azul `#3466D6`; verde para conexión confirmada, ámbar para espera/bloqueo. En V3, elevar es verde y descender rojo, con tonos atenuados durante el bloqueo. Se conserva la distribución y la tipografía Segoe UI. Ventana principal única y adaptación a portátiles. Referencia visual: [PUDU T300 con elevación](https://www.pudurobotics.com/es/products/pudut300) (sección de producto y fotos del modelo). Dimensiones del fabricante 835 × 500 × 1350 mm; la versión WTIDL1 declara elevación de 60 mm. El modelo visual incluye base rectangular, plataforma, mástil y cabezal. Es una representación aproximada, no un CAD ni un cálculo de colisiones.

R14–R15. Se toma como referencia la V3 de 1120 × 735 a 96 DPI, con mínimo de 910 × 710 sujeto al área útil. Comprobar 1920 × 1080 al 100 %, 125 % y 150 %, distinguiendo la escala real de las pruebas de dimensiones. Conservar Segoe UI, la distribución, los avisos integrados y los colores de los mandos. La captura de Aules debe mostrar el perfil provisional desconectado en solo lectura. La validación presencial de R01–R13 sigue abierta.

R17. Mantener el color de cada función, su posición y sus dimensiones. La respuesta debe ser inmediata al pulsar y suave al entrar y salir. Los mandos bloqueados deben quedar atenuados y solo explicar el motivo. El efecto visual no acredita recepción ni ejecución por el robot.

## Inicio desde Windows

R16. El lanzador debe funcionar en carpetas con espacios y localizar los archivos junto al propio BAT, incluso tras trasladar la carpeta. Requiere un entorno virtual operativo en el destino. Debe conservar el arranque High DPI y las protecciones de la V3. Si falta el programa, el entorno o una dependencia, debe informar del problema sin instalar software ni elevar permisos.

## Fuera de alcance en esta entrega

- Importación y calibración del mapa físico del aula (falta el archivo de mapa).
- Movimiento entre puntos, nodos y aristas; órdenes de navegación.
- Misiones de carga y descarga combinadas con desplazamiento, cambio de mapa y carga de batería.
- Control directo de velocidad, desbloqueo de motores o sustitución del sistema de seguridad.

La cuadrícula de coordenadas inicial facilita la posterior integración del mapa sin añadir una simulación.

## Fuentes y restricciones

- Enunciado del profesor transmitido por el alumno.
- Manual suministrado: `VDA5050 Instruction Manual.pdf`, páginas 2, 4–5, 8–10, 12–18.
- Página oficial del PUDU T300: referencia de forma y dimensiones.
- La configuración del robot real y su comportamiento deben confirmarse en el aula.
- El 15/12/2026, con autorización del profesor, una escucha MQTT temporal `#` identificó la identidad `T300/001` y los topics reales `VDA/V2.0.0/T300/001/robot/{connection,state,visualization}`. La aplicación recibió telemetría real en solo lectura. El estado informa `operatingMode=AUTOMATIC` y `eStop=MANUAL`; se conserva el bloqueo de maniobras. El destino y formato de escritura siguen sin confirmar.
