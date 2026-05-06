"""
MANEJADOR DE PRESETS DE CONFIGURACIÓN
====================================
Permite guardar y cargar configuraciones predefinidas para análisis rápido.

ESTRUCTURA DE PRESET (JSON):
{
    "nombre": "Nombre del preset",
    "u_min": 0,
    "u_max": 120,
    "area": 0.5,
    "blur": 2,
    "m_izq": 5,
    "m_der": 5,
    "m_sup": 5,
    "m_inf": 5
}

CARPETA: CODE/presets/ (se crea automáticamente si no existe)

FUNCIONES:
- guardar_preset_nuevo() - Guarda configuración actual como JSON
- actualizar_lista_presets() - Actualiza lista visible en la UI
- cargar_preset_seleccionado() - Carga preset seleccionado por usuario
- eliminar_preset_seleccionado() - Borra un preset existente
"""

import json
import os
from tkinter import messagebox, simpledialog

from utils.utils import obtener_carpeta_presets


def guardar_preset_nuevo(app):
    """
    Guarda los parámetros actuales como un preset reutilizable.

    PROCESO:
    1. Solicita nombre del preset
    2. Obtiene parámetros actuales de la UI
    3. Sanitiza nombre de archivo
    4. Guarda como JSON en carpeta presets
    5. Actualiza lista de presets en la UI

    ENTRADA: app (instancia de AplicacionBichos)
    SALIDA: None - archivo JSON guardado en disco
    """
    nombre = app.entry_nombre_preset.get().strip()
    if not nombre:
        messagebox.showwarning("Nombre vacío", "Por favor, ingresa un nombre para el preset.")
        return

    try:
        parametros = app.obtener_parametros()
        if not parametros:
            messagebox.showerror("Error", "No se pudieron obtener los parámetros actuales.\nVerifica que todos los controles estén correctamente configurados.")
            return

        u_min, u_max, area, blur, margenes, usar_adaptativo = parametros
        datos_preset = {
            "nombre": nombre,
            "u_min": u_min,
            "u_max": u_max,
            "area": area,
            "blur": blur,
            "m_izq": margenes[0],
            "m_der": margenes[1],
            "m_sup": margenes[2],
            "m_inf": margenes[3],
            "usar_adaptativo": usar_adaptativo
        }

        carpeta = obtener_carpeta_presets()
        nombre_sanitizado = nombre.replace(" ", "_").replace("/", "_").replace("\\", "_").replace(":", "_").replace("*", "_").replace("?", "_").replace("\"", "_").replace("<", "_").replace(">", "_").replace("|", "_")
        ruta_preset = os.path.join(carpeta, f"{nombre_sanitizado}.json")

        with open(ruta_preset, 'w', encoding='utf-8') as f:
            json.dump(datos_preset, f, indent=4)
        messagebox.showinfo("Éxito", f"Preset '{nombre}' guardado exitosamente.")
        app.entry_nombre_preset.delete(0, "end")
        actualizar_lista_presets(app)
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo guardar el preset.\n\nError: {str(e)}")
        print(f"Error detallado al guardar preset: {e}")
        import traceback
        traceback.print_exc()


def actualizar_lista_presets(app):
    carpeta = obtener_carpeta_presets()
    archivos = [f[:-5] for f in os.listdir(carpeta) if f.endswith('.json')]

    app.listbox_presets.configure(state="normal")
    app.listbox_presets.delete("0.0", "end")

    if not archivos:
        app.listbox_presets.insert("0.0", "No hay presets disponibles")
        # Actualizar combobox
        if hasattr(app, 'combobox_presets'):
            app.combobox_presets.configure(values=["Ningún preset disponible"])
            app.combobox_presets.set("Ningún preset disponible")
    else:
        lista_texto = "\n".join([f"• {nombre}" for nombre in sorted(archivos)])
        app.listbox_presets.insert("0.0", lista_texto)
        # Actualizar combobox
        if hasattr(app, 'combobox_presets'):
            app.combobox_presets.configure(values=sorted(archivos))
            app.combobox_presets.set("Seleccionar preset...")

    app.listbox_presets.configure(state="disabled")

    # Actualizar estado de botones
    if hasattr(app, '_actualizar_estado_botones_presets'):
        app._actualizar_estado_botones_presets()


