# Programa Examen VDA5050 · PUDU T300

Aplicación de escritorio para controlar la plataforma elevadora y consultar el estado de **un PUDU T300 real**, mediante el broker MQTT del aula `10.10.70.180:1883`. No contiene modo simulación ni publica órdenes de desplazamiento.

## Inicio rápido (Windows / VS Code)

1. Extrae los archivos dentro de tu carpeta `Programa Examen VDA5050`. Conserva el manual original `VDA5050 Instruction Manual.pdf` en la raíz (también se incluye en el ZIP para uso local; no lo subas a un repositorio público sin permiso).
2. Abre esa carpeta en VS Code. Se recomienda Python 3.11 o 3.12 con Tkinter (incluido normalmente en el instalador oficial de Windows).
3. En una terminal PowerShell situada en la carpeta, ejecuta:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

No hace falta activar el entorno ni modificar la política de ejecución de PowerShell. Si `py` no existe, prueba `python` en la primera instrucción. Para comprobar Tkinter: `py -m tkinter`.

4. Conecta el portátil a la red del aula, verifica que el robot tiene abierta la APK VDA5050 y que ambos usan el mismo broker. El programa inicia la conexión automáticamente; también tiene un botón para desconectar y conectar.

## Primera conexión

El programa usa `config.ini`. El broker y puerto son los indicados por el profesor. La identidad y topics iniciales proceden del ejemplo del manual, **no son valores verificados del robot del aula**:

| Campo | Valor inicial |
|---|---|
| Broker | 10.10.70.180:1883 |
| Fabricante / serie | T300 / 001 |
| Lectura | robot/state, robot/connection, robot/visualization |
| Escritura | robot/instantActions |
| Cabecera de escritura | v1, timeStamp (perfil del ejemplo de la p. 10) |

Si la configuración real es distinta, crea `config.local.ini` con solo las secciones y claves que necesites sobrescribir, por ejemplo `[robot]` y `serial_number = ...` en líneas separadas. Si requiere usuario/contraseña, introduce esos datos en `[mqtt]` del fichero local, nunca en Git. No se presupone que los topics utilicen el prefijo estándar `interfaceName/majorVersion/manufacturer/serialNumber` ni que no lo utilicen: comprueba el `config.ini` del equipo, MQTT Explorer (solo lectura) o la documentación del profesor. Si aparecen mensajes de identidad distinta, ajusta el archivo únicamente al robot asignado. El programa no busca ni envía comandos a otros robots automáticamente.

Diagnóstico opcional en PowerShell (solo comprueba accesibilidad TCP, no credenciales ni estado del robot):

```powershell
Test-NetConnection 10.10.70.180 -Port 1883
```

Si el broker se conecta y no llega el estado del robot, revisa identidad, topics, red y APK. El manual presenta `timeStamp`/`v1` para comandos y `timestamp`/`1.0.23` para respuestas. Se mantiene la forma del ejemplo PUDU para escritura y la identidad configurada; si el profesor confirma otro perfil de escritura, cambia `command_version`, `timestamp_field` y, únicamente si es necesario, `empty_command_identity` en el fichero local. No se prueban variantes enviando acciones reales repetidas.

## Uso

- Indicadores MQTT y robot separados. Solo se confirma robot online tras recibir un `connectionState=ONLINE` reciente de la identidad configurada, no por el simple acceso al broker.
- Batería, modo, orden, último nodo, altura reportada, seguridad y errores llegan de `state`. Los valores no disponibles se muestran como —.
- Cuadrícula de coordenadas X/Y (metros) y orientación theta (grados en pantalla). La pose se obtiene de `visualization` o `state`, utilizando la última recepción válida. Cambia 2D/3D, amplía con la rueda, arrastra para desplazar y pulsa Centrar para seguir al robot. No hay plano físico todavía, ni paredes o trayectorias inventadas. La geometría del robot es esquemática; la altura gráfica de la plataforma no se anima porque el manual no define las unidades de `forkHeight`.
- Flechas de plataforma: `pick` eleva hasta la posición superior y `drop` desciende a la posición de reposo. Ambas acciones se publican en `instantActions`, con confirmación humana y seguimiento por `actionId`. Un envío MQTT no equivale a una ejecución confirmada.
- Si se pierde la conexión o vence el plazo de confirmación, no se reenvía nada automáticamente. Una acción incierta bloquea las siguientes hasta recibir un estado terminal o hasta que el operador compruebe físicamente el resultado y el estado reciente permita continuar.

### Prueba física supervisada

Antes de la prueba, confirma con el profesor que el topic de escritura está reservado a este robot, que la zona está despejada, que no hay carga inestable y que se tiene acceso a la parada de emergencia física. No reinicies la aplicación con una acción sin confirmar: el seguimiento de acciones se mantiene solo durante la sesión. Si se cerró inesperadamente, comprueba físicamente el estado antes de enviar otra acción. El programa no sustituye a los sistemas de seguridad del fabricante ni es un controlador de seguridad certificado. No hay parada de emergencia software.

El software exige estado automático, robot inmóvil, sin órdenes/acciones pendientes, sin carga eléctrica, sin parada de emergencia ni campo de seguridad ocupado; bloquea si faltan datos necesarios o se pierde conexión. Son condiciones conservadoras del cliente, no una garantía de seguridad física. Si se bloquea, revisa el estado real y el firmware, no elimines las comprobaciones para forzar la maniobra.

## Pruebas y documentación del profesor

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

- `docs/01_ESPECIFICACIONES.md`: problema, alcance, ideas visuales y requisitos.
- `docs/02_SPEC_DRIVEN.md`: contrato técnico y criterios de aceptación.
- `docs/03_PLAN.md`: plan de desarrollo.
- `docs/04_CHECKLIST.md`: estado de cada requisito y pruebas del aula.
- `docs/05_BITACORA.md`: registro del trabajo realmente realizado.
- `AGENTS.md`: instrucciones para Codex / Antigravity.
- `PROMPT_CONTINUACION.md`: prompt listo para continuar desde el estado actual.

## Git / GitHub

En VS Code, abre Control de código fuente > Inicializar repositorio (si no existe ya). Crea el primer commit con los archivos del proyecto, luego Publicar en GitHub como repositorio **privado**. Alternativa por terminal:

```powershell
git init
git add .
git commit -m "Primera version del examen VDA5050"
```

Si ya tienes un repositorio, no hace falta volver a inicializarlo. No se ha creado un repositorio remoto ni se ha subido el manual. `.gitignore` excluye el manual PDF y la configuración local. No publiques credenciales ni información del aula.

## Estado de validación

Pruebas unitarias locales y apertura de la interfaz verificadas en entorno Linux con pantalla virtual. Instalación de Paho y conexión al broker real no verificadas en este entorno. Se necesita realizar la checklist de aula antes de dar el programa por validado.
