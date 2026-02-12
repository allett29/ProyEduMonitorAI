#!/usr/bin/env python
# -*- coding: utf-8 -*-
# generar_audios.py
# Script para generar archivos de audio de alertas

"""
Este script genera los archivos de audio necesarios para las alertas
del sistema de monitoreo de atención.

Uso:
1. Instalar dependencias: pip install gtts
2. Ejecutar: python generar_audios.py
3. Los archivos se crearán en: static/sounds/
"""

import sys
import io

# Configurar salida UTF-8 para Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

try:
    from gtts import gTTS
    import os
    
    # Crear carpeta si no existe
    sounds_dir = 'static/sounds'
    os.makedirs(sounds_dir, exist_ok=True)
    
    # Definir mensajes de alerta
    mensajes = {
        'alerta_amarilla.mp3': 'Primer aviso de falta de atención',
        'alerta_naranja.mp3': 'Segundo aviso de falta de atención',
        'alerta_roja.mp3': 'Tercer aviso, alerta crítica. Notificación enviada al profesor'
    }
    
    print("🔊 Generando archivos de audio...")
    print("-" * 50)
    
    # Generar cada archivo
    for archivo, texto in mensajes.items():
        ruta_completa = os.path.join(sounds_dir, archivo)
        
        try:
            tts = gTTS(text=texto, lang='es', slow=False)
            tts.save(ruta_completa)
            print(f"✅ Creado: {archivo}")
            print(f"   Texto: \"{texto}\"")
        except Exception as e:
            print(f"❌ Error al crear {archivo}: {str(e)}")
    
    print("-" * 50)
    print("✅ Proceso completado")
    print(f"📁 Archivos guardados en: {sounds_dir}/")
    
    # Verificar archivos creados
    print("\n📋 Archivos creados:")
    for archivo in os.listdir(sounds_dir):
        ruta = os.path.join(sounds_dir, archivo)
        tamaño = os.path.getsize(ruta) / 1024  # KB
        print(f"   • {archivo} ({tamaño:.1f} KB)")

except ImportError:
    print("❌ Error: La librería 'gtts' no está instalada")
    print("\n📦 Instalar con: pip install gtts")
    print("\nO usar archivos de audio existentes:")
    print("   1. Buscar archivos MP3 cortos (2-3 segundos)")
    print("   2. Renombrar a:")
    print("      - alerta_amarilla.mp3")
    print("      - alerta_naranja.mp3")
    print("      - alerta_roja.mp3")
    print("   3. Copiar a: static/sounds/")

except Exception as e:
    print(f"❌ Error inesperado: {str(e)}")

