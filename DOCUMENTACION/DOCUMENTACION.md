# 📖 DOCUMENTACIÓN - Analizador de Bichos

## 📋 Tabla de Contenidos
1. [Descripción General](#descripción-general)
2. [Requisitos e Instalación](#requisitos-e-instalación)
3. [Arquitectura del Sistema](#arquitectura-del-sistema)
4. [Módulos](#módulos)
5. [Guía de Uso](#guía-de-uso)
6. [Parámetros de Configuración](#parámetros-de-configuración)
7. [Sistema de Excepciones JSON](#sistema-de-excepciones-json)
8. [Estructura de Salida](#estructura-de-salida)
9. [API de Funciones Principales](#api-de-funciones-principales)

---

## 🎯 Descripción General

**Analizador de Bichos** es una aplicación de escritorio para detección, análisis y cuantificación automática de insectos en imágenes digitales. Está diseñada específicamente para investigación entomológica y permite procesar grandes volúmenes de imágenes de forma eficiente.

### Características Principales

- ✅ **Interfaz gráfica moderna** con tema claro/oscuro adaptativo
- 🖼️ **Vista previa interactiva** con zoom y paneo precisos
- ⚙️ **Ajuste en tiempo real** de parámetros de detección
- 📦 **Procesamiento en lote** de múltiples imágenes simultáneamente
- 🔧 **Sistema de excepciones JSON** para aplicar parámetros específicos por imagen
- 💾 **Exportación automática** a CSV y imágenes procesadas
- ⏸️ **Control de procesamiento** con pausa, reanudación y detención

---

## 📦 Requisitos e Instalación

### Dependencias

```
customtkinter==5.2.2       # Interfaz gráfica moderna
numpy==2.4.3               # Operaciones numéricas
opencv-python==4.13.0.92   # Procesamiento de imágenes
pillow==12.1.1             # Manejo de formatos de imagen
darkdetect==0.8.0          # Detección de tema del sistema
packaging==26.0            # Utilidades de empaquetado
```

### Instalación

1. **Clonar o descargar** el repositorio
2. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Ejecutar la aplicación**:
   ```bash
   python main.py
   ```

---

## 🏗️ Arquitectura del Sistema

### Estructura de Carpetas

```
Bichos_Main/
├── main.py                    # Aplicación principal con interfaz gráfica
├── procesador_imagenes.py     # Módulo de procesamiento de imágenes
├── requirements.txt           # Dependencias del proyecto
└── DOCUMENTACION.md           # Este archivo
```

### Flujo de Datos

```
┌─────────────────────────────────────────────────────────────┐
│              USUARIO DEFINE PARÁMETROS                     │
│    (Threshold, Área, Suavizado, Márgenes)                 │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│         CARGA DE IMÁGENES DESDE CARPETA ORIGEN             │
│          (PNG, JPG, JPEG, TIF soportados)                 │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│     PROCESAMIENTO DE IMAGEN                               │
│  1. Conversión a escala de grises                          │
│  2. Aplicación de filtro Gaussiano (suavizado)            │
│  3. Threshold binario                                     │
│  4. Recorte de márgenes                                   │
│  5. Operaciones morfológicas                              │
│  6. Detección de contornos (bichos)                       │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│      ANÁLISIS DE CADA CONTORNO DETECTADO                  │
│  • Cálculo de área (en mm²)                               │
│  • Medición de diámetro Feret (máx. distancia)           │
│  • Asignación de ID único                                │
│  • Dibujado en imagen                                    │
└────────────────┬────────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────────┐
│           GENERACIÓN DE SALIDA                            │
│  • Imagen procesada con detecciones marcadas              │
│  • CSV individual con datos de la imagen                 │
│  • Actualización de CSV maestro                          │
└────────────────────────────────────────────────────────────┘
```

---

## 📚 Módulos

### 1. `main.py` - Aplicación Principal

**Responsabilidades:**
- Gestión de la interfaz gráfica (GUI)
- Interacción con el usuario
- Coordinación del procesamiento
- Gestión del sistema de excepciones JSON

**Clase Principal:**
- `AplicacionBichos(ctk.CTk)`: Ventana principal de la aplicación

---

### 2. `procesador_imagenes.py` - Procesamiento de Imágenes

**Responsabilidades:**
- Algoritmo de detección de insectos
- Cálculo de métricas (área, Feret)
- Procesamiento de imágenes en memoria

**Funciones Principales:**
- `analizar_imagen()`: Procesa una imagen y detecta insectos

---

## 🖥️ Guía de Uso

### Inicio Rápido

1. **Inicia la aplicación**: 
   ```bash
   python main.py
   ```

2. **Configura las carpetas**:
   - Click en "**1. Carpeta Imágenes**" → selecciona carpeta con imágenes
   - Click en "**2. Carpeta Resultados**" → selecciona carpeta de salida

3. **Ajusta los parámetros** (Pestaña "General"):
   - **Threshold Mín/Máx**: Rango de valores de intensidad (0-255)
   - **Suavizado/Ruido**: Reduce ruido en la imagen (0-15)
   - **Área Mínima**: Tamaño mínimo de bichos a detectar (mm²)
   - **Márgenes**: Porcentaje de recorte en cada lado (0-50%)

4. **Previsualiza**:
   - Click en "**Cargar Imágenes**"
   - Navega con "< Anterior" / "Siguiente >"
   - Usa rueda del ratón para zoom
   - Arrastra con el ratón para paneo
   - Doble-click para ajustar vista

5. **Procesa**:
   - Click en "**▶ Iniciar Procesado de Todo**"
   - Puedes pausar (⏸) o detener (⏹)
   - Se generarán resultados automáticamente

### Uso de Excepciones JSON

1. Accede a la pestaña "**Excepciones JSON**"
2. Crea archivos JSON con parámetros específicos por imagen
3. Click en "**Cargar JSONs de Excepciones**"
4. Los parámetros especiales se aplicarán automáticamente

---

## ⚙️ Parámetros de Configuración

### Threshold (Umbral)

- **Rango**: 0 - 255
- **Predeterminado**: Mín=0, Máx=120
- **Descripción**: Define qué intensidades de píxel se consideran parte del bicho
- **Recomendación**: 
  - Aumentar máximo si se detectan bichos incompletos
  - Disminuir mínimo si hay demasiado ruido

### Suavizado / Ruido

- **Rango**: 0 - 15
- **Predeterminado**: 2
- **Descripción**: Nivel de filtro Gaussiano (suaviza la imagen)
- **Recomendación**:
  - Aumentar si hay mucho ruido digitalizador (>5)
  - Disminuir si los bordes se desdibujan

### Área Mínima

- **Unidad**: mm²
- **Predeterminado**: 0.5
- **Descripción**: Tamaño mínimo de objetos a detectar
- **Recomendación**: Aumentar para ignorar partículas de polvo

### Márgenes (Recorte de Bordes)

- **Rango**: 0% - 50%
- **Predeterminado**: 5% cada lado
- **Descripción**: Porcentaje de imagen a ignorar en cada borde
- **Tipos**:
  - **Superior**: Recorta desde arriba
  - **Inferior**: Recorta desde abajo
  - **Izquierdo**: Recorta desde izquierda
  - **Derecho**: Recorta desde derecha

---

## 🔧 Sistema de Excepciones JSON

### ¿Qué son las excepciones?

Permiten usar parámetros diferentes para imágenes específicas, dentro del lote. Útil cuando ciertas fotos tienen iluminación diferente o características especiales.

### Formato del Archivo JSON

```json
{
    "archivo_objetivo": "foto_problematica.jpg",
    "u_min": 10,
    "u_max": 150,
    "area": 1.0,
    "blur": 3,
    "m_izq": 10,
    "m_der": 10,
    "m_sup": 5,
    "m_inf": 5
}
```

### Campos Obligatorios

| Campo | Tipo | Descripción |
|-------|------|-------------|
| `archivo_objetivo` | string | Nombre exacto del archivo (ej: "foto.jpg") |
| `u_min` | int | Threshold mínimo (0-255) |
| `u_max` | int | Threshold máximo (0-255) |
| `area` | float | Área mínima en mm² |
| `blur` | int | Nivel de suavizado (0-15) |
| `m_izq` | int | Margen izquierdo (0-50) |
| `m_der` | int | Margen derecho (0-50) |
| `m_sup` | int | Margen superior (0-50) |
| `m_inf` | int | Margen inferior (0-50) |

### Ejemplo de Uso

1. Exporta configuración desde la interfaz:
   - Ajusta parámetros para la imagen problemática
   - Click "Exportar Config" → se genera archivo JSON

2. Luego, carga los JSONs en procesamiento futuro:
   - Pestaña "Excepciones JSON"
   - Click "Cargar JSONs de Excepciones"
   - Selecciona los archivos JSON exportados

---

## 📁 Estructura de Salida

Después del procesamiento, la carpeta de destino contendrá:

```
Carpeta_Resultados/
├── fotos_procesadas/
│   ├── procesada_foto1.jpg
│   ├── procesada_foto2.jpg
│   └── ...
├── csv_individuales/
│   ├── foto1.csv
│   ├── foto2.csv
│   └── ...
└── Resultados_Totales_Bichos.csv
```

### Archivos Generados

#### Imágenes Procesadas (`fotos_procesadas/`)
- **Formato**: Imagen original con contornos dibujados
- **Marcas**: 
  - Contorno en verde
  - ID en rojo
  - Período en azul (márgenes aplicados)

#### CSVs Individuales (`csv_individuales/`)
- **Nombre**: `{nombre_original}.csv`
- **Contenido**: Datos de bichos detectados en esa imagen

**Ejemplo:**
```
Archivo,ID Bicho,Área (mm2),Diámetro Feret (mm)
foto1.jpg,1,2.45,1.89
foto1.jpg,2,3.12,2.15
foto1.jpg,3,1.78,1.45
```

#### CSV Maestro (`Resultados_Totales_Bichos.csv`)
- **Nombre**: `Resultados_Totales_Bichos.csv`
- **Contenido**: Todas las detecciones de todas las imágenes
- **IDs**: Continuidad global (no se reinician por imagen)

---

## 🔌 API de Funciones Principales

### Clase `AplicacionBichos`

#### Métodos de Interfaz

```python
def seleccionar_origen()
    """Abre diálogo para elegir carpeta de imágenes originales."""

def seleccionar_destino()
    """Abre diálogo para elegir carpeta de resultados."""

def cargar_imagenes_preview()
    """Carga lista de imágenes disponibles para previsualización."""

def mostrar_imagen_actual()
    """Muestra la imagen actual con parámetros aplicados."""

def imagen_anterior()
    """Navega a imagen anterior."""

def imagen_siguiente()
    """Navega a imagen siguiente."""
```

#### Métodos de Parámetros

```python
def obtener_parametros()
    """
    Retorna tupla: (u_min, u_max, area, blur, (m_izq, m_der, m_sup, m_inf))
    Validados y convertidos al tipo correcto.
    """

def restaurar_por_defecto()
    """Restaura todos los parámetros a valores por defecto."""

def exportar_parametros()
    """Exporta configuración actual a archivo JSON."""

def importar_parametros()
    """Importa configuración desde archivo JSON."""

def al_cambiar_parametro(event=None)
    """
    Se ejecuta cada vez que cambia un parámetro.
    Actualiza vista previa con retraso de 200ms.
    """
```

#### Métodos de Excepciones

```python
def cargar_jsons_excepciones()
    """
    Abre diálogo para seleccionar múltiples archivos JSON.
    Carga excepciones en diccionario config_especificas.
    """

def actualizar_texto_excepciones()
    """Actualiza listado visual de excepciones cargadas."""

def limpiar_excepciones()
    """Limpia todos los JSONs cargados."""
```

#### Métodos de Control Visual

```python
def hacer_zoom(event)
    """
    Maneja zoom con rueda del ratón.
    Zoom factor: 1.15x (acercar) o 0.85x (alejar).
    Límites: 0.05x a 30x.
    """

def iniciar_paneo(event)
    """Registra posición inicial para arrastre."""

def hacer_paneo(event)
    """Desplaza imagen según movimiento del ratón."""

def resetear_vista()
    """Ajusta zoom y paneo para ver imagen completa."""

def redibujar_canvas()
    """
    Renderiza la imagen en el canvas.
    Realiza recorte del área visible para eficiencia.
    """
```

#### Métodos de Procesamiento

```python
def iniciar_procesamiento()
    """Comienza procesamiento en lote de todas las imágenes."""

def procesar_siguiente()
    """Procesa un archivo y programa el siguiente recursivamente."""

def generar_csv_maestro()
    """Combina todos los CSVs individuales en uno maestro."""

def alternar_pausa()
    """Pausa o reanuda el procesamiento."""

def detener_procesamiento()
    """Detiene completamente el procesamiento."""

def finalizar_proceso(mensaje)
    """Limpia estado después de terminar procesamiento."""
```

---

### Módulo `procesador_imagenes`

#### Función Principal

```python
def analizar_imagen(imagen_bgr, umbral_min, umbral_max, 
                   area_minima, nivel_blur, margenes_pct, id_inicio=1)
    """
    Detecta insectos en una imagen y dibuja contornos.
    
    Parámetros:
        imagen_bgr (numpy.ndarray): Imagen en formato BGR (OpenCV)
        umbral_min (int): Threshold mínimo (0-255)
        umbral_max (int): Threshold máximo (0-255)
        area_minima (float): Área mínima en mm²
        nivel_blur (int): Nivel de suavizado (0-15)
        margenes_pct (tuple): (izq%, der%, sup%, inf%) - Recorte de bordes
        id_inicio (int): ID inicial para enumerar bichos (default: 1)
    
    Retorna:
        tuple: (imagen_dibujada, lista_datos_bichos)
            - imagen_dibujada: Imagen con contornos dibujados (BGR)
            - lista_datos_bichos: Lista de dicts con 'area' y 'feret' de cada bicho
    
    Ejemplo:
        >>> img = cv2.imread('foto.jpg')
        >>> result_img, bichos = analizar_imagen(
        ...     img, 10, 150, 0.5, 2, (5, 5, 5, 5)
        ... )
        >>> print(f"Detectados {len(bichos)} bichos")
        >>> for bicho in bichos:
        ...     print(f"Área: {bicho['area']} mm², Feret: {bicho['feret']} mm")
    """
```

#### Constantes

```python
ESCALA_MM_PX = 10 / 236.5132
    """Factor de conversión de píxeles a milímetros.
    Calibración: 10mm = 236.5132 píxeles en el microscopio usado."""
```

---

## 🔍 Algoritmo de Detección

### Pasos del Procesamiento

1. **Conversión a Escala de Grises**
   - Convierte imagen BGR a formato monocromático
   - Prepara para análisis de intensidad

2. **Filtro Gaussiano (Suavizado)**
   - Reduce ruido digitalizador
   - Kernel size = `2 × nivel_blur + 1`
   - Ejemplo: nivel_blur=2 → kernel 5×5

3. **Threshold Binario**
   - Convierte a blanco/negro según rango [u_min, u_max]
   - Píxeles dentro → blanco (255)
   - Píxeles fuera → negro (0)

4. **Mascara de Márgenes**
   - Recorta porcentajes especificados en bordes
   - Ignora detecciones en áreas recortadas

5. **Operaciones Morfológicas**
   - MORPH_CLOSE: Cierra huecos pequeños en objetos
   - Kernel 3×3 de unos

6. **Detección de Contornos**
   - `cv2.findContours()` con RETR_EXTERNAL
   - Encuentra bordes de cada objeto blanco

7. **Filtrado por Área**
   - Solo contornos con área ≥ area_minima (después de escalar)

8. **Análisis de Cada Contorno**
   - Área: `cv2.contourArea()` → convertir a mm²
   - Feret: máxima distancia = `max(ancho, alto)` del rectángulo mínimo
   - Centro: momento central de la región
   - ID: asignación secuencial

9. **Dibujado de Resultados**
   - Contornos en verde (espesor 2)
   - IDs en rojo en centro del bicho
   - Perímetro de márgenes en azul

---

## 📊 Calibración

### Escala de Píxeles a Milímetros

La constante `ESCALA_MM_PX = 10 / 236.5132` se obtiene de calibración:

```
Conocemos: 10 mm reales = 236.5132 píxeles
Por lo tanto: 1 píxel = 10 / 236.5132 = 0.04229 mm
              1 mm = 236.5132 / 10 = 23.65132 píxeles
```

Para **recalibrar con tu microscopio**:

1. Fotografía una regla o patrón de calibración conocido
2. Mide en píxeles la distancia en la fotografía
3. Calcula: `ESCALA_MM_PX = distancia_mm_real / distancia_px`

Ejemplo:
```python
# Si mides 50mm reales = 1200 píxeles en foto
ESCALA_MM_PX = 50 / 1200  # = 0.04167
```

---

## 🐛 Troubleshooting

### Problema: Se detectan muy pocos bichos

**Causas posibles:**
- Threshold máximo muy bajo
- Área mínima muy alta
- Suavizado excesivo que borra detalles

**Soluciones:**
- Aumentar threshold máximo (120 → 180)
- Disminuir área mínima (0.5 → 0.1)
- Reducir suavizado (2 → 1)

### Problema: Se detecta mucho ruido y falsos positivos

**Causas posibles:**
- Threshold mínimo muy bajo
- Insuficiente suavizado
- Márgenes insuficientes

**Soluciones:**
- Aumentar threshold mínimo (0 → 10-20)
- Aumentar suavizado (2 → 4-5)
- Aumentar márgenes para excluir bordes de mala calidad

### Problema: Los bichos se ven incompletos o fragmentados

**Causas posibles:**
- Threshold demasiado restrictivo
- Suavizado insuficiente causa fragmentación

**Soluciones:**
- Ampliar rango threshold (ej: 5-140 en lugar de 10-120)
- Aumentar suavizado (2 → 3)

### Problema: La aplicación es lenta

**Causas posibles:**
- Imágenes muy grandes (5000×5000+ píxeles)
- Suavizado muy alto en imágenes grandes

**Soluciones:**
- Redimensionar imágenes antes (máx: 4000×4000)
- Reducir suavizado (máx: 5 para imágenes grandes)

---

## 📝 Notas Técnicas

### Sistema de IDs

- Los IDs se asignan **secuencialmente global** a través de todo el lote
- No se reinicia por imagen
- Propiedad: `id_bicho_global`
- Incrementado cada vez que se detecta un bicho

### Memoria

- Las imágenes se cachean en RAM para mejor rendimiento
- `img_cache_bgr`: Imagen original
- `img_procesada_bgr`: Imagen procesada
- Se reutilizan durante preview y procesamiento

### Sincronización UI

- Updates del canvas son diferidos 50ms para fluidez
- Cambios de parámetros usan timer de 200ms para reducir procesamiento

### Thread-Safety

- Actualmente de un sólo thread (Tkinter no es thread-safe por defecto)
- Procesamiento en lote usa `after()` para no bloquear UI

---

## 📄 Licencia y Autoría

- **Nombre**: Analizador de Bichos
- **Versión**: 1.0
- **Descripción**: Sistema de análisis automático de imágenes entomológicas
- **Fecha**: 2026

---

## 📞 Contacto y Soporte

Para reportar bugs o sugerencias, incluya:
- Versión de Python utilizada
- Sistema operativo
- Imágenes ejemplo que caussan problemas
- Estado de parámetros cuando falló

---

**Última actualización**: 18 de Marzo de 2026
