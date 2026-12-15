# Programa Examen VDA5050 · PUDU T300

Aplicación de escritorio para supervisar un PUDU T300 y solicitar la elevación, el descenso o la cancelación de la orden en curso desde la interfaz V3. El proyecto distribuido funciona **en solo lectura**. La comunicación con el equipo y las maniobras están pendientes de validación en el aula.

## Abrir con doble clic en Windows

Con el entorno preparado, abre la carpeta del proyecto en el Explorador y haz doble clic en **[Abrir PUDU T300.bat](Abrir%20PUDU%20T300.bat)**. La consola puede aparecer unos instantes durante las comprobaciones y se cierra al lanzar la ventana. No hace falta abrir VS Code, activar el entorno ni usar permisos de administrador.

El BAT abre el `main.py` guardado en esa carpeta mediante `.venv\Scripts\pythonw.exe`. No descarga cambios de GitHub. Si mueves el proyecto, conserva el BAT junto a `main.py` y comprueba que el entorno siga funcionando. Si deja de funcionar o cambias de equipo, prepara de nuevo `.venv` en la nueva ubicación.

**El inicio normal intenta conectar con el broker del aula.** Para revisar la interfaz sin red, usa el comando de «Comprobación local sin broker» que aparece más abajo.

## Entrega en Aules

- [Especificación técnica](docs/SpecDriven_PUDU_T300.pdf)
- [Captura real de la interfaz V3 en Windows](docs/PUDU_T300_interfaz_v3.png)

La captura muestra el programa desconectado, sin telemetría y con los botones bloqueados. El PDF de seis páginas incluye el PNG nativo de 1402 × 958 píxeles, los criterios A01–A26 y el estado de las pruebas.

### Nitidez en Windows

El arranque configura Per-Monitor V2 antes de crear la ventana, cuando Windows lo permite. Se mantiene la escala del escritorio. Tk convierte los puntos de Segoe UI y la aplicación ajusta las dimensiones de referencia y el Canvas a los DPI de inicio. En la pantalla de 1920 × 1080 al 125 % el área cliente inicial es de 1400 × 919 píxeles. Al cambiar de monitor o de escala, vuelve a abrir la aplicación para recalcular la geometría. El cambio entre pantallas de distintos DPI durante una sesión queda pendiente de prueba.

## Preparación en Windows

El entorno comprobado usa Python 3.15.0, Tk 9.0 y Paho MQTT 2.2.0. Si todavía no hay entorno virtual, usa Python 3.11 o superior con Tkinter y ejecuta en PowerShell desde la carpeta del proyecto lo siguiente.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si falta `main.py` o `config.ini`, recupera el archivo del proyecto. Si falta Paho, usa el segundo comando. Si falla Tkinter, revisa el componente Tcl/Tk de tu instalación de Python. El BAT espera una tecla en caso de error y no instala nada.

### Comprobación local sin broker

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Las 80 pruebas (65 de protocolo, 10 de presentación y 5 de botones) se ejecutan sin abrir sockets. Los cinco últimos casos crean una ventana local y ejercitan los botones nativos sin iniciar MQTT ni usar la configuración privada.

Para revisar la ventana desconectada, el siguiente arranque omite la conexión automática. Deja sin pulsar «Conectar MQTT» durante la revisión.

```powershell
.\.venv\Scripts\python.exe -B -c "from main import App, Config, create_root; root=create_root(); app=App(root, Config.load(use_local=False), autoconnect=False); root.mainloop()"
```

### Inicio normal en el aula

El arranque normal intenta conectar automáticamente con el broker. Antes de abrirlo, confirma con el profesor la red del aula, la APK VDA5050 y la configuración del T300 asignado.

```powershell
.\.venv\Scripts\python.exe main.py
```

## Perfil de comunicación

La escucha temporal `#` autorizada por el profesor identificó el prefijo real `VDA/V2.0.0/T300/001/robot/`. La configuración privada e ignorada por Git sobrescribe los topics de lectura y anota `instantActions` como destino candidato. El robot informa `operatingMode=AUTOMATIC` y `eStop=MANUAL`. Según VDA 5050, `MANUAL` requiere reconocimiento de la parada en el vehículo; el profesor indica que el T300 reporta ese valor normalmente. La interfaz identifica la seguridad como no confirmada y conserva el bloqueo hasta que PUDU confirme una señal fiable del estado físico.

| Parámetro | Configuración distribuida | Evidencia |
|---|---|---|
| Broker | `10.10.70.180:1883` por TCP | Indicado por el profesor |
| Fabricante y serie | `T300` y `001` | Ejemplo de la p. 2 |
| Lectura real observada | `VDA/V2.0.0/T300/001/robot/connection`, `/state`, `/visualization` | Escucha autorizada del T300 asignado; sobrescrita localmente |
| Escritura esperada | `VDA/V2.0.0/T300/001/robot/instantActions` | Candidata; destino y ACL por confirmar. `write_confirmed=false` |
| Caducidad de conexión, estado y posición | 75 s cada una | Límites locales configurables |
| Resultado de una acción | 90 s | Límite local configurable |

El fichero de la aplicación y el de la APK tienen estructuras distintas. Contrasta los datos del robot y traslada las claves necesarias a `config.local.ini` en la raíz. Para lectura basta con sobrescribir las claves que cambien. Si hay credenciales, guárdalas únicamente en la sección `[mqtt]` del archivo privado. El cliente usa MQTT 3.1.1 TCP sin TLS en la red del aula.

