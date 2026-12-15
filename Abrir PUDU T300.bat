@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || (
    echo No se puede acceder a la carpeta del proyecto PUDU T300.
    pause
    exit /b 1
)

set "PYW=.venv\Scripts\pythonw.exe"
if not exist "main.py" (
    echo Falta main.py. Coloca este BAT en la carpeta principal del proyecto.
    goto error
)
if not exist "config.ini" (
    echo Falta config.ini. Recupera la configuracion base del proyecto.
    goto error
)
if not exist ".venv\pyvenv.cfg" goto entorno
if not exist "%PYW%" goto entorno

rem Importar los modulos no abre la ventana ni inicia MQTT.
start "" /wait "%PYW%" -B -c "import tkinter, main; from paho.mqtt.client import CallbackAPIVersion; CallbackAPIVersion.VERSION2"
if errorlevel 1 (
    echo No se pudo iniciar Python o cargar los modulos del programa.
    echo Comprueba Tkinter, paho-mqtt y los archivos del proyecto.
    echo Consulta el apartado de preparacion en README.md.
    goto error
)

start "" "%PYW%" -B "main.py"
if errorlevel 1 (
    echo No se pudo abrir main.py con pythonw.exe. Revisa el entorno .venv.
    goto error
)
popd
exit /b 0

:entorno
echo Falta el entorno .venv o su pythonw.exe. Consulta README.md para prepararlo.
:error
popd
pause
exit /b 1
