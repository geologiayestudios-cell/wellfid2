@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.14 -m venv .venv || py -3.12 -m venv .venv
  if errorlevel 1 goto python
)
if not exist .venv\instalado (
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 goto fallo
  echo OK >.venv\instalado
)
.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.headless false
if errorlevel 1 goto fallo
exit /b 0
:python
echo Instala Python 3.14 o 3.12 de 64 bits con el lanzador py desde https://www.python.org/downloads/windows/
pause
exit /b 1
:fallo
echo Revisa el mensaje anterior y la conexion a internet. Vuelve a ejecutar el archivo.
pause
exit /b 1
