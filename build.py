#!/usr/bin/env python
"""
SCRIPT DE CONSTRUCCIÓN - BUGFINDER
==================================
Genera un ejecutable (.exe) de la aplicación usando PyInstaller.

INSTRUCCIONES:
- Ejecutar: python build.py
- Requiere: PyInstaller instalado (pip install pyinstaller)
- Salida: dist/main.exe

NOTAS:
- Incluye carpetas de datos: presets, DOCUMENTACION, INFO - MAN
- Modo: onefile (ejecutable único)
"""

import os
import sys
import subprocess

def main():
    # Verificar que estamos en el directorio raíz
    if not os.path.exists('CODE/main.py'):
        print("ERROR: Ejecutar desde el directorio raíz del proyecto.")
        sys.exit(1)

    # Instalar PyInstaller si no está
    try:
        import PyInstaller
    except ImportError:
        print("Instalando PyInstaller...")
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'pyinstaller==6.10.0'])

    # Comando PyInstaller
    cmd = [
        'pyinstaller',
        '--onefile',  # Ejecutable único
        '--windowed',  # Sin consola (para apps GUI)
        '--name', 'BUGFINDER',
        '--distpath', '.',  # Generar en el directorio actual (raíz)
        '--workpath', 'build',  # Carpeta temporal para build
        '--add-data', 'presets;presets',
        '--add-data', 'DOCUMENTACION;DOCUMENTACION',
        '--add-data', 'INFO - MAN;INFO - MAN',
        'CODE/main.py'
    ]

    print("Generando ejecutable...")
    subprocess.check_call(cmd)

    print("¡Ejecutable actualizado: BUGFINDER.exe en la raíz del proyecto!")
    print("Para actualizar: Ejecutar python build.py nuevamente después de cambios.")

if __name__ == "__main__":
    main()