"""
FUNCIONES UTILITARIAS
====================
Funciones de apoyo reutilizables en toda la aplicación.
"""

import os
import subprocess
import sys
from tkinter import messagebox


def get_base_dir():
    """
    Obtiene el directorio base de la aplicación.
    En el ejecutable empaquetado, usa sys._MEIPASS.
    En desarrollo, usa el directorio del proyecto.
    """
    if hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    else:
        return os.path.dirname(os.path.dirname(os.path.dirname(__file__)))


def formatear_tiempo(segundos):
    """
    Convierte segundos a formato legible HH:MM:SS.
    
    ENTRADA: segundos (int o float)
    SALIDA: String en formato "HH:MM:SS" o "MM:SS"
    
    EJEMPLO:
    - formatear_tiempo(125) → "02:05"
    - formatear_tiempo(3665) → "1:01:05"
    """
    if segundos is None or segundos < 0:
        return "--:--"
    hours = int(segundos) // 3600
    minutes = (int(segundos) % 3600) // 60
    secs = int(segundos) % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def abrir_manual(nombre_pdf):
    ruta_pdf = os.path.join(get_base_dir(), "INFO - MAN", nombre_pdf)

    if not os.path.exists(ruta_pdf):
        messagebox.showwarning("Manual no encontrado", f"No se encontró el archivo: {nombre_pdf}\n\nAsegúrate de que esté en la carpeta 'INFO - MAN'.")
        return

    try:
        if os.name == 'nt':
            os.startfile(ruta_pdf)
        else:
            subprocess.Popen(['xdg-open', ruta_pdf])
    except Exception as e:
        messagebox.showerror("Error al abrir PDF", f"No se pudo abrir el manual.\n\nError: {str(e)}")


def obtener_carpeta_presets():
    if hasattr(sys, '_MEIPASS'):
        # En el ejecutable, usar directorio de usuario para presets editables
        carpeta = os.path.join(os.path.expanduser("~"), "BUGFINDER", "presets")
    else:
        carpeta = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "presets")
    if not os.path.exists(carpeta):
        os.makedirs(carpeta, exist_ok=True)
    return carpeta


def obtener_carpeta_destino_procesada(carpeta_origen, carpeta_destino):
    if not carpeta_destino:
        return None

    if carpeta_origen:
        nombre_entrada = os.path.basename(os.path.normpath(carpeta_origen))
    else:
        nombre_entrada = "sin_origen"

    carpeta_proc = os.path.join(carpeta_destino, f"{nombre_entrada}-procesada")
    os.makedirs(carpeta_proc, exist_ok=True)
    return carpeta_proc
