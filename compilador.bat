@echo off
title Convertidor Python a EXE con Icono
color 0A

echo ==========================================
echo   CONVERTIDOR PYTHON A EXE CON ICONO
echo ==========================================
echo.

:: Preguntar archivo Python
set /p archivo=Escribe el nombre del archivo .py (ej: mi_app.py):

if not exist "%archivo%" (
echo.
echo ❌ ERROR: El archivo no existe.
pause
exit
)

:: Preguntar icono
echo.
set /p icono=Escribe el nombre del icono .ico (ej: icono.ico):

if not exist "%icono%" (
echo.
echo ⚠️ No se encontro el icono. Se generara sin icono...
set icono_param=
) else (
set icono_param=--icon="%icono%"
)

echo.
echo 🔧 Creando entorno virtual...
python -m venv venv

echo.
echo 🔄 Activando entorno virtual...
call venv\Scripts\activate

echo.
echo 📦 Actualizando pip...
python -m pip install --upgrade pip

echo.
echo 📦 Instalando librerias necesarias...
pip install pyinstaller openpyxl

echo.
echo 🚀 Generando EXE...
pyinstaller --onefile --windowed %icono_param% "%archivo%"

echo.
echo ==========================================
echo ✅ PROCESO FINALIZADO
echo ==========================================
echo.

echo 📁 Tu EXE esta en la carpeta: dist
pause
start dist
