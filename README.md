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

- **Backend:** Django 5.2, Python 3.12+
- **Base de datos:** SQLite (ideal para prototipos y despliegue rápido)
- **Frontend:** Django Templates + Tailwind CSS + Material Symbols
- **Detección facial (cliente):** Face-API.js + modelos descargados localmente
- **Servidor de desarrollo:** `python manage.py runserver`

---

## 📋 Requisitos previos

Antes de comenzar, verifica que tengas instalado lo siguiente:

| Requisito | Versión recomendada | Cómo comprobarlo |
|-----------|---------------------|------------------|
| Python | 3.12 o superior | `python --version` |
| pip | Incluido con Python | `pip --version` |
| Git | Cualquier versión reciente | `git --version` |
| Navegador | Chrome, Edge o Firefox | Con acceso a cámara web |

> **Nota:** Node.js **no es obligatorio** para ejecutar el proyecto. Solo se necesita si vas a recompilar los estilos Tailwind (sección opcional al final).

> **Importante:** El monitoreo en vivo requiere **permiso de cámara** en el navegador. Usa `http://127.0.0.1:8000` (no abras el HTML directamente desde el disco).

---

## 🚀 Puesta en marcha local (paso a paso)

Esta guía fue probada en **Windows**. Al final se incluyen los comandos equivalentes para **Linux / macOS**.

### Paso 1 — Clonar el repositorio

```bash
git clone https://github.com/allett29/ProyEduMonitorAI.git
cd ProyEduMonitorAI
```

### Paso 2 — Crear y activar el entorno virtual

El entorno virtual aísla las dependencias del proyecto y evita conflictos con otros proyectos Python.

**Windows (PowerShell o CMD):**

```powershell
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

Cuando el entorno esté activo, verás `(venv)` al inicio de la línea de comandos.

### Paso 3 — Instalar dependencias de Python

```bash
pip install -r requirements.txt
```

Esto instala Django, Pillow, Argon2, CORS, CSP, gTTS y el resto de paquetes listados en `requirements.txt`.

### Paso 4 — Crear la base de datos

```bash
python manage.py migrate
```

Se crea el archivo `db.sqlite3` con todas las tablas del sistema (usuarios, clases, sesiones, métricas, alertas, etc.).

### Paso 5 — Descargar modelos de Face-API.js (obligatorio)

Los modelos de inteligencia artificial **no vienen incluidos en el repositorio** (están en `.gitignore`). Sin este paso, el monitoreo con cámara no funcionará.

```bash
python descargar_modelos.py
```

Los archivos se guardan en `static/models/`. Deberías ver 6 archivos descargados correctamente.

### Paso 6 — Generar audios de alertas (obligatorio)

Los sonidos de las alertas (amarilla, naranja, roja) tampoco están en el repositorio. Este script los genera automáticamente con texto a voz en español.

```bash
python generar_audios.py
```

Los archivos se guardan en `static/sounds/`:
- `alerta_amarilla.mp3`
- `alerta_naranja.mp3`
- `alerta_roja.mp3`

> Requiere conexión a internet (usa Google Text-to-Speech).

### Paso 7 — Crear usuario administrador

Tienes dos opciones:

**Opción A — Script automático (recomendado para pruebas rápidas):**

```bash
python crear_superusuario.py
```

Credenciales por defecto del script:

| Campo | Valor |
|-------|-------|
| Usuario | `admin` |
| Contraseña | `Admin123456789!` |
| Email | `admin@example.com` |
| Rol | `admin` |

> Puedes editar esos valores en `crear_superusuario.py` antes de ejecutarlo.

**Opción B — Modo interactivo:**

```bash
python manage.py createsuperuser
```

La contraseña debe tener **mínimo 12 caracteres** (configuración de seguridad del proyecto).

### Paso 8 — Iniciar el servidor

```bash
python manage.py runserver
```

Abre el navegador en:

**http://127.0.0.1:8000/**

Si todo está correcto, verás la página de inicio (landing) de EduMonitor AI.

---

## ✅ Verificación rápida

Después de los 8 pasos, comprueba lo siguiente:

1. **Landing page** carga en `http://127.0.0.1:8000/` sin errores.
2. **Login admin** funciona con las credenciales del Paso 7.
3. Tras iniciar sesión, redirige al **Panel de Administración** (`/panel-admin/`).
4. En la carpeta `static/models/` existen 6 archivos de modelos Face-API.
5. En la carpeta `static/sounds/` existen 3 archivos MP3 de alertas.

---

## 🧪 Cómo probar el flujo completo del sistema

Sigue esta secuencia para demostrar el monitoreo de atención de punta a punta:

### 1. Crear un profesor

- Cierra sesión del admin.
- Ve a **Registro de Profesor**: http://127.0.0.1:8000/registro/profesor/
- Completa el formulario (contraseña mínimo 8 caracteres en registro público).

