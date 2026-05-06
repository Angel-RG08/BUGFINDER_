"""
PUNTO DE ENTRADA - BUGFINDER
===========================
Script principal que inicia la aplicación.

INSTRUCCIONES:
- Ejecutar: python main.py
- Requiere: app.py en el mismo directorio
- Dependencias: customtkinter, opencv-python, Pillow
"""

from app import AplicacionBichos

if __name__ == "__main__":
    app = AplicacionBichos()
    app.mainloop()