Para diagnosticar una falta de telemetría, comprueba por orden la aceptación del broker, las tres suscripciones, la identidad exacta y la llegada de un ONLINE reciente seguido de state. Revisa la hora UTC del PC y de la APK. Se descartan mensajes caducados y los adelantados más de 5 s. Tras perder la señal se necesitan un nuevo ONLINE y datos posteriores. Si la cola se satura, el cliente se desconecta y requiere reconexión manual.

## Plataforma y condiciones de escritura

La confirmación del perfil corresponde al alumno y al profesor. Primero deben verificar por documentación o registros fiables que el topic es exclusivo del robot y que el firmware acepta el formato. No probar variantes enviando acciones. Si queda alguna duda, mantener la escritura desactivada.

Para habilitar el perfil ya verificado, el archivo **privado** debe declarar expresamente todas las claves de esta tabla y la confirmación `write_confirmed` en `[robot]`. El programa solo acepta la escritura cuando esta confirmación es verdadera. Una marca aislada provoca un error de configuración.

| Sección privada | Claves que se deben contrastar |
|---|---|
| `[mqtt]` | `host`, `port` |
| `[topics]` | `connection`, `state`, `visualization`, `instantActions` |
| `[robot]` | `manufacturer`, `serial_number`, `command_version`, `timestamp_field`, `empty_command_identity`, `drop_blocking`, `action_id_format` |

Las órdenes de ejemplo usan `timeStamp`, `version=v1` y `actionId` numérico; las cabeceras manufacturer/serialNumber aparecen vacías pese a la identidad configurada en la APK. `pick` y `cancelOrder` llevan `blockingType=HARD`; el ejemplo de `drop` por instantActions lo omite. Los tres usan `actionParameters=[]`. El serializador actual usa UUID hexadecimal, identidad T300/001 y `blockingType=HARD` para drop. Falta comparar un mensaje de los programas del aula antes de completar el perfil. Véase [el contrato técnico](docs/02_SPEC_DRIVEN.md).

- Las flechas exigen datos vigentes, batería válida, modo automático, inmovilidad, ausencia de pausa, carga eléctrica, tareas y avisos, parada de emergencia inactiva y campo libre.
- La autorización humana dura hasta 15 s. Un nuevo state, una desconexión o una cola pendiente pueden cancelar el envío. El operador debe revisar la situación antes de volver a decidir.
- Paho puede aceptar una publicación sin que el robot la ejecute. Se busca el mismo `actionId` en `actionStates` hasta recibir `FINISHED` o `FAILED`. No se retienen ni se reenvían acciones.
- Un resultado incierto mantiene el bloqueo hasta recibir la respuesta terminal o realizar una revisión física explícita con telemetría válida. **El seguimiento solo dura la sesión.** Si la aplicación se cierra, hay que comprobar físicamente el resultado antes de otra maniobra.
- Las pruebas físicas corresponden al alumno con el profesor, sin carga, con el robot inmóvil, la zona despejada y acceso a la parada física. La aplicación no sustituye los sistemas de seguridad del fabricante.

## Avisos y cancelación de órdenes

Al pulsar un control atenuado se muestra el motivo durante seis segundos en el panel central. El aviso en MANUAL es **Orden no enviada.** El robot se encuentra en modo manual. Cambia a modo automático para ejecutar órdenes. Los tres controles están protegidos en la interfaz, el modelo y la publicación MQTT. Un cambio de modo durante el diálogo invalida la confirmación.

**⏹ Cancelar orden** solicita la cancelación de la tarea actual. No es una parada de emergencia. El manual PUDU (pp. 5, 8–9) muestra `cancelOrder` en `instantActions`, con descripción `TaskAction`, `HARD` y lista de parámetros vacía. La orden se identifica en el diálogo, pero el ejemplo del fabricante no incluye un parámetro orderId para fijar el destino. Un cambio que aún no haya llegado al cliente podría afectar a qué orden está activa. Antes de confirmar el perfil privado, verifica con el profesor que el firmware y la tarea admiten esta operación.

- Se exige AUTOMATIC, perfil de escritura confirmado, telemetría y seguridad válidas, sin carga eléctrica, errores, acciones no terminales ni otras solicitudes pendientes.
- El cliente requiere un orderId no vacío y movimiento o nodos/aristas pendientes con identificador. Se admite una tarea pausada con recorrido pendiente. El identificador de una orden terminada por sí solo no permite cancelar.
- El diagnóstico distingue el envío aceptado por Paho de la espera de respuesta. «Orden cancelada.» exige FINISHED del actionId de cancelación y cese de actividad compatible. FAILED de ese ID indica rechazo. Los avisos 90017 y 90019 por sí solos no confirman ningún resultado.
- Un corte o un plazo vencido dejan el resultado incierto. No se repite la solicitud. Una revisión física solo deja constancia de la revisión. El programa no intenta interrumpir pick ni drop.

## Uso y documentación

La pantalla separa broker y robot. Muestra batería, modo, orden, último nodo, acciones, seguridad y altura bruta. Las vistas 2D y 3D comparten la última posición inicializada y vigente, con X/Y en metros y orientación en grados. La rueda cambia el zoom, el arrastre desplaza la vista y «Centrar» recupera el seguimiento. Quedan fuera el mapa real, la navegación y las misiones.

El desarrollo sigue [requisitos](docs/01_ESPECIFICACIONES.md), [contrato](docs/02_SPEC_DRIVEN.md), [plan](docs/03_PLAN.md), implementación, pruebas, [checklist](docs/04_CHECKLIST.md) y [bitácora](docs/05_BITACORA.md). El repositorio de GitHub ya es privado. Conservar fuera de Git el manual local, la configuración privada y cualquier captura de telemetría sensible.