### 2. Crear una clase (como profesor)

- Inicia sesión con el profesor.
- Ve a **Mis Clases** → **Crear clase**.
- Anota el **código de acceso** generado (ejemplo: `A3B7K2`).

### 3. Crear y activar una sesión en vivo

- Entra al detalle de la clase.
- Crea una sesión de tipo **En vivo**.
- **Activa la sesión** con el botón de toggle (debe quedar en estado activo).

> Sin activar la sesión, el estudiante no podrá enviar métricas.

### 4. Registrar un estudiante

- Abre otra ventana del navegador (o modo incógnito).
- Ve a **Registro de Estudiante**: http://127.0.0.1:8000/registro/estudiante/
- Usa el **código de la clase** del paso 2.

### 5. Iniciar monitoreo (como estudiante)

- Inicia sesión con el estudiante.
- Entra a la clase → selecciona la sesión activa → **Monitoreo en vivo**.
- Acepta el permiso de **cámara web** cuando el navegador lo solicite.
- Pulsa **Iniciar Monitoreo**.

### 6. Ver resultados (como profesor)

- Vuelve a la ventana del profesor.
- Abre **Monitoreo en tiempo real** de esa sesión.
- Deberías ver el score de atención del estudiante actualizándose.

---

## 📁 Resumen de lo que hace cada script

| Comando | Qué hace | ¿Obligatorio? |
|---------|----------|---------------|
| `python manage.py migrate` | Crea/actualiza tablas en SQLite | Sí |
| `python descargar_modelos.py` | Descarga pesos de Face-API.js a `static/models/` | Sí |
| `python generar_audios.py` | Genera MP3 de alertas en `static/sounds/` | Sí |
| `python crear_superusuario.py` | Crea admin sin prompts interactivos | Recomendado |
| `python manage.py runserver` | Levanta el servidor de desarrollo | Sí |

---

## 🔧 Solución de problemas frecuentes

### Error: `Couldn't import Django`

El entorno virtual no está activado. Ejecuta:

```powershell
venv\Scripts\activate    # Windows
source venv/bin/activate # Linux/macOS
```

### Error al cargar modelos de IA / "Cargando modelos..." se queda colgado

No se ejecutó `python descargar_modelos.py`. Repite el Paso 5 y verifica que `static/models/` contenga 6 archivos.

### Las alertas no suenan

No se ejecutó `python generar_audios.py`. Repite el Paso 6 y verifica que `static/sounds/` tenga los 3 MP3.

### El estudiante no puede enviar métricas

Comprueba que:
1. La sesión esté **activa** (el profesor debe activarla).
2. La sesión **no esté finalizada**.
3. El estudiante esté **inscrito en la clase**.
4. El navegador tenga **permiso de cámara** concedido.

### Error de contraseña al crear superusuario

El panel admin exige contraseñas de **mínimo 12 caracteres**. Usa algo como `Admin123456789!` o edita `crear_superusuario.py`.

### Puerto 8000 ocupado

Inicia el servidor en otro puerto:

```bash
python manage.py runserver 8080
```

Luego abre `http://127.0.0.1:8080/`.

---

## 🎨 (Opcional) Recompilar estilos Tailwind

Solo necesario si modificas archivos CSS en `src/`. El proyecto ya incluye `static/css/tailwind.css` compilado.

```bash
npm install
npm run build-css-prod
```

---

## 📂 Estructura del proyecto

```
ProyEduMonitorAI/
├── emotion_project/       # Configuración Django (settings, urls)
├── recognition/           # App principal (models, views, templates)
├── static/
│   ├── css/               # Tailwind compilado
│   ├── js/                # Scripts auxiliares
│   ├── models/            # Modelos Face-API (generados, no en Git)
│   └── sounds/            # Audios de alertas (generados, no en Git)
├── media/                 # Videos y fotos subidos por usuarios
├── manage.py
├── requirements.txt
├── descargar_modelos.py   # Descarga modelos de IA
├── generar_audios.py      # Genera audios de alertas
└── crear_superusuario.py  # Crea admin de prueba
```

---

## 🔐 Notas de seguridad

- La `SECRET_KEY` por defecto es solo para **desarrollo local**.
- En producción, define la variable de entorno `DJANGO_SECRET_KEY`.
- En producción, define `DJANGO_DEBUG=False`.
- Cambia la contraseña del admin después del primer acceso.

---

## 📞 Comandos de referencia (copiar y pegar)

Secuencia completa para Windows desde cero:

```powershell
git clone https://github.com/allett29/ProyEduMonitorAI.git
cd ProyEduMonitorAI
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python descargar_modelos.py
python generar_audios.py
python crear_superusuario.py
python manage.py runserver
```

Luego abre **http://127.0.0.1:8000/** e inicia sesión con `admin` / `Admin123456789!`.
