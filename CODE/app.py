import os
import cv2
import time
import json
import csv
import subprocess
import sys

import customtkinter as ctk
from tkinter import filedialog, messagebox, simpledialog
from PIL import Image, ImageTk

# Añadir el directorio actual al path para imports locales
sys.path.append(os.path.dirname(__file__))

import procesador_imagenes as procesador
from utils.utils import formatear_tiempo, abrir_manual
from handlers.exceptions_handler import actualizar_texto_excepciones
from handlers.presets_handler import (guardar_preset_nuevo, actualizar_lista_presets,
                                      cargar_preset_seleccionado, eliminar_preset_seleccionado,
                                      cargar_preset_por_nombre)
from handlers.preview_handler import (cargar_imagenes_preview, mostrar_imagen_actual,
                                     imagen_anterior, imagen_siguiente, actualizar_vista_previa)
from handlers.batch_handler import (iniciar_procesamiento, procesar_siguiente,
                                    generar_archivo_maestro, alternar_pausa, detener_procesamiento,
                                    finalizar_proceso)


class AplicacionBichos(ctk.CTk):
    """
    APLICACIÓN PRINCIPAL - BUGFINDER
    ================================
    
    Interfaz gráfica para analizar imágenes de insectos automáticamente.
    
    CARACTERÍSTICAS PRINCIPALES:
    - Configuración interactiva de parámetros de análisis
    - Vista previa de imágenes con zoom y paneo
    - Procesamiento por lotes de múltiples imágenes
    - Sistema de presets para guardar configuraciones
    - Gestión de excepciones por imagen
    - Generación de reportes CSV con datos de insectos
    
    ESTRUCTURA DE LA INTERFAZ:
    - Panel izquierdo: Controles de configuración (4 pestañas)
    - Panel derecho: Vista previa de imágenes y progreso
    - Panel inferior: Botones de control principal
    
    FLUJO DE TRABAJO:
    1. Seleccionar carpeta de origen y destino
    2. Ajustar parámetros en la pestaña "General"
    3. (Opcional) Cargar presets o configuraciones especiales
    4. Vista previa para ajuste fino
    5. Iniciar procesamiento por lotes
    6. Revisar resultados en carpeta destino
    """
    
    def __init__(self):
        super().__init__()
        self.title("BUGFINDER - ANALIZADOR de INSECTOS")
        self.geometry("1300x850")

        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        self.procesador = procesador

        self.carpeta_origen = ""
        self.carpeta_destino = ""
        
        self.archivos_preview = []
        self.indice_preview = 0
        self.ruta_imagen_preview = None
        self.timer_actualizacion = None
        self.img_cache_bgr = None
        self.img_procesada_bgr = None
        self.tk_img = None

        self.zoom = 1.0
        self.pan_x = 0
        self.pan_y = 0
        self.drag_start_x = 0
        self.drag_start_y = 0

        self.archivos_a_procesar = []
        self.indice_actual = 0
        self.pausado = False
        self.detenido = False
        self.id_bicho_global = 1

        self.tiempo_inicio = None
        self.tiempo_imagen_inicio = None
        self.tiempos_procesamiento = []

        self.config_especificas = {}
        self.archivo_exc_seleccionado = None

        self.color_principal = "#1e40af"
        self.hover_principal = "#3b82f6"
        self.color_seleccion = "#15803d"
        self.hover_seleccion = "#22c55e"
        self.color_inactivo = "#6b7280"

        self.mostrar_archivo = True
        self.mostrar_id_bicho = True
        self.mostrar_area = True
        self.mostrar_diametro_feret = True
        self.mostrar_perimetro = False
        self.mostrar_densidad_integrada = False
        self.mostrar_carpeta_binaria = False
        self.usar_umbral_adaptativo = False
        
        # Almacenar márgenes para dibujar líneas de recorte en canvas
        self.margenes_actuales = (0, 0, 0, 0)  # (izq, der, sup, inf)

        self.frame_izq = ctk.CTkFrame(self, width=450, fg_color="#1f1f1f")
        self.frame_izq.pack_propagate(False)
        
        self.btn_procesar = None
        self.btn_pausa = None
        self.btn_stop = None

        self._build_ui()
        self.restaurar_por_defecto()

    def _build_ui(self):
        """
        Construye la interfaz gráfica completa de la aplicación.
        
        Estructura:
        - Panel izquierdo: Controles y configuración
        - Panel derecho: Vista previa y progreso
        - Pestañas: General, Presets, Resultados, Excepciones
        """
        self.frame_izq.pack(side="left", fill="y", padx=10, pady=10)
        self.frame_izq.pack_propagate(False)

        self.label_titulo = ctk.CTkLabel(self.frame_izq, text="Configuración", font=("Segoe UI", 18, "bold"))
        self.label_titulo.pack(pady=10)

        self.btn_origen = ctk.CTkButton(self.frame_izq, text="Carpeta Imágenes", command=self.seleccionar_origen,
                                        fg_color=self.color_principal, hover_color=self.hover_principal, text_color="white")
        self.btn_origen.pack(pady=5)

        self.btn_destino = ctk.CTkButton(self.frame_izq, text="Carpeta Resultados", command=self.seleccionar_destino,
                                         fg_color=self.color_principal, hover_color=self.hover_principal, text_color="white")
        self.btn_destino.pack(pady=5)

        self.tabview = ctk.CTkTabview(self.frame_izq)
        self.tabview.pack(expand=True, fill="both", padx=5, pady=10)

        self.tab_general = self.tabview.add("General")
        self.tab_presets = self.tabview.add("Presets")
        self.tab_resultados = self.tabview.add("Resultados")
        self.tab_excepciones = self.tabview.add("Excepciones")

        self.scroll_general = ctk.CTkScrollableFrame(self.tab_general, fg_color="transparent")
        self.scroll_general.pack(expand=True, fill="both", padx=5, pady=5)

        self._build_tab_general()
        self._build_tab_presets()
        self._build_tab_resultados()
        self._build_tab_excepciones()

        self.frame_procesar = ctk.CTkFrame(self.frame_izq, fg_color="#1f1f1f")

        self._build_panel_procesar()
        self._build_panel_derecho()

    def _build_tab_general(self):
        """
        Construye la pestaña "General" con los parámetros principales de análisis.
        
        PARÁMETROS CONTROLABLES:
        - Intensidad B&C (threshold): Rango 0-255 (defecto: 0-120)
        - Suavizado/Ruido: Nivel de filtro Gaussiano 0-15 (defecto: 2)
        - Área Mínima: Umbral de tamaño mínimo en mm² (defecto: 0.5)
        - Recorte de Bordes: Márgenes izq/der/sup/inf en % (defecto: 15%)
        
        Los cambios en estos valores actualizan automáticamente la vista previa.
        """

        self.label_umbral = ctk.CTkLabel(self.scroll_general, text="Intensidad B&C (Min - Max):",
                                          font=("Segoe UI", 12, "bold"))
        self.label_umbral.pack(pady=(10, 0))

        self.frame_u_min = ctk.CTkFrame(self.scroll_general, fg_color="transparent")
        self.frame_u_min.pack(fill="x", padx=10, pady=5)
        self.lbl_val_u_min = ctk.CTkLabel(self.frame_u_min, text="Mínimo:", text_color="white")
        self.lbl_val_u_min.pack(side="left")
        self.entry_u_min = ctk.CTkEntry(self.frame_u_min, width=70, height=32, justify="center")
        self.entry_u_min.pack(side="right")
        self.entry_u_min.bind("<KeyRelease>", self.al_escribir_u_min)
        self.slider_u_min = ctk.CTkSlider(self.scroll_general, from_=0, to=255, command=self.al_mover_slider_u_min)
        self.slider_u_min.pack(pady=5, padx=10, fill="x")

        self.frame_u_max = ctk.CTkFrame(self.scroll_general, fg_color="transparent")
        self.frame_u_max.pack(fill="x", padx=10, pady=5)
        self.lbl_val_u_max = ctk.CTkLabel(self.frame_u_max, text="Máximo:", text_color="white")
        self.lbl_val_u_max.pack(side="left")
        self.entry_u_max = ctk.CTkEntry(self.frame_u_max, width=70, height=32, justify="center")
        self.entry_u_max.pack(side="right")
        self.entry_u_max.bind("<KeyRelease>", self.al_escribir_u_max)
        self.slider_u_max = ctk.CTkSlider(self.scroll_general, from_=0, to=255, command=self.al_mover_slider_u_max)
        self.slider_u_max.pack(pady=5, padx=10, fill="x")

        self.lbl_val_blur = ctk.CTkLabel(self.scroll_general, text="Suavizado / Ruido: 2", font=("Segoe UI", 12, "bold"))
        self.lbl_val_blur.pack(pady=(15, 5))

        frame_blur = ctk.CTkFrame(self.scroll_general, fg_color="transparent")
        frame_blur.pack(fill="x", padx=10, pady=5)

        self.slider_blur = ctk.CTkSlider(frame_blur, from_=0, to=15, number_of_steps=15, command=self.al_mover_slider_blur)
        self.slider_blur.set(2)
        self.slider_blur.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.entry_blur = ctk.CTkEntry(frame_blur, width=70, height=32, justify="center")
        self.entry_blur.pack(side="right")
        self.entry_blur.insert(0, "2")
        self.entry_blur.bind("<KeyRelease>", self.al_escribir_blur)

        self.var_umbral_adaptativo = ctk.StringVar(value="off")
        self.check_umbral_adaptativo = ctk.CTkCheckBox(self.scroll_general,
                                                       text="Usar umbral adaptativo",
                                                       variable=self.var_umbral_adaptativo,
                                                       command=self.al_cambiar_parametro,
                                                       text_color="white")
        self.check_umbral_adaptativo.pack(anchor="w", pady=(10, 5), padx=10)

        self.label_area = ctk.CTkLabel(self.scroll_general, text="Área Mínima (mm2):", font=("Segoe UI", 12, "bold"))
        self.label_area.pack(pady=(15, 5))
        self.entry_area = ctk.CTkEntry(self.scroll_general, height=32, justify="center")
        self.entry_area.pack(pady=5, padx=10, fill="x")
        self.entry_area.bind("<KeyRelease>", self.al_cambiar_parametro)

        self.label_poligono = ctk.CTkLabel(self.scroll_general, text="Recorte de Bordes (%)", font=("Segoe UI", 12, "bold"))
        self.label_poligono.pack(pady=(15, 0))

        self._build_margen_control("Sup", 15, 0)
        self._build_margen_control("Inf", 15, 1)
        self._build_margen_control("Izq", 15, 2)
        self._build_margen_control("Der", 15, 3)

        self.btn_restaurar = ctk.CTkButton(self.scroll_general, text="Valores por Defecto", 
                                           command=self.restaurar_por_defecto, fg_color=self.color_principal, hover_color=self.hover_principal, text_color="white")
        self.btn_restaurar.pack(pady=5)

        self.btn_manual_general = ctk.CTkButton(self.scroll_general, text="📖 INFO - General", command=self.abrir_manual_general,
                                                fg_color=self.color_principal, hover_color=self.hover_principal, text_color="white")
        self.btn_manual_general.pack(pady=10, padx=10, fill="x")

    def _build_margen_control(self, pos, value, index):
        frame = ctk.CTkFrame(self.scroll_general, fg_color="transparent")
        frame.pack(fill="x", padx=10, pady=5)

        label = ctk.CTkLabel(frame, text=f"Margen { 'Superior' if pos=='Sup' else 'Inferior' if pos=='Inf' else 'Izquierdo' if pos=='Izq' else 'Derecho' }: 0%", text_color="white")
        label.pack(side="left")

        entry = ctk.CTkEntry(frame, width=70, height=32, justify="center")
        entry.pack(side="right")
        entry.insert(0, str(value))

        slider = ctk.CTkSlider(self.scroll_general, from_=0, to=50, command=getattr(self, f"al_mover_slider_m_{pos.lower()}"))
        slider.pack(pady=5, padx=10, fill="x")
        slider.set(value)

        entry.bind("<KeyRelease>", getattr(self, f"al_escribir_m_{pos.lower()}"))

        setattr(self, f"lbl_val_m_{pos.lower()}", label)
        setattr(self, f"entry_m_{pos.lower()}", entry)
        setattr(self, f"slider_m_{pos.lower()}", slider)

    def _build_tab_resultados(self):
        self.label_res_info = ctk.CTkLabel(self.tab_resultados, text="Selecciona qué columnas incluir en los resultados:",
                                           font=("Segoe UI", 12, "bold"))
        self.label_res_info.pack(pady=10, padx=10)

        frame_checkboxes = ctk.CTkFrame(self.tab_resultados, fg_color="transparent")
        frame_checkboxes.pack(fill="x", padx=10, pady=5)

        self.var_formato = ctk.StringVar(value="csv")
        frame_formato = ctk.CTkFrame(self.tab_resultados, fg_color="transparent")
        frame_formato.pack(fill="x", padx=10, pady=(0, 10))

        lbl_formato = ctk.CTkLabel(frame_formato, text="Formato resultado:", font=("Segoe UI", 12), text_color="white")
        lbl_formato.pack(side="left", padx=(0, 8))

        self.radio_csv = ctk.CTkRadioButton(frame_formato, text="CSV", variable=self.var_formato, value="csv")
        self.radio_csv.pack(side="left", padx=5)
        self.radio_xls = ctk.CTkRadioButton(frame_formato, text="XLS", variable=self.var_formato, value="xls")
        self.radio_xls.pack(side="left", padx=5)

        self.var_archivo = ctk.StringVar(value="on")
        self.var_id_bicho = ctk.StringVar(value="on")
        self.var_area = ctk.StringVar(value="on")
        self.var_diametro = ctk.StringVar(value="on")
        self.var_perimetro = ctk.StringVar(value="off")
        self.var_densidad_integrada = ctk.StringVar(value="off")
        self.var_carpeta_binaria = ctk.StringVar(value="off")

        self.check_archivo = ctk.CTkCheckBox(frame_checkboxes, text="Archivo", variable=self.var_archivo,
                                              command=self.al_cambiar_resultados, text_color="white")
        self.check_archivo.pack(anchor="w", pady=5); self.check_archivo.select()

        self.check_id_bicho = ctk.CTkCheckBox(frame_checkboxes, text=" Mostrar ID", variable=self.var_id_bicho,
                                               command=self.al_cambiar_resultados, text_color="white")
        self.check_id_bicho.pack(anchor="w", pady=5); self.check_id_bicho.select()

        self.check_area = ctk.CTkCheckBox(frame_checkboxes, text="Área (mm²)", variable=self.var_area,
                                           command=self.al_cambiar_resultados, text_color="white")
        self.check_area.pack(anchor="w", pady=5); self.check_area.select()

        self.check_diametro = ctk.CTkCheckBox(frame_checkboxes, text="Diámetro Feret (mm)", variable=self.var_diametro,
                                               command=self.al_cambiar_resultados, text_color="white")
        self.check_diametro.pack(anchor="w", pady=5); self.check_diametro.select()

        self.check_perimetro = ctk.CTkCheckBox(frame_checkboxes, text="Perímetro (mm)", variable=self.var_perimetro,
                                               command=self.al_cambiar_resultados, text_color="white")
        self.check_perimetro.pack(anchor="w", pady=5); self.check_perimetro.deselect()

        self.check_densidad_integrada = ctk.CTkCheckBox(frame_checkboxes, text="Densidad integrada",
                                                        variable=self.var_densidad_integrada, command=self.al_cambiar_resultados,
                                                        text_color="white")
        self.check_densidad_integrada.pack(anchor="w", pady=5); self.check_densidad_integrada.deselect()

        self.check_binaria = ctk.CTkCheckBox(frame_checkboxes, text="Incluir carpeta binaria (alto contraste)",
                                              variable=self.var_carpeta_binaria, command=self.al_cambiar_resultados,
                                              text_color="white")
        self.check_binaria.pack(anchor="w", pady=5); self.check_binaria.deselect()

        self.btn_manual_resultados = ctk.CTkButton(self.tab_resultados, text="📖 INFO - Resultados",
                                                   command=self.abrir_manual_resultados, fg_color=self.color_principal,
                                                   hover_color=self.hover_principal, text_color="white")
        self.btn_manual_resultados.pack(pady=10, padx=10, fill="x")
        self.al_cambiar_resultados()

    def _build_tab_presets(self):
        self.label_presets_info = ctk.CTkLabel(self.tab_presets, text="Gestión de Presets de Configuración",
                                               font=("Segoe UI", 12, "bold"))
        self.label_presets_info.pack(pady=10, padx=10)

        frame_guardar = ctk.CTkFrame(self.tab_presets, fg_color="transparent")
        frame_guardar.pack(fill="x", padx=10, pady=10)

        self.lbl_nombre_preset = ctk.CTkLabel(frame_guardar, text="Nombre del preset:", text_color="white")
        self.lbl_nombre_preset.pack(side="left", padx=5)

        self.entry_nombre_preset = ctk.CTkEntry(frame_guardar, placeholder_text="ej: Athericidae", width=150)
        self.entry_nombre_preset.pack(side="left", padx=5)
        self.entry_nombre_preset.bind("<KeyRelease>", lambda e: self._actualizar_estado_botones_presets())

        self.btn_guardar_preset = ctk.CTkButton(frame_guardar, text="💾 Guardar", command=lambda: guardar_preset_nuevo(self),
                                                fg_color=self.color_principal, hover_color=self.hover_principal, text_color="white", width=100)
        self.btn_guardar_preset.pack(side="left", padx=5)

        frame_lista = ctk.CTkFrame(self.tab_presets, fg_color="transparent")
        frame_lista.pack(fill="both", expand=True, padx=10, pady=10)

        self.lbl_lista_presets = ctk.CTkLabel(frame_lista, text="Presets disponibles:", font=("Segoe UI", 11, "bold"), text_color="white")
        self.lbl_lista_presets.pack(anchor="w", pady=(0, 5))

        self.listbox_presets = ctk.CTkTextbox(frame_lista, height=150)
        self.listbox_presets.pack(fill="both", expand=True, pady=5)
        self.listbox_presets.configure(state="disabled")

        frame_controles = ctk.CTkFrame(self.tab_presets, fg_color="transparent")
        frame_controles.pack(fill="x", padx=10, pady=10)

        # Combobox para seleccionar preset
        self.lbl_seleccionar_preset = ctk.CTkLabel(frame_controles, text="Seleccionar preset:", text_color="white")
        self.lbl_seleccionar_preset.pack(side="left", padx=5)

        self.combobox_presets = ctk.CTkComboBox(frame_controles, values=["Ningún preset disponible"],
                                                command=self._cargar_preset_desde_combobox, width=200)
        self.combobox_presets.pack(side="left", padx=5)

        # Frame separado para botones de acción
        frame_acciones = ctk.CTkFrame(self.tab_presets, fg_color="transparent")
        frame_acciones.pack(fill="x", padx=10, pady=(5, 10))

        self.btn_actualizar_presets = ctk.CTkButton(frame_acciones, text="🔄 Actualizar",
                                                    command=lambda: actualizar_lista_presets(self), fg_color=self.color_principal,
                                                    hover_color=self.hover_principal, text_color="white", width=100)
        self.btn_actualizar_presets.pack(side="left", padx=(0, 10))

        self.btn_eliminar_preset = ctk.CTkButton(frame_acciones, text="🗑 Eliminar",
                                                 command=lambda: eliminar_preset_seleccionado(self), fg_color="#dc2626",
                                                 hover_color="#ef4444", text_color="white", width=100)
        self.btn_eliminar_preset.pack(side="left", padx=(0, 5))

        self.btn_manual_presets = ctk.CTkButton(self.tab_presets, text="📖 INFO - Presets",
                                                command=self.abrir_manual_presets, fg_color=self.color_principal,
                                                hover_color=self.hover_principal, text_color="white")
        self.btn_manual_presets.pack(pady=10, padx=10, fill="x")

        actualizar_lista_presets(self)

        # Inicializar estado de botones
        self._actualizar_estado_botones_presets()

    def _cargar_preset_desde_combobox(self, preset_seleccionado):
        """Carga un preset seleccionado desde el combobox"""
        if preset_seleccionado == "Ningún preset disponible":
            return

        from handlers.presets_handler import cargar_preset_por_nombre
        cargar_preset_por_nombre(self, preset_seleccionado)

    def _actualizar_estado_botones_presets(self):
        """Actualiza el estado de los botones de presets según las condiciones"""
        # Botón guardar: gris si el campo nombre está vacío
        nombre_preset = self.entry_nombre_preset.get().strip()
        if nombre_preset:
            self.btn_guardar_preset.configure(state="normal", fg_color=self.color_principal, hover_color=self.hover_principal)
        else:
            self.btn_guardar_preset.configure(state="disabled", fg_color=self.color_inactivo, hover_color=self.color_inactivo)

        # Botón eliminar: gris si no hay presets disponibles
        from utils.utils import obtener_carpeta_presets
        import os
        carpeta = obtener_carpeta_presets()
        archivos = [f for f in os.listdir(carpeta) if f.endswith('.json')]
        if archivos:
            self.btn_eliminar_preset.configure(state="normal", fg_color="#dc2626", hover_color="#ef4444")
        else:
            self.btn_eliminar_preset.configure(state="disabled", fg_color=self.color_inactivo, hover_color=self.color_inactivo)

    def _build_tab_excepciones(self):
        # Frame para crear nueva excepción
        frame_crear_exc = ctk.CTkFrame(self.tab_excepciones, fg_color="transparent")
        frame_crear_exc.pack(fill="x", padx=10, pady=10)

        self.btn_seleccionar_imagen_exc = ctk.CTkButton(frame_crear_exc, text="📁 Seleccionar Imagen",
                                                         command=self._seleccionar_imagen_excepcion, fg_color=self.color_principal,
                                                         hover_color=self.hover_principal, text_color="white")
        self.btn_seleccionar_imagen_exc.pack(side="left", padx=5, fill="x", expand=True)

        self.lbl_imagen_seleccionada_exc = ctk.CTkLabel(frame_crear_exc, text="Ninguna imagen", 
                                                        text_color="#9ca3af")
        self.lbl_imagen_seleccionada_exc.pack(side="left", padx=5)

        self.btn_guardar_exc = ctk.CTkButton(frame_crear_exc, text="💾 Guardar",
                                             command=lambda: self._guardar_excepcion_nueva(), fg_color=self.color_principal,
                                             hover_color=self.hover_principal, text_color="white")
        self.btn_guardar_exc.pack(side="left", padx=5, fill="x", expand=True)

        # Frame para botones de acción
        frame_botones_exc = ctk.CTkFrame(self.tab_excepciones, fg_color="transparent")
        frame_botones_exc.pack(fill="x", padx=20, pady=10)

        self.btn_limpiar_exc = ctk.CTkButton(frame_botones_exc, text="🗑 Limpiar Excepciones",
                                             command=self.limpiar_excepciones, fg_color="#dc2626",
                                             hover_color="#ef4444", text_color="white")
        self.btn_limpiar_exc.pack(fill="x")

        self.label_lista_exc = ctk.CTkLabel(self.tab_excepciones, text="Excepciones cargadas:",
                                            font=("Segoe UI", 13, "bold"))
        self.label_lista_exc.pack(pady=(10, 0))

        self.textbox_excepciones = ctk.CTkTextbox(self.tab_excepciones, height=120)
        self.textbox_excepciones.pack(fill="x", padx=10, pady=5)
        self.textbox_excepciones.insert("0.0", "Crea excepciones manualmente seleccionando imágenes.\n")
        self.textbox_excepciones.configure(state="disabled")

        self.btn_manual_excepciones = ctk.CTkButton(self.tab_excepciones, text="📖 INFO - Excepciones",
                                                    command=self.abrir_manual_excepciones, fg_color=self.color_principal,
                                                    hover_color=self.hover_principal, text_color="white")
        self.btn_manual_excepciones.pack(pady=10, padx=10, fill="x")

        # Inicializar estado de botones
        self._actualizar_estado_botones_excepciones()

    def limpiar_excepciones(self):
        """Limpia todas las excepciones cargadas"""
        if not self.config_especificas:
            messagebox.showinfo("Sin excepciones", "No hay excepciones para limpiar.")
            return

        if messagebox.askyesno("Confirmar", "¿Limpiar todas las excepciones cargadas?"):
            self.config_especificas.clear()
            from handlers.exceptions_handler import actualizar_texto_excepciones
            actualizar_texto_excepciones(self)
            self._actualizar_estado_botones_excepciones()
            messagebox.showinfo("Éxito", "Todas las excepciones han sido limpiadas.")

    def _guardar_excepcion_nueva(self):
        """Guarda los parámetros actuales como una excepción para un archivo específico"""
        nombre_archivo = self.archivo_exc_seleccionado
        if not nombre_archivo:
            messagebox.showwarning("Imagen no seleccionada", "Por favor, selecciona una imagen primero.")
            return

        try:
            # Obtener parámetros actuales
            parametros = self.obtener_parametros()
            if not parametros:
                messagebox.showerror("Error", "No se pudieron obtener los parámetros actuales.")
                return

            u_min, u_max, area, blur, margenes, usar_adaptativo = parametros
            
            # Guardar en memoria
            tupla_params = (u_min, u_max, area, blur, margenes)
            self.config_especificas[nombre_archivo] = tupla_params
            
            # Guardar también como JSON en carpeta de excepciones
            from handlers.exceptions_handler import guardar_excepcion_json
            guardar_excepcion_json(nombre_archivo, u_min, u_max, area, blur, margenes)
            
            # Actualizar UI
            from handlers.exceptions_handler import actualizar_texto_excepciones
            actualizar_texto_excepciones(self)
            
            # Limpiar selección
            self.archivo_exc_seleccionado = None
            self.lbl_imagen_seleccionada_exc.configure(text="Ninguna imagen seleccionada", text_color="#9ca3af")
            self._actualizar_estado_botones_excepciones()
            
            messagebox.showinfo("Éxito", f"Excepción para '{nombre_archivo}' guardada correctamente.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo guardar la excepción.\n\nError: {str(e)}")
            print(f"Error detallado: {e}")
            import traceback
            traceback.print_exc()

    def _seleccionar_imagen_excepcion(self):
        """Abre un diálogo para seleccionar una imagen y rellena el nombre automáticamente"""
        ruta = filedialog.askopenfilename(
            title="Seleccionar imagen para excepción",
            filetypes=[("Archivos de imagen", "*.jpg *.jpeg *.png *.bmp *.tiff"),
                      ("JPEG", "*.jpg *.jpeg"),
                      ("PNG", "*.png"),
                      ("BMP", "*.bmp"),
                      ("TIFF", "*.tiff"),
                      ("Todos", "*.*")]
        )
        
        if ruta:
            # Extraer solo el nombre del archivo (sin la ruta)
            nombre_archivo = os.path.basename(ruta)
            # Guardar en variable
            self.archivo_exc_seleccionado = nombre_archivo
            # Actualizar label
            self.lbl_imagen_seleccionada_exc.configure(text=nombre_archivo, text_color="white")
            # Actualizar estado de botones
            self._actualizar_estado_botones_excepciones()

    def _actualizar_estado_botones_excepciones(self):
        """Actualiza el estado de los botones de excepciones según las condiciones"""
        # Botón guardar excepción: gris si no hay imagen seleccionada
        if self.archivo_exc_seleccionado:
            self.btn_guardar_exc.configure(state="normal", fg_color=self.color_principal, hover_color=self.hover_principal)
        else:
            self.btn_guardar_exc.configure(state="disabled", fg_color=self.color_inactivo, hover_color=self.color_inactivo)

        # Botón limpiar: gris si no hay excepciones cargadas
        if self.config_especificas:
            self.btn_limpiar_exc.configure(state="normal", fg_color="#dc2626", hover_color="#ef4444")
        else:
            self.btn_limpiar_exc.configure(state="disabled", fg_color=self.color_inactivo, hover_color=self.color_inactivo)

    def _build_panel_procesar(self):
        self.frame_procesar.pack(pady=5, fill="x", padx=5)

        self.btn_procesar = ctk.CTkButton(self.frame_procesar, text="▶ Iniciar Proceso",
                                          command=lambda: iniciar_procesamiento(self), fg_color=self.color_inactivo,
                                          hover_color=self.color_inactivo, text_color="white", state="disabled")
        self.btn_procesar.pack(pady=5, padx=10, fill="x")

        self.btn_pausa = ctk.CTkButton(self.frame_procesar, text="⏸ Pausar", command=lambda: alternar_pausa(self),
                                       state="disabled", fg_color=self.color_inactivo, hover_color=self.color_inactivo, text_color="white")
        self.btn_pausa.pack(pady=5, padx=10, fill="x")

        self.btn_stop = ctk.CTkButton(self.frame_procesar, text="⏹ Detener", command=lambda: detener_procesamiento(self),
                                      fg_color=self.color_inactivo, hover_color=self.color_inactivo, state="disabled", text_color="white")
        self.btn_stop.pack(pady=5, padx=10, fill="x")

    def _build_panel_derecho(self):
        self.frame_derecho = ctk.CTkFrame(self)
        self.frame_derecho.pack(side="right", expand=True, fill="both", padx=10, pady=10)

        self.frame_nav = ctk.CTkFrame(self.frame_derecho, fg_color="transparent")
        self.frame_nav.pack(pady=(0, 0), fill="x")

        self.btn_cargar_prev = ctk.CTkButton(self.frame_nav, text="Cargar Imágenes",
                                             command=lambda: cargar_imagenes_preview(self), fg_color=self.color_inactivo,
                                             hover_color=self.color_inactivo, text_color="white", state="disabled")
        self.btn_cargar_prev.pack(side="left", padx=10)

        self.btn_manual_previewer = ctk.CTkButton(self.frame_nav, text="📖 Manual", command=self.abrir_manual_previewer,
                                                  fg_color=self.color_principal, hover_color=self.hover_principal, text_color="white", width=80)
        self.btn_manual_previewer.pack(side="left", padx=5)

        self.btn_next = ctk.CTkButton(self.frame_nav, text="Siguiente ->", width=100,
                                      command=lambda: imagen_siguiente(self), state="disabled",
                                      fg_color=self.color_inactivo, hover_color=self.color_inactivo, text_color="white")
        self.btn_next.pack(side="right", padx=10)

        self.frame_contador_img = ctk.CTkFrame(self.frame_nav, fg_color="transparent")
        self.frame_contador_img.pack(side="right", padx=10)

        self.entry_indice_img = ctk.CTkEntry(self.frame_contador_img, width=50, justify="center")
        self.entry_indice_img.insert(0, "0")
        self.entry_indice_img.configure(state="disabled")
        self.entry_indice_img.bind("<Return>", lambda e: self.ir_a_imagen())
        self.entry_indice_img.pack(side="left")

        self.lbl_total_imgs = ctk.CTkLabel(self.frame_contador_img, text="/ 0", font=("Segoe UI", 14, "bold"))
        self.lbl_total_imgs.pack(side="left", padx=(5, 0))

        self.btn_prev = ctk.CTkButton(self.frame_nav, text="<- Anterior", width=100, command=lambda: imagen_anterior(self),
                                      state="disabled", fg_color=self.color_inactivo, hover_color=self.color_inactivo, text_color="white")
        self.btn_prev.pack(side="right", padx=10)

        self.frame_info = ctk.CTkFrame(self.frame_derecho, fg_color="transparent")
        self.frame_info.pack(fill="x", pady=0)

        self.label_info_preview = ctk.CTkLabel(self.frame_info, text="", font=("Segoe UI", 16, "bold"), text_color="green")
        self.label_info_preview.pack(side="left", padx=20)

        self.label_nombre_img = ctk.CTkLabel(self.frame_info, text="", font=("Segoe UI", 12))
        self.label_nombre_img.pack(side="right", padx=20)

        self._build_progress_panel()

        self.canvas = ctk.CTkCanvas(self.frame_derecho, bg="#2b2b2b", highlightthickness=0)
        self.canvas.pack(expand=True, fill="both", padx=10, pady=10)

        self.canvas.bind("<Configure>", lambda e: self.redibujar_canvas())
        self.canvas.bind("<MouseWheel>", self.hacer_zoom)
        self.canvas.bind("<ButtonPress-1>", self.iniciar_paneo)
        self.canvas.bind("<B1-Motion>", self.hacer_paneo)
        self.canvas.bind("<Double-Button-1>", lambda e: self.resetear_vista())

    def _build_progress_panel(self):
        self.frame_progreso = ctk.CTkFrame(self.frame_derecho, fg_color="transparent")
        self.frame_progreso.pack(fill="x", pady=0, padx=10)

        self.frame_prog_header = ctk.CTkFrame(self.frame_progreso, fg_color="transparent")
        self.frame_prog_header.pack(fill="x", pady=0)

        self.label_porcentaje = ctk.CTkLabel(self.frame_prog_header, text="0%", font=("Segoe UI", 12, "bold"), width=50)
        self.label_porcentaje.pack(side="left", padx=5)

        self.label_contador_archivos = ctk.CTkLabel(self.frame_prog_header, text="0 / 0 imágenes", font=("Segoe UI", 12))
        self.label_contador_archivos.pack(side="left", padx=5)

        self.label_tiempo_estimado = ctk.CTkLabel(self.frame_prog_header, text="Tiempo: --:-- restante", font=("Segoe UI", 12))
        self.label_tiempo_estimado.pack(side="right", padx=5)

        self.progress_bar = ctk.CTkProgressBar(self.frame_progreso, height=25)
        self.progress_bar.pack(fill="x", pady=0)
        self.progress_bar.set(0)

        self.frame_prog_footer = ctk.CTkFrame(self.frame_progreso, fg_color="transparent")
        self.frame_prog_footer.pack(fill="x", pady=0)

        self.label_velocidad = ctk.CTkLabel(self.frame_prog_footer, text="Velocidad: --", font=("Segoe UI", 11), text_color="gray")
        self.label_velocidad.pack(side="left", padx=5)

        self.label_tiempo_total = ctk.CTkLabel(self.frame_prog_footer, text="Tiempo elapsed: --:--", font=("Segoe UI", 11), text_color="gray")
        self.label_tiempo_total.pack(side="right", padx=5)

    def abrir_manual_general(self):
        abrir_manual("INFO - GENERAL.pdf")

    def abrir_manual_resultados(self):
        abrir_manual("INFO - RESULTADOS.pdf")

    def abrir_manual_previewer(self):
        abrir_manual("MAN.pdf")

    def abrir_manual_excepciones(self):
        abrir_manual("INFO - EXCEPCIONES.pdf")

    def abrir_manual_presets(self):
        abrir_manual("INFO - PRESETS.pdf")

    def _checkbox_activo(self, variable):
        valor = variable.get()
        return valor in (True, "1", 1, "on", "ON", "true", "True")

    def al_cambiar_resultados(self):
        self.mostrar_archivo = self._checkbox_activo(self.var_archivo)
        self.mostrar_id_bicho = self._checkbox_activo(self.var_id_bicho)
        self.mostrar_area = self._checkbox_activo(self.var_area)
        self.mostrar_diametro_feret = self._checkbox_activo(self.var_diametro)
        self.mostrar_perimetro = self._checkbox_activo(self.var_perimetro)
        self.mostrar_densidad_integrada = self._checkbox_activo(self.var_densidad_integrada)
        self.mostrar_carpeta_binaria = self._checkbox_activo(self.var_carpeta_binaria)

    def hacer_zoom(self, event):
        """
        Maneja el zoom con rueda del ratón en el canvas.
        
        CONTROLES:
        - Rueda arriba: Zoom in (máximo 30x)
        - Rueda abajo: Zoom out (mínimo 0.05x)
        - Mantiene el punto bajo el cursor como centro
        
        ENTRADA: event (evento del ratón con delta)
        """
        if self.img_procesada_bgr is None:
            return
        zoom_factor = 1.15 if event.delta > 0 else 0.85
        nuevo_zoom = self.zoom * zoom_factor
        nuevo_zoom = max(0.05, min(nuevo_zoom, 30.0))
        cx, cy = event.x, event.y
        img_x = (cx - self.pan_x) / self.zoom
        img_y = (cy - self.pan_y) / self.zoom
        self.pan_x = cx - (img_x * nuevo_zoom)
        self.pan_y = cy - (img_y * nuevo_zoom)
        self.zoom = nuevo_zoom
        self.redibujar_canvas()

    def iniciar_paneo(self, event):
        """Registra punto inicial para arrastrar imagen (click y mantener)"""
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def hacer_paneo(self, event):
        """
        Mueve la imagen dentro del canvas mientras se arrastra.
        
        CONTROLES:
        - Click y arrastra: Desplaza la imagen
        - Calcula delta desde último movimiento
        - Actualiza posición de paneo (pan_x, pan_y)
        """
        if self.img_procesada_bgr is None:
            return
        dx = event.x - self.drag_start_x
        dy = event.y - self.drag_start_y
        self.pan_x += dx
        self.pan_y += dy
        self.drag_start_x = event.x
        self.drag_start_y = event.y
        self.redibujar_canvas()

    def resetear_vista(self):
        if self.img_procesada_bgr is None:
            return
        self.canvas.update()
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        h, w = self.img_procesada_bgr.shape[:2]
        scale_w = canvas_w / w
        scale_h = canvas_h / h
        self.zoom = min(scale_w, scale_h) * 0.95
        self.pan_x = (canvas_w - (w * self.zoom)) / 2
        self.pan_y = (canvas_h - (h * self.zoom)) / 2
        self.redibujar_canvas()

    def redibujar_canvas(self):
        if self.img_procesada_bgr is None:
            return
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        if canvas_w < 10 or canvas_h < 10:
            return
        h, w = self.img_procesada_bgr.shape[:2]

        x1, y1 = int(-self.pan_x / self.zoom), int(-self.pan_y / self.zoom)
        x2, y2 = int((canvas_w - self.pan_x) / self.zoom), int((canvas_h - self.pan_y) / self.zoom)
        crop_x1, crop_y1 = max(0, min(x1, w)), max(0, min(y1, h))
        crop_x2, crop_y2 = max(0, min(x2, w)), max(0, min(y2, h))

        if crop_x1 >= crop_x2 or crop_y1 >= crop_y2:
            self.canvas.delete("all")
            return

        recorte = self.img_procesada_bgr[crop_y1:crop_y2, crop_x1:crop_x2]
        dest_w, dest_h = int((crop_x2 - crop_x1) * self.zoom), int((crop_y2 - crop_y1) * self.zoom)

        if dest_w <= 0 or dest_h <= 0:
            return

        recorte_resized = cv2.resize(recorte, (dest_w, dest_h), interpolation=cv2.INTER_LINEAR)
        recorte_rgb = cv2.cvtColor(recorte_resized, cv2.COLOR_BGR2RGB)

        self.tk_img = ImageTk.PhotoImage(image=Image.fromarray(recorte_rgb))
        draw_x = self.pan_x + crop_x1 * self.zoom
        draw_y = self.pan_y + crop_y1 * self.zoom

        self.canvas.delete("all")
        self.canvas.create_image(draw_x, draw_y, anchor="nw", image=self.tk_img)
        
        # Dibujar las líneas de recorte transformadas por zoom/paneo
        self._dibujar_lineas_recorte_canvas()

    def _dibujar_lineas_recorte_canvas(self):
        """
        Dibuja las líneas de recorte (márgenes) directamente en el canvas,
        transformadas según zoom y paneo actual.
        
        Las líneas siempre se mostrarán con el nivel de zoom/paneo aplicado,
        garantizando que sean visibles incluso cuando se modifica la vista.
        """
        if self.img_procesada_bgr is None:
            return
        
        h, w = self.img_procesada_bgr.shape[:2]
        m_izq, m_der, m_sup, m_inf = self.margenes_actuales
        
        # Calcular coordenadas del rectángulo de recorte en la imagen original
        rect_x1 = int(w * (m_izq / 100.0))
        rect_x2 = int(w * (1.0 - (m_der / 100.0)))
        rect_y1 = int(h * (m_sup / 100.0))
        rect_y2 = int(h * (1.0 - (m_inf / 100.0)))
        
        # Asegurar validez
        rect_x1, rect_x2 = max(0, rect_x1), min(w - 1, rect_x2)
        rect_y1, rect_y2 = max(0, rect_y1), min(h - 1, rect_y2)
        
        if rect_x1 >= rect_x2 or rect_y1 >= rect_y2:
            return
        
        # Transformar coordenadas según zoom y paneo
        canvas_x1 = self.pan_x + rect_x1 * self.zoom
        canvas_x2 = self.pan_x + rect_x2 * self.zoom
        canvas_y1 = self.pan_y + rect_y1 * self.zoom
        canvas_y2 = self.pan_y + rect_y2 * self.zoom
        
        # Dibujar rectángulo rojo (líneas de recorte)
        self.canvas.create_rectangle(
            canvas_x1, canvas_y1, canvas_x2, canvas_y2,
            outline="#ff0000", width=2, fill=""
        )

    def al_mover_slider_u_min(self, val):
        self.entry_u_min.delete(0, 'end')
        self.entry_u_min.insert(0, str(int(val)))
        self.al_cambiar_parametro()

    def al_escribir_u_min(self, event):
        try:
            val = int(self.entry_u_min.get())
            if 0 <= val <= 255:
                self.slider_u_min.set(val)
                self.al_cambiar_parametro()
        except ValueError:
            pass

    def al_mover_slider_u_max(self, val):
        self.entry_u_max.delete(0, 'end')
        self.entry_u_max.insert(0, str(int(val)))
        self.al_cambiar_parametro()

    def al_escribir_u_max(self, event):
        try:
            val = int(self.entry_u_max.get())
            if 0 <= val <= 255:
                self.slider_u_max.set(val)
                self.al_cambiar_parametro()
        except ValueError:
            pass

    def al_mover_slider_blur(self, val):
        self.entry_blur.delete(0, 'end')
        self.entry_blur.insert(0, str(int(val)))
        self.lbl_val_blur.configure(text=f"Suavizado / Ruido: {int(val)}")
        self.al_cambiar_parametro()

    def al_escribir_blur(self, event):
        try:
            val = int(self.entry_blur.get())
            if 0 <= val <= 15:
                self.slider_blur.set(val)
                self.lbl_val_blur.configure(text=f"Suavizado / Ruido: {val}")
                self.al_cambiar_parametro()
        except ValueError:
            pass

    def al_mover_slider_m_sup(self, val):
        self.entry_m_sup.delete(0, 'end')
        self.entry_m_sup.insert(0, str(int(val)))
        self.lbl_val_m_sup.configure(text=f"Margen Superior: {int(val)}%")
        self.al_cambiar_parametro()

    def al_escribir_m_sup(self, event):
        try:
            val = int(self.entry_m_sup.get())
            if 0 <= val <= 50:
                self.slider_m_sup.set(val)
                self.lbl_val_m_sup.configure(text=f"Margen Superior: {val}%")
                self.al_cambiar_parametro()
        except ValueError:
            pass

    def al_mover_slider_m_inf(self, val):
        self.entry_m_inf.delete(0, 'end')
        self.entry_m_inf.insert(0, str(int(val)))
        self.lbl_val_m_inf.configure(text=f"Margen Inferior: {int(val)}%")
        self.al_cambiar_parametro()

    def al_escribir_m_inf(self, event):
        try:
            val = int(self.entry_m_inf.get())
            if 0 <= val <= 50:
                self.slider_m_inf.set(val)
                self.lbl_val_m_inf.configure(text=f"Margen Inferior: {val}%")
                self.al_cambiar_parametro()
        except ValueError:
            pass

    def al_mover_slider_m_izq(self, val):
        self.entry_m_izq.delete(0, 'end')
        self.entry_m_izq.insert(0, str(int(val)))
        self.lbl_val_m_izq.configure(text=f"Margen Izquierdo: {int(val)}%")
        self.al_cambiar_parametro()

    def al_escribir_m_izq(self, event):
        try:
            val = int(self.entry_m_izq.get())
            if 0 <= val <= 50:
                self.slider_m_izq.set(val)
                self.lbl_val_m_izq.configure(text=f"Margen Izquierdo: {val}%")
                self.al_cambiar_parametro()
        except ValueError:
            pass

    def al_mover_slider_m_der(self, val):
        self.entry_m_der.delete(0, 'end')
        self.entry_m_der.insert(0, str(int(val)))
        self.lbl_val_m_der.configure(text=f"Margen Derecho: {int(val)}%")
        self.al_cambiar_parametro()

    def al_escribir_m_der(self, event):
        try:
            val = int(self.entry_m_der.get())
            if 0 <= val <= 50:
                self.slider_m_der.set(val)
                self.lbl_val_m_der.configure(text=f"Margen Derecho: {val}%")
                self.al_cambiar_parametro()
        except ValueError:
            pass

    def restaurar_por_defecto(self):
        """
        Restaura todos los parámetros a sus valores por defecto.
        
        VALORES POR DEFECTO:
        - u_min: 125, u_max: 185 (threshold equilibrado)
        - blur: 2 (suavizado leve)
        - area: 0.5 mm² (detecta bichos pequeños)
        - márgenes: 15% en todos lados
        
        Útil cuando experimentación resulta inútil
        """
        self.al_mover_slider_u_min(125)
        self.slider_u_max.set(185)
        self.al_mover_slider_u_max(185)
        self.slider_blur.set(2)
        self.al_mover_slider_blur(2)
        self.entry_area.delete(0, 'end')
        self.entry_area.insert(0, "0.5")
        self.slider_m_sup.set(15)
        self.al_mover_slider_m_sup(15)
        self.slider_m_inf.set(15)
        self.al_mover_slider_m_inf(15)
        self.slider_m_izq.set(15)
        self.al_mover_slider_m_izq(15)
        self.slider_m_der.set(15)
        self.al_mover_slider_m_der(15)
        self.var_umbral_adaptativo.set("off")
        self.check_umbral_adaptativo.deselect()
        self.al_cambiar_parametro()

    def al_cambiar_parametro(self, event=None):
        self.lbl_val_blur.configure(text=f"Suavizado / Ruido: {int(self.slider_blur.get())}")
        self.lbl_val_m_sup.configure(text=f"Margen Superior: {int(self.slider_m_sup.get())}%")
        self.lbl_val_m_inf.configure(text=f"Margen Inferior: {int(self.slider_m_inf.get())}%")
        self.lbl_val_m_izq.configure(text=f"Margen Izquierdo: {int(self.slider_m_izq.get())}%")
        self.lbl_val_m_der.configure(text=f"Margen Derecho: {int(self.slider_m_der.get())}%")
        
        # Actualizar márgenes actuales para el dibujo de líneas en el canvas
        m_izq = int(self.slider_m_izq.get())
        m_der = int(self.slider_m_der.get())
        m_sup = int(self.slider_m_sup.get())
        m_inf = int(self.slider_m_inf.get())
        self.margenes_actuales = (m_izq, m_der, m_sup, m_inf)

        if self.timer_actualizacion:
            self.after_cancel(self.timer_actualizacion)
        self.timer_actualizacion = self.after(200, lambda: actualizar_vista_previa(self))

    def importar_parametros(self):
        archivo = filedialog.askopenfilename(filetypes=[("Archivos JSON", "*.json")])
        if archivo:
            try:
                with open(archivo, 'r', encoding='utf-8') as f:
                    datos = json.load(f)
                self.al_mover_slider_u_min(datos.get("u_min", 125))
                self.al_mover_slider_u_max(datos.get("u_max", 185))
                self.entry_area.delete(0, 'end')
                self.entry_area.insert(0, str(datos.get("area", 0.5)))
                self.slider_blur.set(datos.get("blur", 2))
                self.slider_m_izq.set(datos.get("m_izq", 5))
                self.slider_m_der.set(datos.get("m_der", 5))
                self.slider_m_sup.set(datos.get("m_sup", 5))
                self.slider_m_inf.set(datos.get("m_inf", 5))
                self.al_cambiar_parametro()
            except Exception as e:
                messagebox.showerror("Error", f"No se pudo cargar: {e}")

    def seleccionar_origen(self):
        carpeta = filedialog.askdirectory()
        if carpeta:
            self.carpeta_origen = carpeta
            self.btn_origen.configure(fg_color=self.color_seleccion, hover_color=self.hover_seleccion)
            self.btn_origen.configure(text="✓ Carpeta Imágenes")
            self.btn_cargar_prev.configure(fg_color=self.color_principal, hover_color=self.hover_principal, state="normal")
            self.actualizar_estado_botones_procesamiento()

    def seleccionar_destino(self):
        carpeta = filedialog.askdirectory()
        if carpeta:
            self.carpeta_destino = carpeta
            self.btn_destino.configure(fg_color=self.color_seleccion, hover_color=self.hover_seleccion)
            self.btn_destino.configure(text="✓ Carpeta Resultados")
            self.actualizar_estado_botones_procesamiento()

    def actualizar_estado_botones_procesamiento(self):
        if self.carpeta_origen and self.carpeta_destino:
            self.btn_procesar.configure(fg_color=self.color_principal, hover_color=self.hover_principal, state="normal")
        else:
            self.btn_procesar.configure(fg_color=self.color_inactivo, hover_color=self.color_inactivo, state="disabled")

    def ir_a_imagen(self):
        if not self.archivos_preview:
            return

        try:
            valor = int(self.entry_indice_img.get())
        except ValueError:
            self._restaurar_indice_img()
            return

        if 1 <= valor <= len(self.archivos_preview):
            self.indice_preview = valor - 1
            mostrar_imagen_actual(self)
        else:
            self._restaurar_indice_img()

    def _restaurar_indice_img(self):
        self.entry_indice_img.configure(state="normal")
        self.entry_indice_img.delete(0, "end")
        self.entry_indice_img.insert(0, str(self.indice_preview + 1 if self.archivos_preview else 0))
        self.entry_indice_img.configure(state="disabled")

    def _actualizar_progreso_visual(self):
        if not self.archivos_a_procesar or self.tiempo_inicio is None:
            return

        total = len(self.archivos_a_procesar)
        porcentaje = self.indice_actual / total if total > 0 else 0

        self.progress_bar.set(porcentaje)
        self.label_porcentaje.configure(text=f"{int(porcentaje * 100)}%")
        self.label_contador_archivos.configure(text=f"{self.indice_actual} / {total} imágenes")

        tiempo_actual = time.time()
        tiempo_total_elapsed = tiempo_actual - self.tiempo_inicio

        if self.tiempos_procesamiento:
            tiempo_promedio = sum(self.tiempos_procesamiento) / len(self.tiempos_procesamiento)
            archivos_restantes = total - self.indice_actual
            tiempo_restante = tiempo_promedio * archivos_restantes
        else:
            tiempo_restante = 0

        self.label_tiempo_estimado.configure(text=f"Tiempo: {formatear_tiempo(tiempo_restante)} restante")
        self.label_tiempo_total.configure(text=f"Tiempo elapsed: {formatear_tiempo(tiempo_total_elapsed)}")

        if tiempo_total_elapsed > 0:
            velocidad = (self.indice_actual / tiempo_total_elapsed) * 60
            self.label_velocidad.configure(text=f"Velocidad: {velocidad:.1f} img/min")
        else:
            self.label_velocidad.configure(text="Velocidad: --")

    def obtener_parametros(self):
        """
        Extrae los parámetros actuales de la interfaz.
        
        RETORNA:
        tuple: (u_min, u_max, area, blur, (m_izq, m_der, m_sup, m_inf))
        
        Si hay error en valores, retorna None
        Estos parámetros son usados por el procesador de imágenes
        """
        try:
            u_min = int(self.slider_u_min.get())
            u_max = int(self.slider_u_max.get())
            blur = int(self.slider_blur.get())
            area_str = self.entry_area.get()
            area = float(area_str) if area_str else 0.0
            m_izq = int(self.slider_m_izq.get())
            m_der = int(self.slider_m_der.get())
            m_sup = int(self.slider_m_sup.get())
            m_inf = int(self.slider_m_inf.get())
            usar_adaptativo = self._checkbox_activo(self.var_umbral_adaptativo)
            return u_min, u_max, area, blur, (m_izq, m_der, m_sup, m_inf), usar_adaptativo
        except ValueError:
            return None

    def exportar_parametros(self):
        """
        Exporta los parámetros actuales a un archivo JSON.
        
        FLUJO:
        1. Obtiene parámetros actuales
        2. Abre diálogo para seleccionar ubicación
        3. Guarda en formato JSON con metadatos
        
        El JSON guardado puede usarse como:
        - Configuración especial (excepciones)
        - Preset (si se coloca en carpeta presets)
        """
        parametros = self.obtener_parametros()
        if not parametros:
            return
        u_min, u_max, area, blur, margenes = parametros

        archivo_obj = ""
        if self.archivos_preview and self.indice_preview < len(self.archivos_preview):
            archivo_obj = self.archivos_preview[self.indice_preview]

        datos_guardar = {
            "archivo_objetivo": archivo_obj,
            "u_min": u_min,
            "u_max": u_max,
            "area": area,
            "blur": blur,
            "m_izq": margenes[0],
            "m_der": margenes[1],
            "m_sup": margenes[2],
            "m_inf": margenes[3],
        }

        nombre_defecto = f"config_{archivo_obj}.json" if archivo_obj else "configuracion.json"
        archivo = filedialog.asksaveasfilename(initialfile=nombre_defecto, defaultextension=".json",
                                               filetypes=[("JSON", "*.json")])
        if archivo:
            with open(archivo, 'w', encoding='utf-8') as f:
                json.dump(datos_guardar, f, indent=4)
            messagebox.showinfo("Éxito", f"Parámetros guardados para {archivo_obj if archivo_obj else 'uso general'}.")


if __name__ == "__main__":
    app = AplicacionBichos()
    app.mainloop()
