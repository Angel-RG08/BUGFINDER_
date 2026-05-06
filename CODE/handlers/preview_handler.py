"""
MANEJADOR DE VISTA PREVIA DE IMÁGENES
====================================
Gestiona la visualización interactiva de imágenes antes del procesamiento.

FUNCIONES:
- cargar_imagenes_preview() - Carga todas las imágenes de la carpeta origen
- mostrar_imagen_actual() - Muestra la imagen actual con parámetros actuales
- imagen_anterior() - Navega a imagen previa
- imagen_siguiente() - Navega a próxima imagen
- actualizar_vista_previa() - Recalcula imagen con parámetros actuales

VENTAJAS:
- Ver en tiempo real el resultado con parámetros modificados
- Ajustar configuración para cada imagen
- Identificar imágenes problemáticas antes de procesar
"""

import os
import cv2
from tkinter import messagebox
from PIL import Image, ImageTk
import procesador_imagenes as procesador


def cargar_imagenes_preview(app):
    """
    Carga todas las imágenes de la carpeta origen para preview.
    
    PROCESO:
    1. Verifica que carpeta origen esté seleccionada
    2. Lista y ordena todas las imágenes (png, jpg, jpeg, tif)
    3. Inicializa índice en 0
    4. Habilita/deshabilita botones según cantidad
    5. Muestra primera imagen
    
    ENTRADA: app (instancia de AplicacionBichos)
    SALIDA: None - actualiza app.archivos_preview
    """
    if not app.carpeta_origen:
        messagebox.showwarning("Carpeta no seleccionada", "Por favor, selecciona primero la carpeta de imágenes usando el botón 'Carpeta Imágenes'.")
        return

    todos_archivos = [f for f in os.listdir(app.carpeta_origen) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.tif'))]
    app.archivos_preview = sorted(todos_archivos)

    if not app.archivos_preview:
        app.entry_indice_img.configure(state="normal")
        app.entry_indice_img.delete(0, "end")
        app.entry_indice_img.insert(0, "0")
        app.entry_indice_img.configure(state="disabled")
        app.lbl_total_imgs.configure(text="/ 0")
        messagebox.showinfo("Sin imágenes", "No se encontraron imágenes válidas (PNG, JPG, JPEG, TIF) en la carpeta seleccionada.")
        return

    app.indice_preview = 0
    app.btn_prev.configure(state="disabled", fg_color=app.color_inactivo, hover_color=app.color_inactivo, text_color="white")
    app.btn_next.configure(state="normal" if len(app.archivos_preview) > 1 else "disabled", 
                          fg_color=app.color_principal if len(app.archivos_preview) > 1 else app.color_inactivo,
                          hover_color=app.hover_principal if len(app.archivos_preview) > 1 else app.color_inactivo, text_color="white")
    app.entry_indice_img.configure(state="normal")
    app.entry_indice_img.delete(0, "end")
    app.entry_indice_img.insert(0, "1")
    app.entry_indice_img.configure(state="normal")
    app.lbl_total_imgs.configure(text=f"/ {len(app.archivos_preview)}")

    mostrar_imagen_actual(app)


def mostrar_imagen_actual(app):
    """
    Procesa y muestra la imagen actual en el canvas.
    
    LÓGICA:
    1. Obtiene nombre de archivo actual
    2. Carga imagen del disco a caché BGR
    3. Determina parámetros: excepciones JSON o generales
    4. Procesa imagen con parámetros
    5. Dibuja en canvas y resetea vista (zoom/paneo)
    6. Marca si hay excepción activa
    
    IMPORTANTE: La imagen se carga en caché para actualizaciones rápidas
    
    ENTRADA: app (instancia de AplicacionBichos)
    SALIDA: None - actualiza UI y caché interno
    """
    if not app.archivos_preview:
        return

    nombre_archivo = app.archivos_preview[app.indice_preview]
    app.ruta_imagen_preview = os.path.join(app.carpeta_origen, nombre_archivo)
    app.img_cache_bgr = cv2.imread(app.ruta_imagen_preview)

    app.entry_indice_img.configure(state="normal")
    app.entry_indice_img.delete(0, "end")
    app.entry_indice_img.insert(0, str(app.indice_preview + 1))
    app.lbl_total_imgs.configure(text=f"/ {len(app.archivos_preview)}")
    app.entry_indice_img.configure(state="normal")
    app.label_nombre_img.configure(text=f"Archivo: {nombre_archivo}")

    if app.img_cache_bgr is None:
        return

    if nombre_archivo in app.config_especificas:
        app.label_nombre_img.configure(text=f"Archivo: {nombre_archivo} (¡USANDO EXCEPCIÓN!)", text_color="orange")
        u_min, u_max, area, blur, margenes = app.config_especificas[nombre_archivo]
        usar_adaptativo = False  # excepciones no usan adaptativo por ahora
    else:
        app.label_nombre_img.configure(text=f"Archivo: {nombre_archivo}", text_color="white")
        parametros = app.obtener_parametros()
        if not parametros:
            u_min, u_max, area, blur, margenes, usar_adaptativo = 0, 180, 0.0, 3, (0, 0, 0, 0), False
        else:
            u_min, u_max, area, blur, margenes, usar_adaptativo = parametros

    imagen_cv2, datos, _ = procesador.analizar_imagen(app.img_cache_bgr, u_min, u_max, area, blur, margenes, usar_adaptativo)
    if imagen_cv2 is not None:
        app.img_procesada_bgr = imagen_cv2
        app.label_info_preview.configure(text="")
        app.after(50, app.resetear_vista)


def imagen_anterior(app):
    if app.indice_preview > 0:
        app.indice_preview -= 1
        mostrar_imagen_actual(app)
        # Actualizar estado de botones
        app.btn_prev.configure(state="disabled" if app.indice_preview == 0 else "normal",
                              fg_color=app.color_inactivo if app.indice_preview == 0 else app.color_principal,
                              hover_color=app.color_inactivo if app.indice_preview == 0 else app.hover_principal, text_color="white")
        app.btn_next.configure(state="normal", fg_color=app.color_principal, hover_color=app.hover_principal, text_color="white")


def imagen_siguiente(app):
    if app.indice_preview < len(app.archivos_preview) - 1:
        app.indice_preview += 1
        mostrar_imagen_actual(app)
        # Actualizar estado de botones
        app.btn_next.configure(state="disabled" if app.indice_preview == len(app.archivos_preview) - 1 else "normal",
                              fg_color=app.color_inactivo if app.indice_preview == len(app.archivos_preview) - 1 else app.color_principal,
                              hover_color=app.color_inactivo if app.indice_preview == len(app.archivos_preview) - 1 else app.hover_principal, text_color="white")
        app.btn_prev.configure(state="normal", fg_color=app.color_principal, hover_color=app.hover_principal, text_color="white")


def actualizar_vista_previa(app):
    if app.img_cache_bgr is None:
        return

    nombre_archivo = app.archivos_preview[app.indice_preview]
    if nombre_archivo in app.config_especificas:
        u_min, u_max, area, blur, margenes = app.config_especificas[nombre_archivo]
        usar_adaptativo = False
    else:
        parametros = app.obtener_parametros()
        if not parametros:
            return
        u_min, u_max, area, blur, margenes, usar_adaptativo = parametros

    imagen_cv2, datos, _ = procesador.analizar_imagen(app.img_cache_bgr, u_min, u_max, area, blur, margenes, usar_adaptativo)
    if imagen_cv2 is not None:
        app.img_procesada_bgr = imagen_cv2
        app.redibujar_canvas()
        app.label_info_preview.configure(text="")