def cargar_preset_seleccionado(app):
    carpeta = obtener_carpeta_presets()
    archivos = sorted([f[:-5] for f in os.listdir(carpeta) if f.endswith('.json')])

    if not archivos:
        messagebox.showwarning("Sin presets", "No hay presets disponibles.")
        return

    preset_seleccionado = simpledialog.askstring("Cargar Preset", f"Selecciona un preset:\n\n{chr(10).join(archivos)}")
    if not preset_seleccionado:
        return

    if preset_seleccionado not in archivos:
        app.messagebox.showerror("No encontrado", f"El preset '{preset_seleccionado}' no existe.")
        return

    ruta_preset = os.path.join(carpeta, f"{preset_seleccionado}.json")
    try:
        with open(ruta_preset, 'r', encoding='utf-8') as f:
            datos = json.load(f)

        app.slider_u_min.set(datos.get("u_min", 0))
        app.slider_u_max.set(datos.get("u_max", 255))
        app.slider_blur.set(datos.get("blur", 0))
        app.slider_m_izq.set(datos.get("m_izq", 0))
        app.slider_m_der.set(datos.get("m_der", 0))
        app.slider_m_sup.set(datos.get("m_sup", 0))
        app.slider_m_inf.set(datos.get("m_inf", 0))

        app.entry_u_min.delete(0, 'end')
        app.entry_u_min.insert(0, str(int(datos.get('u_min', 0))))
        app.entry_u_max.delete(0, 'end')
        app.entry_u_max.insert(0, str(int(datos.get('u_max', 255))))
        app.entry_blur.delete(0, 'end')
        app.entry_blur.insert(0, str(int(datos.get('blur', 0))))
        app.entry_m_izq.delete(0, 'end')
        app.entry_m_izq.insert(0, str(int(datos.get('m_izq', 0))))
        app.entry_m_der.delete(0, 'end')
        app.entry_m_der.insert(0, str(int(datos.get('m_der', 0))))
        app.entry_m_sup.delete(0, 'end')
        app.entry_m_sup.insert(0, str(int(datos.get('m_sup', 0))))
        app.entry_m_inf.delete(0, 'end')
        app.entry_m_inf.insert(0, str(int(datos.get('m_inf', 0))))
        app.entry_area.delete(0, 'end')
        app.entry_area.insert(0, str(datos.get('area', 1)))

        app.al_cambiar_parametro()
        messagebox.showinfo("Éxito", f"Preset '{preset_seleccionado}' cargado exitosamente.")
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo cargar el preset.\n\nError: {str(e)}")


def eliminar_preset_seleccionado(app):
    carpeta = obtener_carpeta_presets()
    archivos = sorted([f[:-5] for f in os.listdir(carpeta) if f.endswith('.json')])

    if not archivos:
        app.messagebox.showwarning("Sin presets", "No hay presets disponibles.")
        return

    preset_seleccionado = simpledialog.askstring("Eliminar Preset", f"Selecciona un preset para eliminar:\n\n{chr(10).join(archivos)}")
    if not preset_seleccionado:
        return

    if preset_seleccionado not in archivos:
        messagebox.showerror("No encontrado", f"El preset '{preset_seleccionado}' no existe.")
        return

    if messagebox.askyesno("Confirmar", f"¿Eliminar el preset '{preset_seleccionado}'?"):
        ruta_preset = os.path.join(carpeta, f"{preset_seleccionado}.json")
        os.remove(ruta_preset)
        messagebox.showinfo("Éxito", f"Preset '{preset_seleccionado}' eliminado.")
        actualizar_lista_presets(app)


def cargar_preset_por_nombre(app, nombre_preset):
    """
    Carga un preset específico por su nombre (para uso con combobox).

    ENTRADA:
    - app: instancia de AplicacionBichos
    - nombre_preset: str con el nombre del preset a cargar

    SALIDA: None - actualiza la UI con los parámetros del preset
    """
    carpeta = obtener_carpeta_presets()
    archivos = [f[:-5] for f in os.listdir(carpeta) if f.endswith('.json')]

    if nombre_preset not in archivos:
        messagebox.showerror("No encontrado", f"El preset '{nombre_preset}' no existe.")
        return

    ruta_preset = os.path.join(carpeta, f"{nombre_preset}.json")
    try:
        with open(ruta_preset, 'r', encoding='utf-8') as f:
            datos = json.load(f)

        app.slider_u_min.set(datos.get("u_min", 0))
        app.slider_u_max.set(datos.get("u_max", 255))
        app.slider_blur.set(datos.get("blur", 0))
        app.slider_m_izq.set(datos.get("m_izq", 0))
        app.slider_m_der.set(datos.get("m_der", 0))
        app.slider_m_sup.set(datos.get("m_sup", 0))
        app.slider_m_inf.set(datos.get("m_inf", 0))

        app.entry_u_min.delete(0, 'end')
        app.entry_u_min.insert(0, str(int(datos.get('u_min', 0))))
        app.entry_u_max.delete(0, 'end')
        app.entry_u_max.insert(0, str(int(datos.get('u_max', 255))))
        app.entry_blur.delete(0, 'end')
        app.entry_blur.insert(0, str(int(datos.get('blur', 0))))
        app.entry_m_izq.delete(0, 'end')
        app.entry_m_izq.insert(0, str(int(datos.get('m_izq', 0))))
        app.entry_m_der.delete(0, 'end')
        app.entry_m_der.insert(0, str(int(datos.get('m_der', 0))))
        app.entry_m_sup.delete(0, 'end')
        app.entry_m_sup.insert(0, str(int(datos.get('m_sup', 0))))
        app.entry_m_inf.delete(0, 'end')
        app.entry_m_inf.insert(0, str(int(datos.get('m_inf', 0))))
        app.entry_area.delete(0, 'end')
        app.entry_area.insert(0, str(datos.get('area', 1)))

        app.al_cambiar_parametro()
        messagebox.showinfo("Éxito", f"Preset '{nombre_preset}' cargado exitosamente.")
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo cargar el preset.\n\nError: {str(e)}")
