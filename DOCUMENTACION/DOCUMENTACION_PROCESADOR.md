# 📖 DOCUMENTACIÓN - Módulo Procesador de Imágenes

## 📋 Tabla de Contenidos
1. [Visión General](#visión-general)
2. [Función Principal](#función-principal)
3. [Algoritmo Paso a Paso](#algoritmo-paso-a-paso)
4. [Estructura de Datos](#estructura-de-datos)
5. [Ejemplos de Uso](#ejemplos-de-uso)
6. [Parámetros Detallados](#parámetros-detallados)
7. [Optimizaciones y Notas](#optimizaciones-y-notas)

---

## 🎯 Visión General

El módulo `procesador_imagenes.py` es responsable de todo el procesamiento de imágenes. Su función principal es detectar insectos en imágenes digitales usando técnicas de procesamiento de imágenes clásicas (OpenCV).

### Tecnologías Utilizadas

| Librería | Versión | Uso |
|----------|---------|-----|
| **OpenCV (cv2)** | 4.13.0.92 | Procesamiento de imágenes y detección de contornos |
| **NumPy** | 2.4.3 | Operaciones numéricas y creación de matrices |

### Flujo de Procesamiento

```
Imagen RGB/BGR
     ↓
Conversión a Escala de Grises
     ↓
Suavizado Gaussiano (reducir ruido)
     ↓
Threshold Binario (blanco/negro)
     ↓
Aplicar Máscara de Márgenes (recorte)
     ↓
Operaciones Morfológicas (cerrar huecos)
     ↓
Detección de Contornos
     ↓
Filtrado por Área Mínima
     ↓
Cálculo de Métricas (área, Feret)
     ↓
Dibujado de Resultados
     ↓
Retornar Imagen + Datos
```

---

## 🔌 Función Principal

### `analizar_imagen()`

```python
def analizar_imagen(imagen_bgr, umbral_min, umbral_max, area_minima, 
                   nivel_blur, margenes_pct, id_inicio=1):
    """
    Detecta insectos en una imagen y genera imagen con contornos dibujados.
    
    Args:
        imagen_bgr (numpy.ndarray): 
            Imagen en formato BGR (OpenCV estándar)
            Shape: (altura, ancho, 3)
            dtype: uint8
            
        umbral_min (int):
            Valor mínimo de threshold (0-255)
            Píxeles con intensidad < umbral_min se ignoran
            Rango típico: 0-50
            
        umbral_max (int):
            Valor máximo de threshold (0-255)
            Píxeles con intensidad > umbral_max se ignoran
            Rango típico: 100-200
            
        area_minima (float):
            Área mínima en mm² para considerar un objeto como bicho
            Ignora objetos más pequeños (ruido)
            Rango típico: 0.1-5.0
            
        nivel_blur (int):
            Nivel de suavizado Gaussiano (0-15)
            0 = sin suavizado
            kernel_size = 2*nivel_blur + 1
            Ejemplos:
                nivel_blur=0 → kernel 1×1 (sin efecto)
                nivel_blur=1 → kernel 3×3
                nivel_blur=2 → kernel 5×5
                nivel_blur=5 → kernel 11×11
            
        margenes_pct (tuple):
            Recorte de bordes en porcentajes (izq%, der%, sup%, inf%)
            Ejemplo: (5, 5, 10, 10) recorta 5% izq/der, 10% sup/inf
            Rango: 0-50 para cada valor
            Propósito: Excluir artefactos de bordes de mala calidad
            
        id_inicio (int, opcional):
            ID inicial para enumerar bichos (default: 1)
            Permite continuidad de IDs entre procesimientos
            
    Returns:
        tuple: (imagen_resultado, lista_datos_bichos)
        
        imagen_resultado (numpy.ndarray):
            Imagen procesada con contornos dibujados
            Format BGR (compatible con OpenCV)
            Elementos dibujados:
                - Contornos: verde (0, 255, 0), espesor 2px
                - IDs: rojo (0, 0, 255), fuente SIMPLEX
                - Perímetro márgenes: azul (255, 0, 0), espesor 2px
            None si la entrada es inválida
            
        lista_datos_bichos (list):
            Lista de diccionarios, uno por bicho detectado
            Diccionario:
                {
                    'area': float,    # Área en mm²
                    'feret': float    # Diámetro Feret en mm
                }
            Lista vacía si no hay bichos detectados
            
    Raises:
        None (maneja errores internamente)
        
    Ejemplos:
        >>> import cv2
        >>> img = cv2.imread('foto.jpg')
        >>> resultado, bichos = analizar_imagen(
        ...     img, 
        ...     umbral_min=10,
        ...     umbral_max=150,
        ...     area_minima=0.5,
        ...     nivel_blur=2,
        ...     margenes_pct=(5, 5, 5, 5)
        ... )
        >>> 
        >>> if resultado is not None:
        ...     cv2.imwrite('resultado_procesado.jpg', resultado)
        ...     print(f'Detectados {len(bichos)} bichos')
        ...     for i, bicho in enumerate(bichos, 1):
        ...         print(f'Bicho {i}: {bicho["area"]:.2f} mm² (Feret: {bicho["feret"]:.2f} mm)')
    """
```

---

## 🔬 Algoritmo Paso a Paso

### Paso 1: Validación de Entrada

```python
if imagen_bgr is None:
    return None, []
```

**Responsabilidad**: Asegurar que la imagen fue cargada correctamente
- Si `None`, retorna estado de error

---

### Paso 2: Copiar Imagen (Preservar Original)

```python
imagen = imagen_bgr.copy()
gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
h, w = gris.shape
```

**Responsabilidad**: 
- Crear copia para no modificar original
- Convertir a escala de grises para procesamiento
- Obtener dimensiones para cálculos posteriores

**Formato**:
- Input: Imagen BGR (canales B, G, R)
- Output: Imagen monocromática (1 canal, valores 0-255)

---

### Paso 3: Filtro Gaussiano (Suavizado)

```python
kernel_size = int(nivel_blur) * 2 + 1 
if kernel_size > 1:
    gris = cv2.GaussianBlur(gris, (kernel_size, kernel_size), 0)
```

**Responsabilidad**: Reducir ruido digitalizador

**Parámetros**:
- `kernel_size`: Tamaño de filtro debe ser impar
- `sigma=0`: OpenCV calcula automáticamente

**Ejemplos de kernel**:

```
nivel_blur=0 → 1x1   (sin efecto, solo copia)
nivel_blur=1 → 3x3   (suavizado leve)
nivel_blur=2 → 5x5   (suavizado medio)
nivel_blur=3 → 7x7   (suavizado fuerte)
nivel_blur=5 → 11x11 (suavizado muy fuerte)
```

**Efecto Visual**:
```
Original: [10,200, 50,190, 30,210, 70,195]
Blur 3x3: [120, 150, 110, ...]  ← Más suave
```

---

### Paso 4: Threshold Binario

```python
binaria = cv2.inRange(gris, umbral_min, umbral_max)
```

**Responsabilidad**: Convertir imagen de grises a blanco/negro

**Lógica**:
```
for cada píxel p:
    if umbral_min <= valor_gris(p) <= umbral_max:
        píxel_resultado = 255 (BLANCO)
    else:
        píxel_resultado = 0 (NEGRO)
```

**Ejemplo**:
```
Escala de grises: [50, 120, 160, 90, 200]
umbral_min=100, umbral_max=180

Resultado:      [0,  255,  255, 0,   0]
                     ↑    ↑
                   dentro de rango
```

---

### Paso 5: Cálculo de Márgenes

```python
m_izq, m_der, m_sup, m_inf = margenes_pct
x1 = int(w * (m_izq / 100.0))
x2 = int(w * (1.0 - (m_der / 100.0)))
y1 = int(h * (m_sup / 100.0))
y2 = int(h * (1.0 - (m_inf / 100.0)))
```

**Responsabilidad**: Definir área rectangular válida

**Ejemplo Visual** (imagen 100×100, márgenes 10% cada lado):
```
        20 píx          60 píx        20 píx
      ←─────────────────────────────────→
    0                                      100
    ┌──────────────────────────────────────┐
    │ ████ DESCARTADO LEFT ████            │ 10%
    │ ████  ┌──────────────────────┐  ████ │
    │ ████  │ ÁREA VÁLIDA (60×60)  │  ████ │
    │ ████  │ x: 20..80            │  ████ │
    │ ████  │ y: 10..90            │  ████ │
    │       └──────────────────────┘       │
    │ ████ DESCARTADO RIGHT ████           │ 10%
    └──────────────────────────────────────┘
    
    Cálculo:
    m_izq=10%  → x1 = 100 * (10/100) = 10
    m_der=10%  → x2 = 100 * (1 - 10/100) = 90
    m_sup=10%  → y1 = 100 * (10/100) = 10
    m_inf=10%  → y2 = 100 * (1 - 10/100) = 90
```

---

### Paso 6: Aplicar Máscara de Márgenes

```python
mascara = np.zeros_like(binaria)
puntos_np = np.array([[[x1, y1], [x2, y1], [x2, y2], [x1, y2]]], np.int32)
cv2.fillPoly(mascara, puntos_np, 255)
binaria = cv2.bitwise_and(binaria, mascara)
```

**Responsabilidad**: 
- Crear máscara rectangular
- Aplicarla para descartar píxeles fuera del área

**Visualización**:
```
Binaria original:           Máscara:              Resultado:
█ █ █ █ █ █ █ █ █         ░ ░ ░ ░ ░ ░ ░ ░ ░    ░ ░ ░ ░ ░ ░ ░ ░ ░
█ █ █ █ █ █ █ █ █         ░ ░ ░ ░ ░ ░ ░ ░ ░    ░ ░ ░ ░ ░ ░ ░ ░ ░
█ ░ █ ░ █ ░ █ ░ █    AND   ░ █ █ █ █ █ █ █ ░ =  ░ ░ █ ░ █ ░ █ ░ ░
█ █ █ █ █ █ █ █ █         ░ █ █ █ █ █ █ █ ░    ░ █ █ █ █ █ █ █ ░
█ ░ █ ░ █ ░ █ ░ █         ░ █ █ █ █ █ █ █ ░    ░ ░ █ ░ █ ░ █ ░ ░
█ █ █ █ █ █ █ █ █         ░ ░ ░ ░ ░ ░ ░ ░ ░    ░ ░ ░ ░ ░ ░ ░ ░ ░
█ █ █ █ █ █ █ █ █         ░ ░ ░ ░ ░ ░ ░ ░ ░    ░ ░ ░ ░ ░ ░ ░ ░ ░
```

---

### Paso 7: Operaciones Morfológicas

```python
kernel_morf = np.ones((3,3), np.uint8)
binaria = cv2.morphologyEx(binaria, cv2.MORPH_CLOSE, kernel_morf)
```

**Responsabilidad**: Cerrar huecos pequeños dentro de objetos

**Operación MORPH_CLOSE**:
- Dilatación seguida de erosión
- Rellena grietas pequeñas
- Mejora conectividad de objetos

**Ejemplo Visual**:
```
Antes:              Después:
█ █ ░ █             █ █ █ █
█ ░ ░ █             █ █ █ █
█ █ ░ █    CLOSE    █ █ █ █
█ █ █ █             █ █ █ █
```

---

### Paso 8: Detección de Contornos

```python
contornos, _ = cv2.findContours(binaria, cv2.RETR_EXTERNAL, 
                                cv2.CHAIN_APPROX_SIMPLE)
```

**Responsabilidad**: Encontrar bordes de cada objeto blanco

**Parámetros**:
- `RETR_EXTERNAL`: Solo contornos exteriores (ignora agujeros internos)
- `CHAIN_APPROX_SIMPLE`: Comprime contornos (menos puntos, mais eficiente)

**Retorna**: 
- Lista de contornos (cada uno es array de coordenadas)
- Jerarquía (ignorada con `_`)

---

### Paso 9: Procesamiento de Cada Contorno

```python
for c in contornos:
    area_px = cv2.contourArea(c)
    area_mm2 = area_px * (ESCALA_MM_PX ** 2)
    
    if area_mm2 >= area_minima:
        # ... procesar este bicho
```

**Responsabilidad**:
- Calcular área de cada contorno
- Convertir a mm²
- Filtrar por tamaño mínimo

**Conversión de Área**:
```
área_píxeles = 1000 píx²
ESCALA_MM_PX = 0.04229 mm/píx
área_mm² = 1000 × (0.04229)² = 1000 × 0.001788 = 1.788 mm²
```

---

### Paso 10: Cálculo de Métricas

```python
rect = cv2.minAreaRect(c)
ancho, alto = rect[1]
feret_mm = max(ancho, alto) * ESCALA_MM_PX
```

**Responsabilidad**: Calcular diámetro Feret (máximo diámetro)

**Feret**:
- Máxima distancia entre 2 puntos en el contorno
- En práctica: `max(ancho, alto)` del rectángulo mínimo rotado
- Unidad: milímetros

---

### Paso 11: Cálculo de Centro

```python
M = cv2.moments(c)
if M["m00"] != 0:
    cX = int(M["m10"] / M["m00"])
    cY = int(M["m01"] / M["m00"])
else:
    cX, cY = int(rect[0][0]), int(rect[0][1])
```

**Responsabilidad**: Encontrar coordenadas del centro

**Fórmula**:
```
Centro X = (momento (1,0)) / (momento (0,0))
Centro Y = (momento (0,1)) / (momento (0,0))

Donde momento(p,q) = suma de x^p * y^q * valor_píxel
```

**Fallback**: Si momentos fallan (contorno degenerado), usar centro del rectángulo

---

### Paso 12: Dibujado de Resultados

```python
cv2.drawContours(imagen, [c], -1, (0, 255, 0), 2)
cv2.putText(imagen, str(id_actual), (cX, cY), 
           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
```

**Responsabilidad**: Marcar visualmente los bichos detectados

**Colores (formato BGR)**:
- Contornos: `(0, 255, 0)` = Verde
- IDs: `(0, 0, 255)` = Rojo
- Perímetro márgenes: `(255, 0, 0)` = Azul

---

### Paso 13: Almacenamiento de Datos

```python
datos_bichos.append({
    "area": round(area_mm2, 3),
    "feret": round(feret_mm, 3)
})
id_actual += 1
```

**Responsabilidad**: Acumular datos para retorno

**Precisión**: 3 decimales (precisión típica de medición)

---

### Paso 14: Dibujar Perímetro de Márgenes

```python
cv2.polylines(imagen, puntos_np, isClosed=True, 
             color=(255, 0, 0), thickness=2)
```

**Responsabilidad**: Mostrar visualmente el área válida (para debugging)

---

### Paso 15: Retorno

```python
return imagen, datos_bichos
```

**Retorna**:
- Imagen procesada con todos los dibujados
- Lista de diccionarios con datos de bichos

---

## 📊 Estructura de Datos

### Imagen BGR

```
numpy.ndarray de forma (altura, ancho, 3)
dtype: uint8 (valores 0-255)

Canales:
- Canal 0: Azul (Blue)
- Canal 1: Verde (Green)  
- Canal 2: Rojo (Red)

Acceso de píxel:
valor = imagen[y, x, canal]  # ¡Nota: y primero, luego x!

Ejemplo:
imagen[10, 20, 0]  → Valor azul en (x=20, y=10)
```

### Diccionario de Bicho

```python
{
    "area": 2.456,      # mm² (float, 3 decimales)
    "feret": 1.892      # mm (float, 3 decimales)
}
```

### Lista de Contornos

```python
[
    contorno1,  # numpy.ndarray de coordenadas [[x1,y1], [x2,y2], ...]
    contorno2,
    contorno3,
    ...
]
```

---

## 💡 Ejemplos de Uso

### Ejemplo 1: Uso Básico

```python
import cv2
import procesador_imagenes as proc

# Cargar imagen
img = cv2.imread('muestra.jpg')

# Procesar
resultado, bichos = proc.analizar_imagen(
    img,
    umbral_min=10,
    umbral_max=150,
    area_minima=0.5,
    nivel_blur=2,
    margenes_pct=(5, 5, 5, 5)
)

# Guardar resultado
if resultado is not None:
    cv2.imwrite('resultado.jpg', resultado)
    print(f"Detectados: {len(bichos)} bichos")
```

### Ejemplo 2: Procesar Múltiples Imágenes

```python
import os
import cv2
import procesador_imagenes as proc

carpeta = './imagenes'
for archivo in os.listdir(carpeta):
    if archivo.lower().endswith(('.jpg', '.png')):
        ruta = os.path.join(carpeta, archivo)
        img = cv2.imread(ruta)
        
        resultado, bichos = proc.analizar_imagen(
            img, 10, 150, 0.5, 2, (5, 5, 5, 5)
        )
        
        if resultado is not None:
            print(f"{archivo}: {len(bichos)} bichos")
            for bicho in bichos:
                print(f"  Área: {bicho['area']} mm², "
                      f"Feret: {bicho['feret']} mm")
```

### Ejemplo 3: Parámetros Personalizados por Imagen

```python
import cv2
import procesador_imagenes as proc

configs = {
    'muestra1.jpg': (5, 120, 0.5, 2, (5, 5, 5, 5)),
    'muestra2.jpg': (10, 150, 1.0, 3, (10, 10, 10, 10)),
    'muestra3.jpg': (0, 200, 0.1, 1, (0, 0, 0, 0)),
}

for archivo, (u_min, u_max, area, blur, margenes) in configs.items():
    img = cv2.imread(archivo)
    resultado, bichos = proc.analizar_imagen(
        img, u_min, u_max, area, blur, margenes
    )
    print(f"{archivo}: {len(bichos)} bichos")
```

### Ejemplo 4: Procesamiento con IDs Continuos

```python
import cv2
import procesador_imagenes as proc

id_global = 1
for archivo in ['foto1.jpg', 'foto2.jpg', 'foto3.jpg']:
    img = cv2.imread(archivo)
    resultado, bichos = proc.analizar_imagen(
        img, 10, 150, 0.5, 2, (5, 5, 5, 5),
        id_inicio=id_global
    )
    
    # Los IDs en resultado estarán numerados continuamente
    cv2.imwrite(f'resultado_{archivo}', resultado)
    
    # Actualizar ID para siguiente imagen
    id_global += len(bichos)
```

---

## ⚙️ Parámetros Detallados

### ESCALA_MM_PX

```python
ESCALA_MM_PX = 10 / 236.5132  # ≈ 0.04229
```

**Función**: Convierte píxeles a milímetros

**Origen**: Calibración de microscopio
- En la cámara/macro usada: 10 mm reales = 236.5132 píxeles

**Uso**:
```python
area_mm2 = area_pixeles * (ESCALA_MM_PX ** 2)
distancia_mm = distancia_pixeles * ESCALA_MM_PX
```

**Para Recalibrar**:

1. Toma foto de regla o patrón de 1 cm (10 mm)
2. Mide píxeles en la foto
3. Actualiza:
   ```python
   ESCALA_MM_PX = 10 / tu_medida_en_pixeles
   ```

---

## 🚀 Optimizaciones y Notas

### Performance

**Operaciones Costosas**:
1. `cv2.GaussianBlur()` - Aumentar blur es más lento
2. `cv2.findContours()` - Más contornos = más lento
3. `cv2.imwrite()` - I/O a disco es lento (mayor tiempo de procesamiento)

**Optimizaciones Implementadas**:
- Suavizado solo si `nivel_blur > 0`
- Filtrado por área antes de calcular métricas
- `CHAIN_APPROX_SIMPLE` en contornos (comprime)
- Cache en RAM en lugar de I/O disco durante preview

### Consideraciones

- **La función modifica la copia**: Original nunca se altera
- **Orden de canales**: OpenCV usa BGR, no RGB
- **Thread-safety**: No hay variables globales mutables
- **Validación**: Retorna `(None, [])` en errores, no excepciones

### Ajustes Recomendados por Caso

#### Imágenes con Mucho Ruido
```python
analizar_imagen(img, 
    umbral_min=20,      # ↑ Aumentar mínimo
    umbral_max=120,
    area_minima=1.0,    # ↑ Aumentar área mínima
    nivel_blur=5,       # ↑ Aumentar suavizado
    margenes_pct=(10, 10, 10, 10)
)
```

#### Imágenes Limpias de Alta Calidad
```python
analizar_imagen(img,
    umbral_min=5,       # ↓ Más sensible
    umbral_max=150,
    area_minima=0.1,    # ↓ Detecta más pequeños
    nivel_blur=1,       # ↓ Mínimo suavizado
    margenes_pct=(2, 2, 2, 2)
)
```

#### Imágenes Grandes (5000x5000+)
```python
# Considerar redimensionar primero:
h, w = img.shape[:2]
if w > 4000 or h > 4000:
    scale = 4000 / max(w, h)
    new_w, new_h = int(w*scale), int(h*scale)
    img = cv2.resize(img, (new_w, new_h))

# O usar bajo nivel_blur
analizar_imagen(img,
    nivel_blur=1,       # ↓ Máximo 1-2 para imágenes grandes
    ...
)
```

---

**Última actualización**: 18 de Marzo de 2026
