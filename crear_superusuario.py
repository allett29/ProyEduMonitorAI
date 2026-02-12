"""
Script para crear un superusuario de Django de forma no interactiva.
Modifica los valores de USERNAME, EMAIL y PASSWORD según tus necesidades.
"""
import os
import sys
import django

# Configurar el entorno de Django
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'emotion_project.settings')
django.setup()

from recognition.models import Usuario

# Configura estos valores
USERNAME = 'admin'
EMAIL = 'admin@example.com'
PASSWORD = 'Admin123456789!'  # Mínimo 12 caracteres según configuración
ROL = 'admin'  # Rol por defecto para superusuario

def crear_superusuario():
    """Crea un superusuario si no existe."""
    if Usuario.objects.filter(username=USERNAME).exists():
        print(f"El usuario '{USERNAME}' ya existe.")
        return
    
    try:
        usuario = Usuario.objects.create_superuser(
            username=USERNAME,
            email=EMAIL,
            password=PASSWORD,
            rol=ROL
        )
        print(f"Superusuario '{USERNAME}' creado exitosamente!")
        print(f"Usuario: {USERNAME}")
        print(f"Email: {EMAIL}")
        print(f"Password: {PASSWORD}")
        print(f"Rol: {ROL}")
        print("\nIMPORTANTE: Cambia la contraseña después del primer inicio de sesión.")
    except Exception as e:
        print(f"Error al crear superusuario: {e}")

if __name__ == '__main__':
    crear_superusuario()

