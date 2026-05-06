"""
MANEJADOR DE EXCEPCIONES (CONFIGURACIONES ESPECIALES POR IMAGEN)
=============================================================
Permite aplicar parámetros especiales a imágenes específicas durante el procesamiento.

ESTRUCTURA DE EXCEPCIÓN (JSON):
{
    "archivo_objetivo": "nombre_exacto.jpg",
    "u_min": 0,
    "u_max": 150,
    "area": 1.0,
    "blur": 3,
    "m_izq": 5,
    "m_der": 5,
    "m_sup": 5,
    "m_inf": 5
}

CASOS DE USO:
- Imágenes con iluminación diferente
- Insectos más grandes/pequeños
- Imágenes con ruido específico

FUNCIONES:
- cargar_jsons_excepciones() - Carga archivos JSON de excepciones
- actualizar_texto_excepciones() - Actualiza lista visual en UI
"""

import json
from tkinter import filedialog, messagebox
import os


def actualizar_texto_excepciones(app):
    """
    Actualiza la lista visual de excepciones cargadas en la UI.
    
    ENTRADA: app (instancia de AplicacionBichos)
    SALIDA: None - actualiza textbox en pestaña Excepciones
    """
    app.textbox_excepciones.configure(state="normal")
    app.textbox_excepciones.delete("0.0", "end")
    if not app.config_especificas:
        app.textbox_excepciones.insert("0.0", "Crea excepciones manualmente seleccionando imágenes.\n")
    else:
        for img in app.config_especificas.keys():
            app.textbox_excepciones.insert("end", f"✓ {img}\n")
    app.textbox_excepciones.configure(state="disabled")


def cargar_jsons_excepciones(app):
    archivos = filedialog.askopenfilenames(filetypes=[("Archivos JSON", "*.json")])
    if not archivos:
        return

    cargados = 0
    for arch in archivos:
        try:
            with open(arch, 'r', encoding='utf-8') as f:
                datos = json.load(f)
                nombre_img = datos.get("archivo_objetivo")
                if nombre_img:
                    tupla_params = (
                        datos.get("u_min", 0),
                        datos.get("u_max", 120),
                        datos.get("area", 0.5),
                        datos.get("blur", 2),
                        (
                            datos.get("m_izq", 5),
                            datos.get("m_der", 5),
                            datos.get("m_sup", 5),
                            datos.get("m_inf", 5),
                        ),
                    )
                    app.config_especificas[nombre_img] = tupla_params
                    cargados += 1
        except Exception as e:
            print(f"Error cargando {arch}: {e}")

    actualizar_texto_excepciones(app)
    messagebox.showinfo("Excepciones", f"Se cargaron {cargados} excepciones correctamente.")
    
    # Actualizar estado de botones
    if hasattr(app, '_actualizar_estado_botones_excepciones'):
        app._actualizar_estado_botones_excepciones()


def guardar_excepcion_json(nombre_archivo, u_min, u_max, area, blur, margenes):
    """
    Guarda una excepción como archivo JSON en la carpeta de excepciones.

    ENTRADA:
    - nombre_archivo: str con el nombre de la imagen (ej: imagen.jpg)
    - u_min, u_max: int parámetros de umbral
    - area: float área mínima
    - blur: int valor de blur
    - margenes: tuple (m_izq, m_der, m_sup, m_inf)

    SALIDA: None - archivo JSON guardado en disco
    """
    # Crear carpeta de excepciones si no existe
    carpeta_excepciones = os.path.join(os.path.dirname(os.path.dirname(__file__)), "excepciones")
    os.makedirs(carpeta_excepciones, exist_ok=True)

    # Crear nombre de archivo JSON - sanitizar para evitar caracteres inválidos
    nombre_exc = nombre_archivo.replace(" ", "_").replace("/", "_").replace("\\", "_").replace(":", "_")
    nombre_exc = f"excepcion_{nombre_exc}.json"
    ruta_exc = os.path.join(carpeta_excepciones, nombre_exc)

    # Preparar datos
    datos_exc = {
        "archivo_objetivo": nombre_archivo,
        "u_min": int(u_min),
        "u_max": int(u_max),
        "area": float(area),
        "blur": int(blur),
        "m_izq": int(margenes[0]),
        "m_der": int(margenes[1]),
        "m_sup": int(margenes[2]),
        "m_inf": int(margenes[3])
    }

    # Guardar JSON
    with open(ruta_exc, 'w', encoding='utf-8') as f:
        json.dump(datos_exc, f, indent=4)
