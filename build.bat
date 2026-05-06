@echo off
REM SCRIPT DE CONSTRUCCIÓN - BUGFINDER (Windows)
REM ============================================
REM Genera un ejecutable (.exe) de la aplicación.

echo Generando ejecutable de BUGFINDER...
python build.py
echo.
echo ¡Listo! El ejecutable actualizado está en BUGFINDER.exe (en la raíz)
pause