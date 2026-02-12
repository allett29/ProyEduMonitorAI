# EduMonitor AI 🎓

Plataforma web para **monitoreo de atención en clases** usando reconocimiento de emociones, pose y métricas de participación.  
Permite a administradores, profesores y estudiantes interactuar en tiempo real y analizar el engagement en sesiones en vivo o videos educativos.

---

## 🧩 Características principales

- **Panel de Administración**
  - Dashboard con métricas globales (usuarios, clases, sesiones, métricas, alertas).
  - Gestión completa de usuarios:
    - Crear / editar / eliminar usuarios.
    - Asignar roles (`admin`, `profesor`, `estudiante`).
    - Activar / desactivar cuentas.
    - Reseteo de contraseña desde el panel.
  - Gestión completa de clases:
    - Crear / editar / eliminar clases.
    - Asignar profesor responsable.
    - Agregar / eliminar estudiantes inscritos.
    - Filtros por profesor, estado (activa/inactiva) y búsqueda interactiva.
  - Estadísticas:
    - Score de atención promedio global.
    - Usuarios por rol.
    - Nuevos registros y actividad de métricas (7/30/90 días).
    - Top 10 clases por cantidad de estudiantes.

- **Vista Profesor**
  - Pantalla de **Mis Clases** con diseño tipo panel:
    - Listado de clases con tarjetas y código de acceso copiables con un clic.
    - Búsqueda en vivo de clases.
    - Creación rápida de nuevas clases.
  - Detalle de clase:
    - Listado de sesiones (en vivo / video).
    - Creación de nuevas sesiones.
    - Monitoreo en tiempo real.
    - Acceso a estadísticas por sesión.

- **Vista Estudiante**
  - Registro e ingreso a clases mediante código.
  - Participación en sesiones en vivo o videos con captura periódica de métricas.

---

## 🛠️ Tecnologías

- **Backend:** Django 5 / 6, Python 3.12
- **Base de datos:** SQLite (ideal para prototipos y despliegue rápido)
- **Frontend:** Django Templates + Tailwind CSS (CDN) + Material Symbols
- **Servidor WSGI (producción ligera):**
  - Local: `runserver` o `waitress`
  - Hosting demo: PythonAnywhere

---

## 🚀 Puesta en marcha local

Requisitos: Python 3.12 y `virtualenv`.

git clone https://github.com/allett29/ProyEduMonitorAI.git
cd ProyEduMonitorAI  # o emotion-recognition-lab según carpeta

python -m venv venv
venv\Scripts\activate  # Windows

pip install -r requirements.txt  # si no existe, instalar:
# pip install django django-cors-headers django-csp pillow argon2-cffi

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
