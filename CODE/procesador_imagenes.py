"""
PROCESADOR DE IMÁGENES - Módulo de análisis de insectos
========================================================
Este módulo contiene la lógica principal de procesamiento de imágenes para
detectar y analizar insectos en fotografías. Utiliza OpenCV para procesamiento
de visión por computadora y NumPy para operaciones numéricas.

FUNCIONAMIENTO GENERAL:
1. Convierte imagen BGR a escala de grises
2. Aplica filtro Gaussiano para reducir ruido
3. Aplica threshold para crear imagen binaria
4. Aplica márgenes y operaciones morfológicas
5. Detecta contornos (insectos)
6. Calcula propiedades geométricas de cada insecto
7. Retorna imagen procesada con anotaciones
"""

import cv2
import numpy as np

ESCALA_MM_PX = 10 / 236.5132

def analizar_imagen(imagen_bgr, umbral_min, umbral_max, area_minima, nivel_blur, margenes_pct, usar_adaptativo=False, id_inicio=1):
    """
    Analiza una imagen para detectar y caracterizar insectos.
    
    Parámetros:
    -----------
    imagen_bgr : np.ndarray
        Imagen en formato BGR cargada en memoria RAM
    umbral_min : int
        Valor mínimo de intensidad para threshold (0-255)
    umbral_max : int
        Valor máximo de intensidad para threshold (0-255)
    area_minima : float
        Área mínima en mm² para considerar un objeto como insecto
    nivel_blur : int
        Nivel de suavizado Gaussiano (0-15). Mayor = más suavizado
    margenes_pct : tuple(int, int, int, int)
        Márgenes de recorte en porcentaje: (izq, der, sup, inf)
    usar_adaptativo : bool
        Si es True, se usa un umbral adaptativo en lugar de un rango fijo.
    id_inicio : int
        ID inicial para numerar los insectos detectados

    Retorna:
    --------
    tuple: (imagen_procesada, datos_bichos, binaria)
        - imagen_procesada: Imagen con contornos e IDs dibujados
        - datos_bichos: Lista de diccionarios con propiedades de cada insecto
        - binaria: imagen de máscara binaria usada para el análisis
    """
    if imagen_bgr is None:
        return None, []

    imagen = imagen_bgr.copy()
    
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    h, w = gris.shape

    kernel_size = int(nivel_blur) * 2 + 1 
    if kernel_size > 1:
        gris = cv2.GaussianBlur(gris, (kernel_size, kernel_size), 0)

    if usar_adaptativo:
        # Umbral adaptativo para imágenes con iluminación desigual
        bloque = 11 if w >= 11 else 3
        if bloque % 2 == 0:
            bloque += 1
        binaria = cv2.adaptiveThreshold(gris, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                        cv2.THRESH_BINARY, bloque, 2)
    else:
        binaria = cv2.inRange(gris, umbral_min, umbral_max)
    
    m_izq, m_der, m_sup, m_inf = margenes_pct
    x1 = int(w * (m_izq / 100.0))
    x2 = int(w * (1.0 - (m_der / 100.0)))
    y1 = int(h * (m_sup / 100.0))
    y2 = int(h * (1.0 - (m_inf / 100.0)))
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    
    # Clipear a los límites de la imagen
    x1, x2 = max(0, x1), min(w - 1, x2)
    y1, y2 = max(0, y1), min(h - 1, y2)
    
    # Asegurar que hay espacio válido
    if x1 >= x2 or y1 >= y2:
        x1, y1 = 0, 0
        x2, y2 = w - 1, h - 1

    mascara = np.zeros_like(binaria)
    puntos_np = np.array([[[x1, y1], [x2, y1], [x2, y2], [x1, y2]]], np.int32)
    cv2.fillPoly(mascara, puntos_np, 255)
    
    binaria = cv2.bitwise_and(binaria, mascara)
    kernel_morf = np.ones((3,3), np.uint8)
    binaria = cv2.morphologyEx(binaria, cv2.MORPH_CLOSE, kernel_morf)

    contornos, _ = cv2.findContours(binaria, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    datos_bichos = []
    id_actual = id_inicio
    
    for c in contornos:
        area_px = cv2.contourArea(c)
        area_mm2 = area_px * (ESCALA_MM_PX ** 2)

        if area_mm2 >= area_minima:
            rect = cv2.minAreaRect(c)
            ancho, alto = rect[1]
            feret_mm = max(ancho, alto) * ESCALA_MM_PX
            
            perimetro_px = cv2.arcLength(c, True)
            perimetro_mm = perimetro_px * ESCALA_MM_PX
            
            mascara_bicho = np.zeros_like(gris)
            cv2.drawContours(mascara_bicho, [c], -1, 255, -1)
            pixels_bicho = gris[mascara_bicho == 255]
            densidad_integrada = float(np.mean(pixels_bicho)) if len(pixels_bicho) > 0 else 0
            
            datos_bichos.append({
                "area": round(area_mm2, 3),
                "feret": round(feret_mm, 3),
                "perimeter": round(perimetro_mm, 3),
                "densidad_integrada": round(densidad_integrada, 3)
            })
            
            cv2.drawContours(imagen, [c], -1, (0, 255, 0), 2)
            
            M = cv2.moments(c)
            if M["m00"] != 0:
                cX = int(M["m10"] / M["m00"])
                cY = int(M["m01"] / M["m00"])
            else:
                cX, cY = int(rect[0][0]), int(rect[0][1])
                
            cv2.putText(imagen, str(id_actual), (cX, cY), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
            id_actual += 1

    # Las líneas de recorte ahora se dibujan en el canvas (app.py) con transformaciones de zoom/paneo
    # para garantizar que sean siempre visibles
    return imagen, datos_bichos, binaria