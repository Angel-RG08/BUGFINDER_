"""
MANEJADOR DE PROCESAMIENTO POR LOTES
===================================
Gestiona el flujo de procesamiento de múltiples imágenes.

PROCESO:
1. iniciar_procesamiento() - Prepara environment y comienza
2. procesar_siguiente() - Procesa imagen actual y programa la siguiente
3. generar_archivo_maestro() - Consolida datos individuales en un archivo final
4. finalizar_proceso() - Limpia estado y muestra resumen

CARACTERÍSTICAS:
- Procesamiento que respeta pausa/reanudación
- Cálculo dinámico de tiempo estimado
- Manejo de configuraciones especiales por imagen
- Generación de reportes CSV y XLS (formato seleccionable)
"""

import csv
import os
import time
import cv2
from tkinter import messagebox

from utils.utils import obtener_carpeta_destino_procesada, formatear_tiempo


def iniciar_procesamiento(app):
    """
    Inicia el procesamiento por lotes de imágenes.
    
    PASOS:
    1. Valida que tenga carpetas origen y destino
    2. Obtiene lista de imágenes a procesar
    3. Obtiene formato seleccionado (CSV o XLS)
    4. Crea estructura de carpetas (fotos_procesadas, resultados_individuales)
    5. Inicializa variables de estado y timer
    6. Desactiva botones de origen y comienza procesamiento
    
    ENTRADA: app (instancia de AplicacionBichos)
    SALIDA: None - actualiza UI e inicia procesar_siguiente()
    """
    if not app.carpeta_origen or not app.carpeta_destino:
        return

    if not hasattr(app, 'parametros_generales'):
        app.parametros_generales = None
    
    app.parametros_generales = app.obtener_parametros()
    if not app.parametros_generales:
        return

    app.archivos_a_procesar = sorted([f for f in os.listdir(app.carpeta_origen) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.tif'))])
    if not app.archivos_a_procesar:
        return

    # Obtener formato seleccionado y almacenarlo
    formato = getattr(app, 'var_formato', None)
    app.formato_actual = formato.get() if hasattr(formato, 'get') else 'csv'

    app.carpeta_destino_procesada = obtener_carpeta_destino_procesada(app.carpeta_origen, app.carpeta_destino)
    os.makedirs(os.path.join(app.carpeta_destino_procesada, "fotos_procesadas"), exist_ok=True)
    os.makedirs(os.path.join(app.carpeta_destino_procesada, "resultados_individuales"), exist_ok=True)
    if getattr(app, 'mostrar_carpeta_binaria', False):
        app.carpeta_binaria = os.path.join(app.carpeta_destino_procesada, "fotos_binarias")
        os.makedirs(app.carpeta_binaria, exist_ok=True)
    else:
        app.carpeta_binaria = None

    app.indice_actual = 0
    app.id_bicho_global = 1
    app.pausado = False
    app.detenido = False

    app.tiempo_inicio = time.time()
    app.tiempo_imagen_inicio = None
    app.tiempos_procesamiento = []

    app.btn_procesar.configure(state="disabled")
    app.btn_pausa.configure(state="normal", text="⏸ Pausar", fg_color=app.color_principal, hover_color=app.hover_principal, text_color="white")
    app.btn_stop.configure(state="normal", fg_color="#dc2626", hover_color="#ef4444", text_color="white")

    app._actualizar_progreso_visual()
    procesar_siguiente(app)


def procesar_siguiente(app):
    """
    Procesa la siguiente imagen en la cola.
    
    LÓGICA:
    - Si detenido: finaliza proceso
    - Si pausado: espera 500ms e intenta nuevamente
    - Si quedan imágenes:
      * Lee imagen de disco
      * Aplica parámetros generales o excepciones JSON
      * Llama al procesador de imágenes
      * Guarda foto procesada y archivo individual (CSV o XLS)
      * Actualiza contadores y UI
      * Programa siguiente imagen (5ms de delay)
    - Si no quedan: genera archivo maestro y finaliza
    
    ENTRADA: app (instancia de AplicacionBichos)
    SALIDA: None - procesa recursivamente hasta completar
    """
    if app.detenido:
        finalizar_proceso(app, mensaje="Proceso detenido por el usuario.")
        return

    if app.pausado:
        app.after(500, lambda: procesar_siguiente(app))
        return

    if app.indice_actual < len(app.archivos_a_procesar):
        app.tiempo_imagen_inicio = time.time()

        nombre_archivo = app.archivos_a_procesar[app.indice_actual]
        ruta_imagen = os.path.join(app.carpeta_origen, nombre_archivo)
        imagen_leida = cv2.imread(ruta_imagen)

        if nombre_archivo in app.config_especificas:
            valores = app.config_especificas[nombre_archivo]
            if len(valores) == 6:
                u_min, u_max, area, blur, margenes, usar_adaptativo = valores
            else:
                u_min, u_max, area, blur, margenes = valores
                usar_adaptativo = False
            estado_texto = f"Archivo procesando: {nombre_archivo} (EXCEPCIÓN JSON)"
        else:
            u_min, u_max, area, blur, margenes, usar_adaptativo = app.parametros_generales
            estado_texto = f"Archivo procesando: {nombre_archivo}"

        imagen_dibujada, datos_bichos, imagen_binaria = app.procesador.analizar_imagen(
            imagen_leida, u_min, u_max, area, blur, margenes, usar_adaptativo=usar_adaptativo, id_inicio=app.id_bicho_global)

        if imagen_dibujada is not None:
            app.img_procesada_bgr = imagen_dibujada
            app.resetear_vista()

            tiempo_procesamiento = time.time() - app.tiempo_imagen_inicio
            app.tiempos_procesamiento.append(tiempo_procesamiento)

            app.label_info_preview.configure(text=f"Procesando... {app.indice_actual + 1} de {len(app.archivos_a_procesar)}", text_color="orange")
            app.label_nombre_img.configure(text=estado_texto, text_color="orange" if "EXCEPCIÓN" in estado_texto else "white")

            carpeta_fotos = os.path.join(app.carpeta_destino_procesada, "fotos_procesadas")
            
            # Recortar la imagen procesada según los márgenes configurados
            h, w = imagen_dibujada.shape[:2]
            m_izq, m_der, m_sup, m_inf = margenes
            x1 = int(w * (m_izq / 100.0))
            x2 = int(w * (1.0 - (m_der / 100.0)))
            y1 = int(h * (m_sup / 100.0))
            y2 = int(h * (1.0 - (m_inf / 100.0)))
            x1, x2 = max(0, x1), min(w, x2)
            y1, y2 = max(0, y1), min(h, y2)
            if x1 < x2 and y1 < y2:
                imagen_recortada = imagen_dibujada[y1:y2, x1:x2]
            else:
                imagen_recortada = imagen_dibujada  # Si márgenes inválidos, guardar completa
            
            cv2.imwrite(os.path.join(carpeta_fotos, f"procesada_{nombre_archivo}"), imagen_recortada)

            if getattr(app, 'carpeta_binaria', None) and imagen_binaria is not None:
                nombre_base = os.path.splitext(nombre_archivo)[0]
                # Recortar la imagen binaria según los márgenes configurados
                h_bin, w_bin = imagen_binaria.shape[:2]
                x1_bin = int(w_bin * (m_izq / 100.0))
                x2_bin = int(w_bin * (1.0 - (m_der / 100.0)))
                y1_bin = int(h_bin * (m_sup / 100.0))
                y2_bin = int(h_bin * (1.0 - (m_inf / 100.0)))
                x1_bin, x2_bin = max(0, x1_bin), min(w_bin, x2_bin)
                y1_bin, y2_bin = max(0, y1_bin), min(h_bin, y2_bin)
                if x1_bin < x2_bin and y1_bin < y2_bin:
                    imagen_binaria_recortada = imagen_binaria[y1_bin:y2_bin, x1_bin:x2_bin]
                else:
                    imagen_binaria_recortada = imagen_binaria  # Si márgenes inválidos, guardar completa
                ruta_binaria = os.path.join(app.carpeta_binaria, f"binaria_{nombre_base}.png")
                cv2.imwrite(ruta_binaria, imagen_binaria_recortada)

            nombre_base = os.path.splitext(nombre_archivo)[0]
            carpeta_resultados = os.path.join(app.carpeta_destino_procesada, "resultados_individuales")
            formato = getattr(app, 'formato_actual', 'csv')

            # Guardar archivo en el formato seleccionado
            _guardar_archivo_resultados(carpeta_resultados, nombre_base, nombre_archivo, datos_bichos, app.id_bicho_global, formato)

            app.id_bicho_global += len(datos_bichos)

        app.indice_actual += 1
        app._actualizar_progreso_visual()
        app.after(5, lambda: procesar_siguiente(app))
    else:
        maestro_exitoso = True
        try:
            generar_archivo_maestro(app)
        except Exception as e:
            print(f"Error generando archivo maestro: {e}")
            maestro_exitoso = False
        mensaje = "¡Procesamiento completado con éxito!"
        if not maestro_exitoso:
            mensaje += " (Error en archivo maestro)"
        finalizar_proceso(app, mensaje=mensaje)


def _guardar_archivo_resultados(carpeta_resultados, nombre_base, nombre_archivo, datos_bichos, id_inicial, formato):
    """
    Guarda los resultados de una imagen en el formato especificado (CSV o XLS).
    
    ENTRADA:
    - carpeta_resultados: ruta de la carpeta donde guardar
    - nombre_base: nombre del archivo sin extensión
    - nombre_archivo: nombre original del archivo de imagen
    - datos_bichos: lista de diccionarios con datos de bichos
    - id_inicial: ID de bicho inicial para esta imagen
    - formato: 'csv' o 'xls'
    
    SALIDA: None - archivo guardado en disco
    """
    if formato == 'xls':
        _guardar_xls_individual(carpeta_resultados, nombre_base, nombre_archivo, datos_bichos, id_inicial)
    else:
        _guardar_csv_individual(carpeta_resultados, nombre_base, nombre_archivo, datos_bichos, id_inicial)


def _guardar_csv_individual(carpeta_resultados, nombre_base, nombre_archivo, datos_bichos, id_inicial):
    """
    Guarda archivo CSV individual.
    """
    ruta_archivo = os.path.join(carpeta_resultados, f"{nombre_base}.csv")
    with open(ruta_archivo, mode='w', newline='', encoding='utf-8') as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["Archivo", "ID Bicho", "Área (mm2)", "Diámetro Feret (mm)", "Perímetro (mm)", "Densidad integrada"])
        for idx, bicho in enumerate(datos_bichos):
            escritor.writerow([
                nombre_archivo,
                id_inicial + idx,
                bicho["area"],
                bicho["feret"],
                bicho.get("perimeter", 0),
                bicho.get("densidad_integrada", 0)
            ])


def _guardar_xls_individual(carpeta_resultados, nombre_base, nombre_archivo, datos_bichos, id_inicial):
    """
    Guarda archivo XLS individual. Si openpyxl no está disponible, guarda como TSV con extensión .xls.
    """
    ruta_archivo = os.path.join(carpeta_resultados, f"{nombre_base}.xls")
    try:
        import openpyxl  # type: ignore
        libro = openpyxl.Workbook()
        hoja = libro.active
        hoja.title = nombre_base[:31]  # Límite de nombre de hoja en Excel
        hoja.append(["Archivo", "ID Bicho", "Área (mm2)", "Diámetro Feret (mm)", "Perímetro (mm)", "Densidad integrada"])
        
        for idx, bicho in enumerate(datos_bichos):
            hoja.append([
                nombre_archivo,
                id_inicial + idx,
                bicho["area"],
                bicho["feret"],
                bicho.get("perimeter", 0),
                bicho.get("densidad_integrada", 0)
            ])
        
        libro.save(ruta_archivo)
    except (ImportError, Exception):
        # Fallback a TSV si openpyxl no está disponible
        with open(ruta_archivo, 'w', newline='', encoding='utf-8') as f:
            escritor = csv.writer(f, delimiter='\t')
            escritor.writerow(["Archivo", "ID Bicho", "Área (mm2)", "Diámetro Feret (mm)", "Perímetro (mm)", "Densidad integrada"])
            for idx, bicho in enumerate(datos_bichos):
                escritor.writerow([
                    nombre_archivo,
                    id_inicial + idx,
                    bicho["area"],
                    bicho["feret"],
                    bicho.get("perimeter", 0),
                    bicho.get("densidad_integrada", 0)
                ])


def generar_archivo_maestro(app):
    """
    Consolida datos de insectos desde archivos individuales en un solo archivo maestro.
    
    PROCESO:
    1. Obtiene formato actual (CSV o XLS)
    2. Determina archivo destino según formato
    3. Lee todos los archivos individuales según formato
    4. Filtra columnas según opciones de visualización del usuario
    5. Genera archivo maestro con todos los datos combinados
    
    SALIDA:
    - Archivo "Resultados_Totales_Bichos.csv" o ".xls" en carpeta destino procesada
    
    ENTRADA: app (instancia de AplicacionBichos)
    SALIDA: None - archivos guardados en disco
    """
    if not hasattr(app, 'carpeta_destino_procesada') or not app.carpeta_destino_procesada:
        app.carpeta_destino_procesada = obtener_carpeta_destino_procesada(app.carpeta_origen, app.carpeta_destino)
    if not app.carpeta_destino_procesada:
        return

    formato = getattr(app, 'formato_actual', 'csv')

    if formato == 'xls':
        ruta_maestro = os.path.join(app.carpeta_destino_procesada, "Resultados_Totales_Bichos.xls")
    else:
        ruta_maestro = os.path.join(app.carpeta_destino_procesada, "Resultados_Totales_Bichos.csv")

    carpeta_resultados = os.path.join(app.carpeta_destino_procesada, "resultados_individuales")
    if not os.path.exists(carpeta_resultados):
        return

    # Obtener archivos con la extensión del formato actual
    extension = '.xls' if formato == 'xls' else '.csv'
    archivos_resultados = sorted([f for f in os.listdir(carpeta_resultados) if f.endswith(extension)])

    # Construir encabezado basado en opciones de visualización
    encabezado = []
    if app.mostrar_archivo:
        encabezado.append("Archivo")
    if app.mostrar_id_bicho:
        encabezado.append("ID Bicho")
    if app.mostrar_area:
        encabezado.append("Área (mm2)")
    if app.mostrar_diametro_feret:
        encabezado.append("Diámetro Feret (mm)")
    if app.mostrar_perimetro:
        encabezado.append("Perímetro (mm)")
    if app.mostrar_densidad_integrada:
        encabezado.append("Densidad integrada")

    if not encabezado:
        encabezado = ["Archivo", "ID Bicho", "Área (mm2)", "Diámetro Feret (mm)", "Perímetro (mm)", "Densidad integrada"]

    # Determinar índices de columnas a incluir
    indices_columnas = []
    if app.mostrar_archivo:
        indices_columnas.append(0)
    if app.mostrar_id_bicho:
        indices_columnas.append(1)
    if app.mostrar_area:
        indices_columnas.append(2)
    if app.mostrar_diametro_feret:
        indices_columnas.append(3)
    if app.mostrar_perimetro:
        indices_columnas.append(4)
    if app.mostrar_densidad_integrada:
        indices_columnas.append(5)

    if formato == 'xls':
        _generar_maestro_xls(ruta_maestro, carpeta_resultados, archivos_resultados, encabezado, indices_columnas)
    else:
        _generar_maestro_csv(ruta_maestro, carpeta_resultados, archivos_resultados, encabezado, indices_columnas)


def _generar_maestro_xls(ruta_maestro, carpeta_resultados, archivos_resultados, encabezado, indices_columnas):
    """
    Genera archivo maestro en formato XLS.
    """
    try:
        import openpyxl  # type: ignore
        libro = openpyxl.Workbook()
        hoja = libro.active
        hoja.title = 'Resultados'
        hoja.append(encabezado)

        for archivo_resultado in archivos_resultados:
            ruta_archivo = os.path.join(carpeta_resultados, archivo_resultado)
            # Intentar leer como XLS primero
            try:
                libro_temp = openpyxl.load_workbook(ruta_archivo)
                hoja_temp = libro_temp.active
                for fila in hoja_temp.iter_rows(values_only=True):
                    if fila[0] != encabezado[0]:  # Saltar encabezado
                        fila_filtrada = [fila[i] for i in indices_columnas]
                        hoja.append(fila_filtrada)
            except:
                # Si no es XLS válido, leer como TSV
                with open(ruta_archivo, 'r', encoding='utf-8') as f_in:
                    lector = csv.reader(f_in, delimiter='\t')
                    next(lector)  # Saltar encabezado
                    for fila in lector:
                        fila_filtrada = [fila[i] for i in indices_columnas]
                        hoja.append(fila_filtrada)

        libro.save(ruta_maestro)
    except (ImportError, Exception):
        # Fallback a TSV si openpyxl no está disponible
        _generar_maestro_tsv(ruta_maestro, carpeta_resultados, archivos_resultados, encabezado, indices_columnas)


def _generar_maestro_tsv(ruta_maestro, carpeta_resultados, archivos_resultados, encabezado, indices_columnas):
    """
    Genera archivo maestro en formato TSV (fallback cuando no está disponible openpyxl).
    """
    with open(ruta_maestro, 'w', newline='', encoding='utf-8') as f_out:
        escritor = csv.writer(f_out, delimiter='\t')
        escritor.writerow(encabezado)

        for archivo_resultado in archivos_resultados:
            ruta_archivo = os.path.join(carpeta_resultados, archivo_resultado)
            with open(ruta_archivo, 'r', encoding='utf-8') as f_in:
                lector = csv.reader(f_in, delimiter='\t')
                next(lector)  # Saltar encabezado
                for fila in lector:
                    fila_filtrada = [fila[i] for i in indices_columnas]
                    escritor.writerow(fila_filtrada)


def _generar_maestro_csv(ruta_maestro, carpeta_resultados, archivos_resultados, encabezado, indices_columnas):
    """
    Genera archivo maestro en formato CSV.
    """
    with open(ruta_maestro, 'w', newline='', encoding='utf-8') as f_out:
        escritor = csv.writer(f_out)
        escritor.writerow(encabezado)

        for archivo_resultado in archivos_resultados:
            ruta_archivo = os.path.join(carpeta_resultados, archivo_resultado)
            with open(ruta_archivo, 'r', encoding='utf-8') as f_in:
                lector = csv.reader(f_in)
                next(lector)  # Saltar encabezado
                for fila in lector:
                    fila_filtrada = [fila[i] for i in indices_columnas]
                    escritor.writerow(fila_filtrada)


def alternar_pausa(app):
    """Alterna entre estado pausado y en ejecución."""
    app.pausado = not app.pausado
    if app.pausado:
        app.btn_pausa.configure(text="▶ Reanudar", fg_color=app.color_principal, hover_color=app.hover_principal, text_color="white")
    else:
        app.btn_pausa.configure(text="⏸ Pausar", fg_color=app.color_principal, hover_color=app.hover_principal, text_color="white")


def detener_procesamiento(app):
    """Marca el procesamiento como detenido."""
    app.detenido = True


def finalizar_proceso(app, mensaje):
    """
    Finaliza el proceso de procesamiento y muestra resumen.
    
    ACCIONES:
    1. Restaura estado de botones
    2. Calcula y muestra tiempos de procesamiento
    3. Muestra mensaje de resumen en ventana de diálogo
    
    ENTRADA:
    - app: instancia de AplicacionBichos
    - mensaje: string con mensaje de estado
    """
    app.actualizar_estado_botones_procesamiento()
    app.btn_pausa.configure(state="disabled", text="⏸ Pausar", fg_color=app.color_inactivo, hover_color=app.color_inactivo, text_color="white")
    app.btn_stop.configure(state="disabled", fg_color=app.color_inactivo, hover_color=app.color_inactivo, text_color="white")
    app.label_info_preview.configure(text=mensaje, text_color="green" if "éxito" in mensaje.lower() else "red")

    if app.tiempo_inicio and "éxito" in mensaje.lower():
        tiempo_total = time.time() - app.tiempo_inicio
        app.label_tiempo_total.configure(text=f"Tiempo total: {formatear_tiempo(tiempo_total)}")
        if app.tiempos_procesamiento:
            promedio_tiempo = sum(app.tiempos_procesamiento) / len(app.tiempos_procesamiento)
            app.label_velocidad.configure(text=f"Promedio: {promedio_tiempo:.1f} seg/img")

    app.tiempo_inicio = None
    app.tiempos_procesamiento = []

    if "éxito" in mensaje.lower():
        ruta_info = app.carpeta_destino_procesada if hasattr(app, 'carpeta_destino_procesada') and app.carpeta_destino_procesada else app.carpeta_destino
        formato = getattr(app, 'formato_actual', 'csv')
        extension = '.xls' if formato == 'xls' else '.csv'
        nombre_archivo = f'Resultados_Totales_Bichos{extension}'
        mensaje_formato = "XLS" if formato == 'xls' else "CSV"
        
        message = (
            f"Resultados y fotos guardados en:\n{ruta_info}\n\n"
            f"Archivo principal: {nombre_archivo}\n"
            f"Archivos individuales: resultados_individuales/\n"
            f"Fotos procesadas: fotos_procesadas/\n"
        )
        if getattr(app, 'carpeta_binaria', None):
            message += f"Carpeta binaria: {os.path.basename(app.carpeta_binaria)}/\n"
        message += f"\nFormato de salida: {mensaje_formato}"

        messagebox.showinfo(
            "Procesamiento completado",
            message
        )
