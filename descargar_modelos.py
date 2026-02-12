"""
Script para descargar los modelos de Face-API.js necesarios para la detección de emociones.
"""
import os
import sys
import urllib.request
from pathlib import Path

# Configurar encoding UTF-8 para Windows
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / 'static' / 'models'

# URLs de los modelos desde el repositorio oficial de Face-API.js
MODELS = {
    'tiny_face_detector_model-weights_manifest.json': 'https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/tiny_face_detector_model-weights_manifest.json',
    'tiny_face_detector_model-shard1': 'https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/tiny_face_detector_model-shard1',
    'face_expression_model-weights_manifest.json': 'https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/face_expression_model-weights_manifest.json',
    'face_expression_model-shard1': 'https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/face_expression_model-shard1',
    'face_landmark_68_model-weights_manifest.json': 'https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/face_landmark_68_model-weights_manifest.json',
    'face_landmark_68_model-shard1': 'https://raw.githubusercontent.com/justadudewhohacks/face-api.js/master/weights/face_landmark_68_model-shard1',
}

def descargar_modelos():
    """Descarga los modelos de Face-API.js necesarios."""
    # Crear directorio si no existe
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    
    print(f"Descargando modelos a: {MODELS_DIR}")
    
    for nombre_archivo, url in MODELS.items():
        archivo_path = MODELS_DIR / nombre_archivo
        
        if archivo_path.exists():
            print(f"[OK] {nombre_archivo} ya existe, omitiendo...")
            continue
        
        try:
            print(f"Descargando {nombre_archivo}...")
            urllib.request.urlretrieve(url, archivo_path)
            print(f"[OK] {nombre_archivo} descargado correctamente")
        except Exception as e:
            print(f"[ERROR] Error al descargar {nombre_archivo}: {e}")
    
    print("\n¡Descarga completada!")
    print(f"Los modelos están en: {MODELS_DIR}")

if __name__ == '__main__':
    descargar_modelos()

