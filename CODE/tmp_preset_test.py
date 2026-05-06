import sys
import os
import json

sys.path.append(os.path.dirname(__file__))
from app import AplicacionBichos
from handlers.presets_handler import obtener_carpeta_presets

app = AplicacionBichos()
print('entry_u_min', hasattr(app, 'entry_u_min'))
print('slider_u_min', hasattr(app, 'slider_u_min'))
print('entry_area', hasattr(app, 'entry_area'))

carpeta = obtener_carpeta_presets()
path = os.path.join(carpeta, 'BAETIDAE.json')
print('preset', path)
if os.path.exists(path):
    with open(path, 'r', encoding='utf-8') as f:
        datos = json.load(f)
    print(datos)
else:
    print("Preset BAETIDAE.json no encontrado. Usando valores por defecto.")
    datos = {
        'u_min': 0,
        'u_max': 120,
        'blur': 2,
        'm_izq': 5,
        'm_der': 5,
        'm_sup': 5,
        'm_inf': 5,
        'area': 0.5
    }

app.al_mover_slider_u_min(datos.get('u_min', 0))
app.al_mover_slider_u_max(datos.get('u_max', 255))
app.al_mover_slider_blur(datos.get('blur', 0))
app.al_mover_slider_m_izq(datos.get('m_izq', 0))
app.al_mover_slider_m_der(datos.get('m_der', 0))
app.al_mover_slider_m_sup(datos.get('m_sup', 0))
app.al_mover_slider_m_inf(datos.get('m_inf', 0))
app.entry_area.delete(0, 'end')
app.entry_area.insert(0, str(datos.get('area', 1)))

print('u_min', app.entry_u_min.get())
print('u_max', app.entry_u_max.get())
print('blur', app.entry_blur.get())
print('m_izq', app.entry_m_izq.get())
print('m_der', app.entry_m_der.get())
print('m_sup', app.entry_m_sup.get())
print('m_inf', app.entry_m_inf.get())
print('area', app.entry_area.get())
