from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login as auth_login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponseForbidden
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db.models import Avg, Count, Q
from datetime import timedelta, datetime
import json
import logging

from .models import Usuario, Clase, EstudianteClase, Sesion, Metrica, Alerta, SesionEstudiante

logger = logging.getLogger('recognition')


# ============================================================================
# LANDING PAGE
# ============================================================================

def landing_page(request):
    """
    Página de inicio para usuarios no autenticados
    """
    if request.user.is_authenticated:
        return redirect('redirect_by_role')
    
    return render(request, 'recognition/landing.html')


# ============================================================================
# LOGIN
# ============================================================================

@csrf_protect
def login_view(request):
    """
    Vista de login personalizada con redirección por rol
    """
    if request.user.is_authenticated:
        return redirect('redirect_by_role')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Autenticar usuario
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Login exitoso
            auth_login(request, user)
            
            # Redirigir según rol
            return redirect('redirect_by_role')
        else:
            # Credenciales inválidas
            messages.error(request, 'Usuario o contraseña incorrectos')
            return redirect('login')
    
    return render(request, 'recognition/login.html')


# ============================================================================
# LOGOUT
# ============================================================================

def logout_view(request):
    """
    Cerrar sesión y redirigir a landing page
    """
    logout(request)
    messages.info(request, 'Has cerrado sesión correctamente')
    return redirect('landing_page')


# ============================================================================
# REDIRECCIÓN POR ROL
# ============================================================================

@login_required
def redirect_by_role(request):
    """
    Redirige al dashboard correspondiente según el rol del usuario
    """
    user = request.user
    
    # Si es superusuario o admin, ir al panel de administración
    if user.is_superuser or user.rol == 'admin':
        return redirect('admin_dashboard')
    
    # Si es profesor, ir a sus clases
    elif user.rol == 'profesor':
        return redirect('mis_clases_profesor')
    
    # Si es estudiante, ir a sus clases
    elif user.rol == 'estudiante':
        return redirect('mis_clases_estudiante')
    
    # Rol no reconocido
    else:
        messages.error(request, 'Rol de usuario no reconocido')
        logout(request)
        return redirect('login')


# ============================================================================
# REGISTRO DE ESTUDIANTE
# ============================================================================

@csrf_protect
def registro_estudiante(request):
    """
    Registro de estudiante con código de clase
    """
    if request.user.is_authenticated:
        return redirect('redirect_by_role')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        codigo_clase = request.POST.get('codigo_clase', '').upper().strip()
        
        # Validaciones
        if password != password2:
            messages.error(request, 'Las contraseñas no coinciden')
            return redirect('registro_estudiante')
        
        if len(password) < 8:
            messages.error(request, 'La contraseña debe tener al menos 8 caracteres')
            return redirect('registro_estudiante')
        
        if Usuario.objects.filter(username=username).exists():
            messages.error(request, 'El nombre de usuario ya existe')
            return redirect('registro_estudiante')
        
        if Usuario.objects.filter(email=email).exists():
            messages.error(request, 'El correo ya está registrado')
            return redirect('registro_estudiante')
        
        # Verificar código de clase
        clase = Clase.objects.filter(codigo=codigo_clase, activa=True).first()
        if not clase:
            messages.error(request, 'Código de clase inválido o clase inactiva')
            return redirect('registro_estudiante')
        
        # Crear usuario
        usuario = Usuario.objects.create_user(
            username=username,
            email=email,
            password=password,
            rol='estudiante'
        )
        
        # Inscribir a la clase
        EstudianteClase.objects.create(
            estudiante=usuario,
            clase=clase
        )
        
        messages.success(request, f'¡Registro exitoso! Te uniste a la clase: {clase.nombre}. Ahora puedes iniciar sesión.')
        return redirect('login')
    
    return render(request, 'recognition/registro_estudiante.html')


# ============================================================================
# REGISTRO DE PROFESOR
# ============================================================================

@csrf_protect
def registro_profesor(request):
    """
    Registro de profesor
    """
    if request.user.is_authenticated:
        return redirect('redirect_by_role')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        
        # Validaciones
        if password != password2:
            messages.error(request, 'Las contraseñas no coinciden')
            return redirect('registro_profesor')
        
        if len(password) < 8:
            messages.error(request, 'La contraseña debe tener al menos 8 caracteres')
            return redirect('registro_profesor')
        
        if Usuario.objects.filter(username=username).exists():
            messages.error(request, 'El nombre de usuario ya existe')
            return redirect('registro_profesor')
        
        if Usuario.objects.filter(email=email).exists():
            messages.error(request, 'El correo ya está registrado')
            return redirect('registro_profesor')
        
        # Crear usuario profesor
        usuario = Usuario.objects.create_user(
            username=username,
            email=email,
            password=password,
            rol='profesor',
            first_name=first_name,
            last_name=last_name
        )
        
        messages.success(request, '¡Registro exitoso! Ahora puedes iniciar sesión como profesor.')
        return redirect('login')
    
    return render(request, 'recognition/registro_profesor.html')


# ============================================================================
# DECORADORES PERSONALIZADOS
# ============================================================================

def estudiante_required(view_func):
    """
    Decorador que requiere que el usuario sea estudiante
    """
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'Debes iniciar sesión')
            return redirect('login')
        
        if request.user.rol != 'estudiante':
            messages.error(request, 'Acceso denegado. Solo estudiantes.')
            return HttpResponseForbidden('Acceso denegado')
        
        return view_func(request, *args, **kwargs)
    
    return wrapper


# ============================================================================
# PROFESOR: CREAR CLASE
# ============================================================================

@login_required
@csrf_protect
def crear_clase(request):
    """
    Vista para que el profesor cree una nueva clase
    """
    if request.user.rol != 'profesor':
        messages.error(request, 'Acceso denegado. Solo profesores.')
        return HttpResponseForbidden('Acceso denegado')
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion', '')
        
        if not nombre:
            messages.error(request, 'El nombre de la clase es requerido')
            return redirect('crear_clase')
        
        # Crear clase (el código se genera automáticamente)
        clase = Clase.objects.create(
            profesor=request.user,
            nombre=nombre,
            descripcion=descripcion
        )
        
        messages.success(request, f'✅ Clase creada exitosamente. Código de acceso: {clase.codigo}')
        return redirect('mis_clases_profesor')
    
    return render(request, 'recognition/crear_clase.html')


# ============================================================================
# PROFESOR: MIS CLASES
# ============================================================================

@login_required
def mis_clases_profesor(request):
    """
    Lista de clases creadas por el profesor
    """
    if request.user.rol != 'profesor':
        messages.error(request, 'Acceso denegado. Solo profesores.')
        return HttpResponseForbidden('Acceso denegado')
    
    clases = Clase.objects.filter(
        profesor=request.user
    ).annotate(
        num_estudiantes=Count('estudiantes'),
        num_sesiones=Count('sesiones')
    ).order_by('-fecha_creacion')
    
    context = {
        'clases': clases,
    }
    
    return render(request, 'recognition/mis_clases_profesor.html', context)


# ============================================================================
# ESTUDIANTE: MIS CLASES
# ============================================================================

@login_required
def mis_clases_estudiante(request):
    """
    Lista de clases en las que está inscrito el estudiante
    """
    if request.user.rol != 'estudiante':
        messages.error(request, 'Acceso denegado. Solo estudiantes.')
        return HttpResponseForbidden('Acceso denegado')
    
    inscripciones = EstudianteClase.objects.filter(
        estudiante=request.user
    ).select_related('clase', 'clase__profesor').order_by('-fecha_union')
    
    context = {
        'inscripciones': inscripciones,
    }
    
    return render(request, 'recognition/mis_clases_estudiante.html', context)


# ============================================================================
# ESTUDIANTE: UNIRSE A UNA NUEVA CLASE POR CÓDIGO
# ============================================================================

@csrf_protect
@estudiante_required
def unirse_clase(request):
    """
    Permite que un estudiante ya registrado se una a una nueva clase
    ingresando un código de clase.
    """
    if request.method == 'POST':
        codigo_clase = request.POST.get('codigo_clase', '').upper().strip()

        if not codigo_clase:
            messages.error(request, 'Debes ingresar un código de clase.')
            return redirect('unirse_clase')

        clase = Clase.objects.filter(codigo=codigo_clase, activa=True).first()
        if not clase:
            messages.error(request, 'Código de clase inválido o clase inactiva.')
            return redirect('unirse_clase')

        # Verificar si ya está inscrito
        ya_inscrito = EstudianteClase.objects.filter(
            estudiante=request.user,
            clase=clase
        ).exists()

        if ya_inscrito:
            messages.info(request, f'Ya estás inscrito en la clase "{clase.nombre}".')
            return redirect('mis_clases_estudiante')

        EstudianteClase.objects.create(
            estudiante=request.user,
            clase=clase
        )

        messages.success(request, f'Te has unido correctamente a la clase "{clase.nombre}".')
        return redirect('mis_clases_estudiante')

    return render(request, 'recognition/unirse_clase.html')


# ============================================================================
# DETALLE DE CLASE
# ============================================================================

@login_required
def detalle_clase(request, clase_id):
    """
    Vista detallada de una clase (para profesor o estudiante inscrito)
    """
    clase = get_object_or_404(Clase, id=clase_id)
    
    # Verificar permisos
    if request.user.rol == 'profesor':
        if clase.profesor != request.user:
            messages.error(request, 'No tienes permiso para ver esta clase')
            return HttpResponseForbidden('Acceso denegado')
    
    elif request.user.rol == 'estudiante':
        if not EstudianteClase.objects.filter(estudiante=request.user, clase=clase).exists():
            messages.error(request, 'No estás inscrito en esta clase')
            return HttpResponseForbidden('Acceso denegado')
    
    # Obtener sesiones
    sesiones = list(Sesion.objects.filter(clase=clase).order_by('-fecha_creacion'))
    
    # Obtener estudiantes (solo para profesor)
    estudiantes = None
    if request.user.rol == 'profesor':
        estudiantes = EstudianteClase.objects.filter(clase=clase).select_related('estudiante')
    
    # Si es estudiante, calcular sus estadísticas por sesión (score promedio y alertas)
    if request.user.rol == 'estudiante' and sesiones:
        sesion_ids = [s.id for s in sesiones]
        
        metricas_agg = (
            Metrica.objects
            .filter(sesion_id__in=sesion_ids, estudiante=request.user)
            .values('sesion_id')
            .annotate(
                score_promedio=Avg('score_atencion'),
                total_metricas=Count('id')
            )
        )
        alertas_agg = (
            Alerta.objects
            .filter(sesion_id__in=sesion_ids, estudiante=request.user)
            .values('sesion_id')
            .annotate(alertas_totales=Count('id'))
        )
        
        stats_por_sesion = {row['sesion_id']: {
            'score_promedio': row['score_promedio'] or 0,
            'total_metricas': row['total_metricas'],
            'alertas_totales': 0,
        } for row in metricas_agg}
        
        for row in alertas_agg:
            stats = stats_por_sesion.setdefault(row['sesion_id'], {
                'score_promedio': 0,
                'total_metricas': 0,
                'alertas_totales': 0,
            })
            stats['alertas_totales'] = row['alertas_totales']
        
        # Adjuntar los valores a cada sesión para uso directo en la template
        for sesion in sesiones:
            stats = stats_por_sesion.get(sesion.id)
            if stats and stats['total_metricas'] > 0:
                sesion.score_estudiante = round(stats['score_promedio'], 1)
                sesion.alertas_estudiante = stats['alertas_totales']
            else:
                sesion.score_estudiante = None
                sesion.alertas_estudiante = 0
    
    context = {
        'clase': clase,
        'sesiones': sesiones,
        'estudiantes': estudiantes,
    }
    
    return render(request, 'recognition/detalle_clase.html', context)


# ============================================================================
# CREAR SESIÓN (EN VIVO o VIDEO)
# ============================================================================

@login_required
@csrf_protect
def crear_sesion(request, clase_id):
    """
    Vista para crear una sesión (EN VIVO o VIDEO)
    """
    if request.user.rol != 'profesor':
        messages.error(request, 'Acceso denegado. Solo profesores.')
        return HttpResponseForbidden('Acceso denegado')
    
    clase = get_object_or_404(Clase, id=clase_id, profesor=request.user)
    
    if request.method == 'POST':
        tipo = request.POST.get('tipo')
        titulo = request.POST.get('titulo')
        descripcion = request.POST.get('descripcion', '')
        umbral_score = int(request.POST.get('umbral_score', 50))
        duracion_minima_alerta = int(request.POST.get('duracion_minima_alerta', 30))
        
        if not titulo:
            messages.error(request, 'El título es requerido')
            return redirect('crear_sesion', clase_id=clase.id)
        
        # Crear sesión base
        sesion = Sesion(
            clase=clase,
            profesor=request.user,
            tipo=tipo,
            titulo=titulo,
            descripcion=descripcion,
            umbral_score=umbral_score,
            duracion_minima_alerta=duracion_minima_alerta
        )
        
        # Configuración específica según tipo
        if tipo == 'en_vivo':
            # SESIÓN EN VIVO
            fecha_str = request.POST.get('fecha')
            hora_str = request.POST.get('hora')
            duracion_minutos = request.POST.get('duracion_minutos')
            
            if not fecha_str or not hora_str or not duracion_minutos:
                messages.error(request, 'Fecha, hora y duración son requeridas para sesión en vivo')
                return redirect('crear_sesion', clase_id=clase.id)
            
            duracion_minutos = int(duracion_minutos)
            
            # Combinar fecha y hora (interpretadas en la zona horaria del servidor)
            fecha_hora_str = f"{fecha_str} {hora_str}"
            fecha_hora = timezone.make_aware(
                datetime.strptime(fecha_hora_str, "%Y-%m-%d %H:%M")
            )
            
            sesion.fecha_hora_inicio = fecha_hora
            sesion.duracion_minutos = duracion_minutos
        
        elif tipo == 'video':
            # SESIÓN CON VIDEO
            if 'video' not in request.FILES:
                messages.error(request, 'Debes subir un archivo de video')
                return redirect('crear_sesion', clase_id=clase.id)
            
            video_file = request.FILES['video']
            
            # Validar tamaño (máx 500MB)
            if video_file.size > 524288000:  # 500MB en bytes
                messages.error(request, 'El archivo es muy grande. Máximo 500MB')
                return redirect('crear_sesion', clase_id=clase.id)
            
            # Validar extensión
            extensiones_permitidas = ['mp4', 'avi', 'mov', 'mkv']
            extension = video_file.name.split('.')[-1].lower()
            if extension not in extensiones_permitidas:
                messages.error(request, f'Formato no permitido. Usa: {", ".join(extensiones_permitidas)}')
                return redirect('crear_sesion', clase_id=clase.id)
            
            sesion.video = video_file
            
            # Fecha límite
            fecha_limite_str = request.POST.get('fecha_limite')
            if fecha_limite_str:
                fecha_limite = timezone.make_aware(
                    datetime.strptime(fecha_limite_str, "%Y-%m-%d")
                )
                sesion.fecha_limite = fecha_limite
            
            # Nota: La duración del video se puede calcular automáticamente
            # usando librerías como moviepy si es necesario en el futuro
        
        sesion.save()
        
        messages.success(request, f'✅ Sesión "{titulo}" creada exitosamente')
        return redirect('detalle_clase', clase_id=clase.id)
    
    today = datetime.now().strftime('%Y-%m-%d')
    context = {
        'clase': clase,
        'today': today,
    }
    
    return render(request, 'recognition/crear_sesion.html', context)


# ============================================================================
# ACTIVAR/DESACTIVAR SESIÓN
# ============================================================================

@login_required
def toggle_sesion(request, sesion_id):
    """
    Activar o desactivar una sesión
    """
    if request.user.rol != 'profesor':
        return JsonResponse({'error': 'Acceso denegado'}, status=403)
    
    sesion = get_object_or_404(Sesion, id=sesion_id, profesor=request.user)
    
    sesion.activa = not sesion.activa
    sesion.save()
    
    estado = 'activada' if sesion.activa else 'desactivada'
    messages.success(request, f'Sesión {estado} correctamente')
    
    return redirect('detalle_clase', clase_id=sesion.clase.id)


# ============================================================================
# FINALIZAR SESIÓN
# ============================================================================

@login_required
def finalizar_sesion(request, sesion_id):
    """
    Marcar una sesión como finalizada
    """
    if request.user.rol != 'profesor':
        return JsonResponse({'error': 'Acceso denegado'}, status=403)
    
    sesion = get_object_or_404(Sesion, id=sesion_id, profesor=request.user)
    
    sesion.activa = False
    sesion.finalizada = True
    sesion.save()
    
    messages.success(request, f'✅ Sesión "{sesion.titulo}" finalizada correctamente')
    
    return redirect('detalle_clase', clase_id=sesion.clase.id)


# ============================================================================
# DASHBOARDS (Redirigen a Mis Clases)
# ============================================================================

@login_required
def dashboard_profesor(request):
    """
    Dashboard del profesor - redirige a mis clases
    """
    if request.user.rol != 'profesor':
        messages.error(request, 'Acceso denegado. Solo profesores.')
        return HttpResponseForbidden('Acceso denegado')
    
    return redirect('mis_clases_profesor')


@login_required
def dashboard_estudiante(request):
    """
    Dashboard del estudiante - redirige a mis clases
    """
    if request.user.rol != 'estudiante':
        messages.error(request, 'Acceso denegado. Solo estudiantes.')
        return HttpResponseForbidden('Acceso denegado')
    
    return redirect('mis_clases_estudiante')


# ============================================================================
# API: GUARDAR MÉTRICA
# ============================================================================

from django.views.decorators.http import require_http_methods
import logging

logger = logging.getLogger(__name__)


@login_required
@require_http_methods(["POST", "OPTIONS"])
def save_metrica(request):
    """
    API para guardar métricas de atención en tiempo real.
    Recibe datos desde el frontend cada 3 segundos.
    
    Validaciones:
    - Sesión debe estar activa y no finalizada
    - Fecha límite no debe haber pasado
    - Estudiante no debe haber completado ya la sesión
    """
    # Manejar preflight OPTIONS para CORS
    if request.method == 'OPTIONS':
        response = JsonResponse({})
        response['Access-Control-Allow-Origin'] = request.headers.get('Origin', '*')
        response['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        response['Access-Control-Allow-Headers'] = 'Content-Type, X-CSRFToken'
        response['Access-Control-Allow-Credentials'] = 'true'
        return response
    
    try:
        # Verificar que sea estudiante
        if request.user.rol != 'estudiante':
            return JsonResponse({'error': 'Solo estudiantes pueden enviar métricas'}, status=403)
        
        # Parsear datos JSON
        data = json.loads(request.body)
        
        sesion_id = data.get('sesion_id')
        score_atencion = float(data.get('score_atencion', 0))
        ear = float(data.get('ear', 0))
        eyes_closed = bool(data.get('eyes_closed', False))
        pose_yaw = float(data.get('pose_yaw', 0))
        pose_pitch = float(data.get('pose_pitch', 0))
        pose_roll = float(data.get('pose_roll', 0))
        looking_away = bool(data.get('looking_away', False))
        emocion = data.get('emocion', 'neutral')
        emocion_confidence = float(data.get('emocion_confidence', 0))
        usando_celular = bool(data.get('usando_celular', False))
        video_current_time = data.get('video_current_time', 0)  # Nuevo: posición del video
        video_duration = data.get('video_duration', 0)  # Nuevo: duración total
        
        # Validar sesión existe
        sesion = Sesion.objects.filter(id=sesion_id).first()
        if not sesion:
            return JsonResponse({'error': 'Sesión no encontrada'}, status=404)
        
        # ========== VALIDACIONES DE ESTADO ==========
        
        # Verificar que la sesión esté activa
        if not sesion.activa:
            return JsonResponse({
                'error': 'Sesión no activa',
                'codigo': 'SESION_NO_ACTIVA',
                'mensaje': 'Esta sesión no está activa actualmente.'
            }, status=400)
        
        # Verificar que la sesión no esté finalizada
        if sesion.finalizada:
            return JsonResponse({
                'error': 'Sesión finalizada',
                'codigo': 'SESION_FINALIZADA',
                'mensaje': 'Esta sesión ha sido finalizada por el profesor.'
            }, status=400)
        
        # Verificar fecha límite
        if sesion.fecha_limite and timezone.now() > sesion.fecha_limite:
            return JsonResponse({
                'error': 'Fecha límite vencida',
                'codigo': 'FECHA_LIMITE_VENCIDA',
                'mensaje': 'La fecha límite para ver este video ha pasado.'
            }, status=400)
        
        # Verificar que el estudiante pertenece a la clase
        if not EstudianteClase.objects.filter(estudiante=request.user, clase=sesion.clase).exists():
            return JsonResponse({'error': 'No perteneces a esta clase'}, status=403)
        
        # Verificar estado de progreso del estudiante
        progreso, created = SesionEstudiante.objects.get_or_create(
            sesion=sesion,
            estudiante=request.user,
            defaults={'estado': 'en_progreso', 'fecha_inicio': timezone.now()}
        )
        
        # Si ya completó, no aceptar más métricas
        if progreso.estado == 'completada':
            return JsonResponse({
                'error': 'Video ya completado',
                'codigo': 'VIDEO_COMPLETADO',
                'mensaje': 'Ya completaste este video. No se registrarán nuevas métricas.'
            }, status=400)
        
        # Actualizar progreso si aún no estaba en progreso
        if created or progreso.estado == 'pendiente':
            progreso.estado = 'en_progreso'
            progreso.fecha_inicio = timezone.now()
            progreso.save()
        
        # Actualizar posición del video y duración si se envía
        if video_current_time > 0:
            progreso.ultimo_segundo_visto = int(video_current_time)
            if video_duration > 0:
                progreso.porcentaje_visto = min(100, (video_current_time / video_duration) * 100)
                # Actualizar duración del video en la sesión si no estaba
                if not sesion.duracion_video_segundos:
                    sesion.duracion_video_segundos = int(video_duration)
                    sesion.save(update_fields=['duracion_video_segundos'])
            progreso.save()
        
        # Guardar métrica
        metrica = Metrica.objects.create(
            sesion=sesion,
            estudiante=request.user,
            score_atencion=score_atencion,
            ear=ear,
            eyes_closed=eyes_closed,
            pose_yaw=pose_yaw,
            pose_pitch=pose_pitch,
            pose_roll=pose_roll,
            looking_away=looking_away,
            emocion=emocion,
            emocion_confidence=emocion_confidence,
            usando_celular=usando_celular
        )
        
        # Evaluar si se debe generar alerta
        alerta_generada = evaluar_alertas(sesion, request.user, score_atencion)
        
        response_data = {
            'status': 'success',
            'metrica_id': metrica.id,
            'alerta': alerta_generada
        }
        
        return JsonResponse(response_data)
    
    except Exception as e:
        logger.error(f"Error al guardar métrica: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


# ============================================================================
# FUNCIÓN: EVALUAR ALERTAS
# ============================================================================

def evaluar_alertas(sesion, estudiante, score_atencion):
    """
    Evalúa si se debe generar una alerta según el score de atención
    Retorna: None, 'amarilla', 'naranja', o 'roja'
    """
    UMBRAL = sesion.umbral_score
    DURACION_MIN = sesion.duracion_minima_alerta
    
    # Si el score está por encima del umbral, no hay alerta
    if score_atencion >= UMBRAL:
        return None
    
    # Contar métricas con score bajo en los últimos N segundos
    tiempo_ventana = timezone.now() - timedelta(seconds=DURACION_MIN)
    metricas_bajas = Metrica.objects.filter(
        sesion=sesion,
        estudiante=estudiante,
        timestamp__gte=tiempo_ventana,
        score_atencion__lt=UMBRAL
    ).count()
    
    # Si no hay suficiente tiempo con score bajo, no generar alerta
    # Asumimos que se envía cada 3 segundos, entonces necesitamos al menos N/3 métricas
    metricas_necesarias = DURACION_MIN / 3
    if metricas_bajas < metricas_necesarias:
        return None
    
    # Contar alertas previas en esta sesión
    alertas_qs = Alerta.objects.filter(
        sesion=sesion,
        estudiante=estudiante
    )
    alertas_previas = alertas_qs.count()

    # Evitar que las alertas suban de nivel demasiado rápido:
    # exigir al menos DURACION_MIN segundos desde la última alerta
    ultima_alerta = alertas_qs.order_by('-timestamp').first()
    if ultima_alerta:
        segundos_desde_ultima = (timezone.now() - ultima_alerta.timestamp).total_seconds()
        if segundos_desde_ultima < DURACION_MIN:
            return None
    
    # Generar alerta según el número de alertas previas
    if alertas_previas == 0:
        # 🟨 PRIMERA ADVERTENCIA (AMARILLA)
        Alerta.objects.create(
            sesion=sesion,
            estudiante=estudiante,
            tipo='amarilla',
            descripcion=f'Primer aviso de falta de atención. Score: {score_atencion:.1f}%',
            penalizacion_puntos=0
        )
        logger.info(f"Alerta AMARILLA generada para {estudiante.username} en sesión {sesion.id}")
        return {
            'tipo': 'amarilla',
            'mensaje': '🟨 Primer aviso de falta de atención',
            'penalizacion': 0
        }
    
    elif alertas_previas == 1:
        # 🟧 SEGUNDA ADVERTENCIA (NARANJA)
        Alerta.objects.create(
            sesion=sesion,
            estudiante=estudiante,
            tipo='naranja',
            descripcion=f'Segundo aviso de falta de atención. Score: {score_atencion:.1f}%',
            penalizacion_puntos=5
        )
        logger.warning(f"Alerta NARANJA generada para {estudiante.username} en sesión {sesion.id}")
        return {
            'tipo': 'naranja',
            'mensaje': '🟧 Segundo aviso de falta de atención',
            'penalizacion': 5
        }
    
    else:
        # 🟥 ALERTA CRÍTICA (ROJA)
        alerta = Alerta.objects.create(
            sesion=sesion,
            estudiante=estudiante,
            tipo='roja',
            descripcion=f'Tercer aviso - Alerta crítica. Score: {score_atencion:.1f}%',
            penalizacion_puntos=10
        )
        logger.critical(f"Alerta ROJA generada para {estudiante.username} en sesión {sesion.id}")
        
        return {
            'tipo': 'roja',
            'mensaje': '🟥 Tercer aviso - Notificación enviada al profesor',
            'penalizacion': 10
        }


# ============================================================================
# API: FINALIZAR MONITOREO (Estudiante)
# ============================================================================

@login_required
@require_http_methods(["POST", "OPTIONS"])
def finalizar_monitoreo(request, sesion_id):
    """
    API para marcar que un estudiante finalizó el monitoreo del video.
    Actualiza el estado de SesionEstudiante a 'completada'.
    Retorna estadísticas de la sesión.
    """
    # Manejar preflight OPTIONS para CORS
    if request.method == 'OPTIONS':
        response = JsonResponse({})
        response['Access-Control-Allow-Origin'] = request.headers.get('Origin', '*')
        response['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        response['Access-Control-Allow-Headers'] = 'Content-Type, X-CSRFToken'
        response['Access-Control-Allow-Credentials'] = 'true'
        return response
    
    try:
        if request.user.rol != 'estudiante':
            return JsonResponse({'error': 'Solo estudiantes'}, status=403)
        
        sesion = get_object_or_404(Sesion, id=sesion_id)
        
        # Verificar pertenencia
        if not EstudianteClase.objects.filter(estudiante=request.user, clase=sesion.clase).exists():
            return JsonResponse({'error': 'No perteneces a esta clase'}, status=403)
        
        # ========== MARCAR COMO COMPLETADO ==========
        progreso, created = SesionEstudiante.objects.get_or_create(
            sesion=sesion,
            estudiante=request.user,
            defaults={'estado': 'completada', 'fecha_fin': timezone.now()}
        )
        
        # Si ya existía, actualizar estado
        if not created and progreso.estado != 'completada':
            progreso.estado = 'completada'
            progreso.fecha_fin = timezone.now()
            progreso.porcentaje_visto = 100.0
            progreso.save()
            logger.info(f"Estudiante {request.user.username} completó video sesión {sesion_id}")
        
        # ========== CALCULAR ESTADÍSTICAS ==========
        metricas = Metrica.objects.filter(
            sesion=sesion,
            estudiante=request.user
        )
        
        if not metricas.exists():
            return JsonResponse({
                'status': 'success',
                'mensaje': 'Video completado. No se registraron métricas.',
                'score_promedio': 0,
                'alertas_totales': 0,
                'ya_completado': True
            })
        
        # Score promedio
        score_promedio = metricas.aggregate(Avg('score_atencion'))['score_atencion__avg']
        
        # Alertas generadas
        alertas = Alerta.objects.filter(
            sesion=sesion,
            estudiante=request.user
        )
        alertas_por_tipo = alertas.values('tipo').annotate(count=Count('tipo'))
        
        # Tiempo total de monitoreo
        primera_metrica = metricas.order_by('timestamp').first()
        ultima_metrica = metricas.order_by('-timestamp').first()
        tiempo_monitoreo_minutos = 0
        if primera_metrica and ultima_metrica:
            tiempo_monitoreo_minutos = round(
                (ultima_metrica.timestamp - primera_metrica.timestamp).total_seconds() / 60, 1
            )
        
        return JsonResponse({
            'status': 'success',
            'mensaje': '¡Video completado correctamente!',
            'score_promedio': round(score_promedio, 1),
            'total_metricas': metricas.count(),
            'alertas_totales': alertas.count(),
            'alertas_por_tipo': list(alertas_por_tipo),
            'tiempo_monitoreo_minutos': tiempo_monitoreo_minutos,
            'ya_completado': True
        })
    
    except Exception as e:
        logger.error(f"Error al finalizar monitoreo: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


# ============================================================================
# VISTAS: MONITOREO EN VIVO Y VIDEO
# ============================================================================

@login_required
def monitoreo_vivo(request, sesion_id):
    """
    Vista para monitoreo de sesión EN VIVO (Zoom/Meet)
    """
    if request.user.rol != 'estudiante':
        messages.error(request, 'Acceso denegado. Solo estudiantes.')
        return HttpResponseForbidden('Acceso denegado')
    
    sesion = get_object_or_404(Sesion, id=sesion_id, tipo='en_vivo', activa=True)
    
    # Verificar pertenencia
    if not EstudianteClase.objects.filter(estudiante=request.user, clase=sesion.clase).exists():
        messages.error(request, 'No perteneces a esta clase')
        return HttpResponseForbidden('Acceso denegado')
    
    context = {
        'sesion': sesion,
    }
    
    return render(request, 'recognition/monitoreo_vivo.html', context)


@login_required
def ver_video(request, sesion_id):
    """
    Vista para ver video educativo con monitoreo.
    Incluye validaciones para:
    - Estado de sesión (activa/finalizada)
    - Fecha límite
    - Progreso del estudiante
    """
    if request.user.rol != 'estudiante':
        messages.error(request, 'Acceso denegado. Solo estudiantes.')
        return HttpResponseForbidden('Acceso denegado')
    
    sesion = get_object_or_404(Sesion, id=sesion_id, tipo='video')
    
    # Verificar pertenencia a la clase
    if not EstudianteClase.objects.filter(estudiante=request.user, clase=sesion.clase).exists():
        messages.error(request, 'No perteneces a esta clase')
        return HttpResponseForbidden('Acceso denegado')
    
    # Verificar que el video exista
    if not sesion.video:
        messages.error(request, 'Esta sesión no tiene un video asignado')
        return redirect('detalle_clase', clase_id=sesion.clase.id)
    
    # ========== VALIDACIONES DE ESTADO ==========
    
    # Verificar si la sesión está finalizada por el profesor
    sesion_finalizada = sesion.finalizada
    
    # Verificar si la sesión está activa
    sesion_activa = sesion.activa
    
    # Verificar fecha límite
    fecha_limite_vencida = False
    if sesion.fecha_limite and timezone.now() > sesion.fecha_limite:
        fecha_limite_vencida = True
    
    # ========== PROGRESO DEL ESTUDIANTE ==========
    
    # Obtener o crear registro de progreso
    progreso, created = SesionEstudiante.objects.get_or_create(
        sesion=sesion,
        estudiante=request.user,
        defaults={'estado': 'pendiente'}
    )
    
    # Verificar si ya completó el video
    ya_completado = progreso.estado == 'completada'
    
    # También verificar por métricas existentes (compatibilidad con datos previos)
    tiene_metricas = Metrica.objects.filter(
        sesion=sesion,
        estudiante=request.user
    ).exists()
    
    # ========== DETERMINAR SI PUEDE MONITOREAR ==========
    
    # El estudiante puede ver el video pero NO enviar métricas si:
    # 1. La sesión no está activa
    # 2. La sesión está finalizada
    # 3. La fecha límite ha pasado
    # 4. Ya completó el video anteriormente
    
    puede_monitorear = (
        sesion_activa and 
        not sesion_finalizada and 
        not fecha_limite_vencida and 
        not ya_completado
    )
    
    # Mensaje de advertencia según el caso
    mensaje_advertencia = None
    tipo_advertencia = None  # 'info', 'warning', 'error'
    
    if ya_completado:
        mensaje_advertencia = 'Ya completaste este video anteriormente. Puedes verlo de nuevo pero no se registrarán nuevas métricas.'
        tipo_advertencia = 'info'
    elif sesion_finalizada:
        mensaje_advertencia = 'Esta sesión ha sido finalizada por el profesor. El video ya no está disponible para monitoreo.'
        tipo_advertencia = 'warning'
    elif not sesion_activa:
        mensaje_advertencia = 'Esta sesión aún no está activa. El profesor debe activarla para que puedas ser monitoreado.'
        tipo_advertencia = 'warning'
    elif fecha_limite_vencida:
        mensaje_advertencia = f'La fecha límite para ver este video ({sesion.fecha_limite.strftime("%d/%m/%Y %H:%M")}) ha pasado.'
        tipo_advertencia = 'error'
    
    context = {
        'sesion': sesion,
        'video_url': sesion.video.url,
        'progreso': progreso,
        'ya_completado': ya_completado,
        'tiene_metricas': tiene_metricas,
        'puede_monitorear': puede_monitorear,
        'sesion_activa': sesion_activa,
        'sesion_finalizada': sesion_finalizada,
        'fecha_limite_vencida': fecha_limite_vencida,
        'mensaje_advertencia': mensaje_advertencia,
        'tipo_advertencia': tipo_advertencia,
    }
    
    return render(request, 'recognition/ver_video.html', context)


# ============================================================================
# ESTADÍSTICAS DE SESIÓN (Profesor)
# ============================================================================

@login_required
def estadisticas_sesion(request, sesion_id):
    """
    Vista para ver estadísticas históricas de una sesión
    """
    if request.user.rol != 'profesor':
        messages.error(request, 'Acceso denegado. Solo profesores.')
        return HttpResponseForbidden('Acceso denegado')
    
    sesion = get_object_or_404(Sesion, id=sesion_id)
    
    # Verificar que el profesor sea el dueño de la sesión
    if sesion.profesor != request.user:
        messages.error(request, 'No tienes permiso para ver esta sesión')
        return HttpResponseForbidden('Acceso denegado')
    
    # Filtro opcional por estudiante (para ver detalle de uno solo)
    estudiante_id = request.GET.get('estudiante')
    
    # Obtener todos los estudiantes que participaron (una sola vez por estudiante)
    estudiantes_participantes = Usuario.objects.filter(
        metricas__sesion=sesion,
        rol='estudiante'
    ).distinct()
    
    estudiantes_qs = estudiantes_participantes
    if estudiante_id:
        estudiantes_qs = estudiantes_qs.filter(id=estudiante_id)
    
    # Estadísticas generales
    total_metricas = Metrica.objects.filter(sesion=sesion).count()
    total_alertas = Alerta.objects.filter(sesion=sesion).count()
    total_estudiantes = estudiantes_participantes.count()
    
    # Score promedio general
    score_promedio_general = Metrica.objects.filter(sesion=sesion).aggregate(
        Avg('score_atencion')
    )['score_atencion__avg'] or 0
    
    # Estadísticas por estudiante
    estadisticas_estudiantes = []
    for estudiante in estudiantes_qs:
        metricas_estudiante = Metrica.objects.filter(
            sesion=sesion,
            estudiante=estudiante
        )
        
        if metricas_estudiante.exists():
            score_promedio = metricas_estudiante.aggregate(
                Avg('score_atencion')
            )['score_atencion__avg'] or 0
            
            alertas_estudiante = Alerta.objects.filter(
                sesion=sesion,
                estudiante=estudiante
            )
            
            # Contar alertas por tipo (para mostrar en tabla)
            alertas_amarillas = alertas_estudiante.filter(tipo='amarilla').count()
            alertas_naranjas = alertas_estudiante.filter(tipo='naranja').count()
            alertas_rojas = alertas_estudiante.filter(tipo='roja').count()
            
            # Obtener última métrica para ver tiempo de monitoreo
            ultima_metrica = metricas_estudiante.order_by('-timestamp').first()
            primera_metrica = metricas_estudiante.order_by('timestamp').first()
            
            tiempo_monitoreo = 0
            if primera_metrica and ultima_metrica:
                tiempo_monitoreo = (ultima_metrica.timestamp - primera_metrica.timestamp).total_seconds() / 60  # minutos
            
            # Resumen de tipos de métricas (comportamientos observados)
            metricas_bajo_score = metricas_estudiante.filter(
                score_atencion__lt=sesion.umbral_score
            ).count()
            metricas_ojos_cerrados = metricas_estudiante.filter(
                eyes_closed=True
            ).count()
            metricas_mirando_fuera = metricas_estudiante.filter(
                looking_away=True
            ).count()
            metricas_celular = metricas_estudiante.filter(
                usando_celular=True
            ).count()
            
            estadisticas_estudiantes.append({
                'estudiante': estudiante,
                'score_promedio': round(score_promedio, 1),
                'total_metricas': metricas_estudiante.count(),
                'total_alertas': alertas_estudiante.count(),
                'alertas_amarillas': alertas_amarillas,
                'alertas_naranjas': alertas_naranjas,
                'alertas_rojas': alertas_rojas,
                'metricas_bajo_score': metricas_bajo_score,
                'metricas_ojos_cerrados': metricas_ojos_cerrados,
                'metricas_mirando_fuera': metricas_mirando_fuera,
                'metricas_celular': metricas_celular,
                'tiempo_monitoreo': round(tiempo_monitoreo, 1),
                'ultima_metrica': ultima_metrica,
            })
    
    # Ordenar por score promedio (menor a mayor para ver los que necesitan atención)
    estadisticas_estudiantes.sort(key=lambda x: x['score_promedio'])
    
    # Alertas pendientes de gestión (todas, ordenadas de más reciente a más antigua)
    alertas_pendientes = Alerta.objects.filter(
        sesion=sesion,
        gestionada=False
    ).order_by('-timestamp')
    
    # Gráfico de distribución de scores (últimas 100 métricas)
    metricas_recientes = Metrica.objects.filter(
        sesion=sesion
    ).order_by('-timestamp')[:100]
    
    context = {
        'sesion': sesion,
        'total_metricas': total_metricas,
        'total_alertas': total_alertas,
        'total_estudiantes': total_estudiantes,
        'score_promedio_general': round(score_promedio_general, 1),
        'estadisticas_estudiantes': estadisticas_estudiantes,
        'alertas_pendientes': alertas_pendientes,
        'metricas_recientes': metricas_recientes,
        'estudiantes_participantes': estudiantes_participantes,
        'filtro_estudiante': estudiante_id or '',
    }
    
    return render(request, 'recognition/estadisticas_sesion.html', context)


@login_required
def monitoreo_tiempo_real(request, sesion_id):
    """
    Vista para monitorear estadísticas en tiempo real de una sesión activa
    """
    if request.user.rol != 'profesor':
        messages.error(request, 'Acceso denegado. Solo profesores.')
        return HttpResponseForbidden('Acceso denegado')
    
    sesion = get_object_or_404(Sesion, id=sesion_id)
    
    # Verificar que el profesor sea el dueño de la sesión
    if sesion.profesor != request.user:
        messages.error(request, 'No tienes permiso para ver esta sesión')
        return HttpResponseForbidden('Acceso denegado')
    
    # Verificar que la sesión esté activa
    if not sesion.activa or sesion.finalizada:
        messages.warning(request, 'Esta sesión no está activa. Usa "Ver Estadísticas" para ver datos históricos.')
        return redirect('estadisticas_sesion', sesion_id=sesion_id)
    
    # Obtener estudiantes que están siendo monitoreados actualmente
    # (estudiantes con métricas en los últimos 5 minutos)
    desde = timezone.now() - timedelta(minutes=5)
    estudiantes_activos = Usuario.objects.filter(
        metricas__sesion=sesion,
        metricas__timestamp__gte=desde,
        rol='estudiante'
    ).distinct()
    
    # Estadísticas en tiempo real por estudiante
    estadisticas_tiempo_real = []
    for estudiante in estudiantes_activos:
        
        # Última métrica
        ultima_metrica = Metrica.objects.filter(
            sesion=sesion,
            estudiante=estudiante
        ).order_by('-timestamp').first()
        
        if ultima_metrica:
            # Métricas de los últimos 2 minutos
            desde_reciente = timezone.now() - timedelta(minutes=2)
            metricas_recientes = Metrica.objects.filter(
                sesion=sesion,
                estudiante=estudiante,
                timestamp__gte=desde_reciente
            )
            
            score_promedio_reciente = metricas_recientes.aggregate(
                Avg('score_atencion')
            )['score_atencion__avg'] or 0
            
            # Alertas recientes (últimos 5 minutos)
            alertas_recientes = Alerta.objects.filter(
                sesion=sesion,
                estudiante=estudiante,
                timestamp__gte=desde
            ).order_by('-timestamp')
            
            estadisticas_tiempo_real.append({
                'estudiante': estudiante,
                'ultima_metrica': ultima_metrica,
                'score_actual': ultima_metrica.score_atencion,
                'score_promedio_reciente': round(score_promedio_reciente, 1),
                'tiempo_desde_ultima': (timezone.now() - ultima_metrica.timestamp).total_seconds(),
                'alertas_recientes': alertas_recientes,
                'total_alertas_recientes': alertas_recientes.count(),
            })
    
    # Ordenar por score actual (menor primero)
    estadisticas_tiempo_real.sort(key=lambda x: x['score_actual'])
    
    context = {
        'sesion': sesion,
        'estadisticas_tiempo_real': estadisticas_tiempo_real,
        'total_estudiantes_activos': len(estadisticas_tiempo_real),
    }
    
    return render(request, 'recognition/monitoreo_tiempo_real.html', context)


@login_required
def gestionar_alertas(request, sesion_id):
    """
    Pantalla dedicada para que el profesor gestione las alertas de una sesión
    - Filtrar por estudiante
    - Filtrar por estado (pendientes / gestionadas / todas)
    - Marcar como gestionada
    - Eliminar alerta
    """
    if request.user.rol != 'profesor':
        messages.error(request, 'Acceso denegado. Solo profesores.')
        return HttpResponseForbidden('Acceso denegado')

    sesion = get_object_or_404(Sesion, id=sesion_id)

    # Verificar que el profesor sea el dueño de la sesión
    if sesion.profesor != request.user:
        messages.error(request, 'No tienes permiso para ver esta sesión')
        return HttpResponseForbidden('Acceso denegado')

    # Procesar acciones (POST)
    if request.method == 'POST':
        accion = request.POST.get('accion')
        alerta_id = request.POST.get('alerta_id')
        notas = request.POST.get('notas', '').strip()

        try:
            alerta = Alerta.objects.get(id=alerta_id, sesion=sesion)

            if accion == 'gestionar':
                alerta.gestionada = True
                alerta.gestionada_por = request.user
                alerta.fecha_gestion = timezone.now()
                if notas:
                    alerta.notas_profesor = notas
                alerta.save()
                messages.success(request, 'Alerta marcada como gestionada.')

            elif accion == 'eliminar':
                alerta.delete()
                messages.success(request, 'Alerta eliminada correctamente.')

        except Alerta.DoesNotExist:
            messages.error(request, 'La alerta seleccionada no existe.')

        # Redirección POST/REDIRECT/GET
        return redirect('gestionar_alertas', sesion_id=sesion.id)

    # Filtros (GET)
    estudiante_id = request.GET.get('estudiante')
    estado = request.GET.get('estado', 'todas')  # pendientes, gestionadas, todas

    alertas = Alerta.objects.filter(sesion=sesion).select_related('estudiante')

    if estudiante_id:
        alertas = alertas.filter(estudiante_id=estudiante_id)

    if estado == 'pendientes':
        alertas = alertas.filter(gestionada=False)
    elif estado == 'gestionadas':
        alertas = alertas.filter(gestionada=True)

    alertas = alertas.order_by('-timestamp')

    # Lista de estudiantes para el filtro
    estudiantes = Usuario.objects.filter(
        alertas_recibidas__sesion=sesion,
        rol='estudiante'
    ).distinct()

    context = {
        'sesion': sesion,
        'alertas': alertas,
        'estudiantes': estudiantes,
        'filtro_estudiante': estudiante_id or '',
        'filtro_estado': estado,
    }

    return render(request, 'recognition/gestionar_alertas.html', context)


# ============================================================================
# ADMIN: DECORADOR PARA VERIFICAR ADMIN
# ============================================================================

from functools import wraps

def admin_required(view_func):
    """Decorador que verifica que el usuario sea administrador"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not (request.user.is_superuser or request.user.rol == 'admin'):
            messages.error(request, 'Acceso denegado. Solo administradores.')
            return redirect('landing_page')
        return view_func(request, *args, **kwargs)
    return wrapper


# ============================================================================
# ADMIN: PANEL DE CONTROL
# ============================================================================

@admin_required
def admin_dashboard(request):
    """
    Dashboard principal de administración con estadísticas del sistema
    """
    # Estadísticas generales
    total_usuarios = Usuario.objects.count()
    total_profesores = Usuario.objects.filter(rol='profesor').count()
    total_estudiantes = Usuario.objects.filter(rol='estudiante').count()
    total_admins = Usuario.objects.filter(rol='admin').count() + Usuario.objects.filter(is_superuser=True).count()
    
    total_clases = Clase.objects.count()
    total_sesiones = Sesion.objects.count()
    sesiones_activas = Sesion.objects.filter(activa=True, finalizada=False).count()
    
    total_metricas = Metrica.objects.count()
    total_alertas = Alerta.objects.count()
    alertas_pendientes = Alerta.objects.filter(gestionada=False).count()
    
    # Usuarios recientes
    usuarios_recientes = Usuario.objects.order_by('-fecha_registro')[:10]
    
    # Actividad reciente (últimas métricas)
    actividad_reciente = Metrica.objects.select_related('estudiante', 'sesion').order_by('-timestamp')[:15]
    
    context = {
        'total_usuarios': total_usuarios,
        'total_profesores': total_profesores,
        'total_estudiantes': total_estudiantes,
        'total_admins': total_admins,
        'total_clases': total_clases,
        'total_sesiones': total_sesiones,
        'sesiones_activas': sesiones_activas,
        'total_metricas': total_metricas,
        'total_alertas': total_alertas,
        'alertas_pendientes': alertas_pendientes,
        'usuarios_recientes': usuarios_recientes,
        'actividad_reciente': actividad_reciente,
    }
    
    return render(request, 'recognition/admin/panel_admin.html', context)


# ============================================================================
# ADMIN: GESTIÓN DE USUARIOS
# ============================================================================

@admin_required
def admin_usuarios(request):
    """
    Lista y gestión de todos los usuarios del sistema
    """
    # Filtros
    rol_filtro = request.GET.get('rol', '')
    busqueda = request.GET.get('q', '')
    estado = request.GET.get('estado', '')
    
    usuarios = Usuario.objects.all().order_by('-fecha_registro')
    
    if rol_filtro:
        usuarios = usuarios.filter(rol=rol_filtro)
    
    if busqueda:
        usuarios = usuarios.filter(
            Q(username__icontains=busqueda) |
            Q(email__icontains=busqueda) |
            Q(first_name__icontains=busqueda) |
            Q(last_name__icontains=busqueda)
        )
    
    if estado == 'activo':
        usuarios = usuarios.filter(is_active=True)
    elif estado == 'inactivo':
        usuarios = usuarios.filter(is_active=False)
    
    context = {
        'usuarios': usuarios,
        'rol_filtro': rol_filtro,
        'busqueda': busqueda,
        'estado': estado,
        'total_usuarios': usuarios.count(),
    }

    # Si es una petición AJAX, devolver solo las filas de la tabla
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.GET.get('ajax') == '1':
        return render(request, 'recognition/admin/partials/_usuarios_rows.html', context)

    return render(request, 'recognition/admin/admin_usuarios.html', context)


@admin_required
def admin_crear_usuario(request):
    """
    Crear nuevo usuario desde el panel de admin
    """
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        rol = request.POST.get('rol', 'estudiante')
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        is_active = request.POST.get('is_active') == 'on'
        
        # Validaciones
        if not username:
            messages.error(request, 'El nombre de usuario es obligatorio')
            return redirect('admin_crear_usuario')
        
        if Usuario.objects.filter(username=username).exists():
            messages.error(request, 'Este nombre de usuario ya existe')
            return redirect('admin_crear_usuario')
        
        if email and Usuario.objects.filter(email=email).exists():
            messages.error(request, 'Este correo ya está registrado')
            return redirect('admin_crear_usuario')
        
        if len(password) < 4:
            messages.error(request, 'La contraseña debe tener al menos 4 caracteres')
            return redirect('admin_crear_usuario')
        
        # Crear usuario
        usuario = Usuario.objects.create_user(
            username=username,
            email=email,
            password=password,
            rol=rol,
            first_name=first_name,
            last_name=last_name,
            is_active=is_active
        )
        
        if rol == 'admin':
            usuario.is_staff = True
            usuario.save()
        
        messages.success(request, f'Usuario "{username}" creado exitosamente')
        return redirect('admin_usuarios')
    
    return render(request, 'recognition/admin/admin_usuario_form.html', {
        'modo': 'crear',
        'roles': Usuario.ROLES,
    })


@admin_required
def admin_editar_usuario(request, usuario_id):
    """
    Editar datos de un usuario existente
    """
    usuario = get_object_or_404(Usuario, id=usuario_id)
    
    if request.method == 'POST':
        usuario.email = request.POST.get('email', '').strip()
        usuario.rol = request.POST.get('rol', usuario.rol)
        usuario.first_name = request.POST.get('first_name', '').strip()
        usuario.last_name = request.POST.get('last_name', '').strip()
        usuario.is_active = request.POST.get('is_active') == 'on'
        
        # Verificar email único
        if usuario.email:
            if Usuario.objects.filter(email=usuario.email).exclude(id=usuario.id).exists():
                messages.error(request, 'Este correo ya está registrado por otro usuario')
                return redirect('admin_editar_usuario', usuario_id=usuario_id)
        
        usuario.is_staff = usuario.rol == 'admin'
        usuario.save()
        
        messages.success(request, f'Usuario "{usuario.username}" actualizado')
        return redirect('admin_usuarios')
    
    return render(request, 'recognition/admin/admin_usuario_form.html', {
        'modo': 'editar',
        'usuario': usuario,
        'roles': Usuario.ROLES,
    })


@admin_required
def admin_resetear_password(request, usuario_id):
    """
    Resetear contraseña de un usuario
    """
    usuario = get_object_or_404(Usuario, id=usuario_id)
    
    if request.method == 'POST':
        nueva_password = request.POST.get('nueva_password', '')
        confirmar_password = request.POST.get('confirmar_password', '')
        
        if len(nueva_password) < 4:
            messages.error(request, 'La contraseña debe tener al menos 4 caracteres')
            return redirect('admin_resetear_password', usuario_id=usuario_id)
        
        if nueva_password != confirmar_password:
            messages.error(request, 'Las contraseñas no coinciden')
            return redirect('admin_resetear_password', usuario_id=usuario_id)
        
        usuario.set_password(nueva_password)
        usuario.save()
        
        messages.success(request, f'Contraseña de "{usuario.username}" actualizada exitosamente')
        return redirect('admin_usuarios')
    
    return render(request, 'recognition/admin/admin_resetear_password.html', {
        'usuario': usuario,
    })


@admin_required  
def admin_toggle_usuario(request, usuario_id):
    """
    Activar/desactivar usuario
    """
    usuario = get_object_or_404(Usuario, id=usuario_id)
    
    # No permitir desactivarse a sí mismo
    if usuario.id == request.user.id:
        messages.error(request, 'No puedes desactivar tu propia cuenta')
        return redirect('admin_usuarios')
    
    usuario.is_active = not usuario.is_active
    usuario.save()
    
    estado = 'activado' if usuario.is_active else 'desactivado'
    messages.success(request, f'Usuario "{usuario.username}" {estado}')
    return redirect('admin_usuarios')


@admin_required
def admin_eliminar_usuario(request, usuario_id):
    """
    Eliminar usuario del sistema
    """
    usuario = get_object_or_404(Usuario, id=usuario_id)
    
    # No permitir eliminarse a sí mismo
    if usuario.id == request.user.id:
        messages.error(request, 'No puedes eliminar tu propia cuenta')
        return redirect('admin_usuarios')
    
    if request.method == 'POST':
        username = usuario.username
        usuario.delete()
        messages.success(request, f'Usuario "{username}" eliminado permanentemente')
        return redirect('admin_usuarios')
    
    return render(request, 'recognition/admin/admin_confirmar_eliminar.html', {
        'usuario': usuario,
    })


# ============================================================================
# ADMIN: GESTIÓN DE CLASES
# ============================================================================

@admin_required
def admin_clases(request):
    """
    Lista y gestión de todas las clases del sistema
    """
    busqueda = request.GET.get('q', '')
    profesor_filtro = request.GET.get('profesor', '')
    estado_filtro = request.GET.get('estado', '')  # 'activa', 'inactiva' o ''
    
    clases = Clase.objects.select_related('profesor').prefetch_related('estudiantes').order_by('-fecha_creacion')
    
    if busqueda:
        clases = clases.filter(
            Q(nombre__icontains=busqueda) |
            Q(codigo__icontains=busqueda) |
            Q(profesor__username__icontains=busqueda)
        )
    
    if profesor_filtro:
        clases = clases.filter(profesor_id=profesor_filtro)

    if estado_filtro == 'activa':
        clases = clases.filter(activa=True)
    elif estado_filtro == 'inactiva':
        clases = clases.filter(activa=False)
    
    profesores = Usuario.objects.filter(rol='profesor')
    
    context = {
        'clases': clases,
        'profesores': profesores,
        'busqueda': busqueda,
        'profesor_filtro': profesor_filtro,
        'estado_filtro': estado_filtro,
        'total_clases': clases.count(),
    }

    # Soporte para búsqueda interactiva (AJAX)
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.GET.get('ajax') == '1':
        return render(request, 'recognition/admin/partials/_clases_grid.html', context)

    return render(request, 'recognition/admin/admin_clases.html', context)


@admin_required
def admin_eliminar_clase(request, clase_id):
    """
    Eliminar clase del sistema
    """
    clase = get_object_or_404(Clase, id=clase_id)
    
    if request.method == 'POST':
        nombre = clase.nombre
        clase.delete()
        messages.success(request, f'Clase "{nombre}" eliminada permanentemente')
        return redirect('admin_clases')
    
    return render(request, 'recognition/admin/admin_confirmar_eliminar_clase.html', {
        'clase': clase,
    })


@admin_required
def admin_crear_clase(request):
    """
    Crear una nueva clase desde el panel de admin
    """
    profesores = Usuario.objects.filter(rol='profesor')
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        descripcion = request.POST.get('descripcion', '').strip()
        profesor_id = request.POST.get('profesor_id')
        activa = request.POST.get('activa') == 'on'

        if not nombre:
            messages.error(request, 'El nombre de la clase es obligatorio')
            return redirect('admin_crear_clase')

        try:
            profesor = profesores.get(id=profesor_id)
        except (Usuario.DoesNotExist, ValueError, TypeError):
            messages.error(request, 'Debes seleccionar un profesor válido')
            return redirect('admin_crear_clase')

        clase = Clase.objects.create(
            nombre=nombre,
            descripcion=descripcion,
            profesor=profesor,
            activa=activa,
        )
        messages.success(request, f'Clase "{clase.nombre}" creada correctamente')
        return redirect('admin_clases')

    context = {
        'clase': None,
        'profesores': profesores,
        'estudiantes_clase': [],
        'modo': 'crear',
    }
    return render(request, 'recognition/admin/admin_clase_form.html', context)


@admin_required
def admin_editar_clase(request, clase_id):
    """
    Editar datos de una clase y gestionar estudiantes (solo admin)
    """
    clase = get_object_or_404(Clase, id=clase_id)
    profesores = Usuario.objects.filter(rol='profesor')
    estudiantes_clase = EstudianteClase.objects.filter(clase=clase).select_related('estudiante')

    if request.method == 'POST':
        action = request.POST.get('action', 'actualizar')

        if action == 'actualizar':
            clase.nombre = request.POST.get('nombre', '').strip() or clase.nombre
            clase.descripcion = request.POST.get('descripcion', '').strip()

            profesor_id = request.POST.get('profesor_id')
            if profesor_id:
                try:
                    profesor = profesores.get(id=profesor_id)
                    clase.profesor = profesor
                except Usuario.DoesNotExist:
                    messages.error(request, 'Profesor seleccionado no válido')
                    return redirect('admin_editar_clase', clase_id=clase.id)

            clase.activa = request.POST.get('activa') == 'on'
            clase.save()
            messages.success(request, f'Clase "{clase.nombre}" actualizada correctamente')
            return redirect('admin_clases')

        elif action == 'agregar_estudiante':
            identificador = request.POST.get('estudiante_identificador', '').strip()
            if not identificador:
                messages.error(request, 'Debes ingresar un nombre de usuario o correo del estudiante')
                return redirect('admin_editar_clase', clase_id=clase.id)

            estudiante_qs = Usuario.objects.filter(
                Q(rol='estudiante'),
                Q(username__iexact=identificador) | Q(email__iexact=identificador)
            )
            estudiante = estudiante_qs.first()
            if not estudiante:
                messages.error(request, 'No se encontró un estudiante con ese usuario o correo')
                return redirect('admin_editar_clase', clase_id=clase.id)

            if EstudianteClase.objects.filter(clase=clase, estudiante=estudiante).exists():
                messages.info(request, 'Ese estudiante ya está inscrito en la clase')
                return redirect('admin_editar_clase', clase_id=clase.id)

            EstudianteClase.objects.create(clase=clase, estudiante=estudiante)
            messages.success(request, f'Estudiante \"{estudiante.username}\" agregado a la clase')
            return redirect('admin_editar_clase', clase_id=clase.id)

        elif action == 'eliminar_estudiante':
            estudiante_id = request.POST.get('estudiante_id')
            EstudianteClase.objects.filter(clase=clase, estudiante_id=estudiante_id).delete()
            messages.success(request, 'Estudiante eliminado de la clase')
            return redirect('admin_editar_clase', clase_id=clase.id)

    context = {
        'clase': clase,
        'profesores': profesores,
        'estudiantes_clase': estudiantes_clase,
    }

    return render(request, 'recognition/admin/admin_clase_form.html', context)


# ============================================================================
# ADMIN: ESTADÍSTICAS DEL SISTEMA
# ============================================================================

@admin_required
def admin_estadisticas(request):
    """
    Estadísticas detalladas del sistema
    """
    from django.db.models.functions import TruncDate
    
    # Rango de días para las gráficas
    rango_str = request.GET.get('rango', '30')
    try:
        rango_dias = int(rango_str)
    except ValueError:
        rango_dias = 30
    if rango_dias not in (7, 30, 90):
        rango_dias = 30
        rango_str = '30'
    
    # Usuarios por rol
    usuarios_por_rol = Usuario.objects.values('rol').annotate(total=Count('id'))
    
    # Registros por día (últimos N días)
    hace_n_dias = timezone.now() - timedelta(days=rango_dias)
    registros_por_dia = Usuario.objects.filter(
        fecha_registro__gte=hace_n_dias
    ).annotate(
        dia=TruncDate('fecha_registro')
    ).values('dia').annotate(total=Count('id')).order_by('dia')
    
    # Métricas por día (últimos N días)
    metricas_por_dia = Metrica.objects.filter(
        timestamp__gte=hace_n_dias
    ).annotate(
        dia=TruncDate('timestamp')
    ).values('dia').annotate(total=Count('id')).order_by('dia')
    
    # Score promedio de atención
    score_promedio_global = Metrica.objects.aggregate(
        promedio=Avg('score_atencion')
    )['promedio'] or 0
    
    # Top 10 clases con más estudiantes
    top_clases = Clase.objects.annotate(
        num_estudiantes=Count('estudiantes')
    ).order_by('-num_estudiantes')[:10]
    
    context = {
        'usuarios_por_rol': list(usuarios_por_rol),
        'registros_por_dia': list(registros_por_dia),
        'metricas_por_dia': list(metricas_por_dia),
        'score_promedio_global': round(score_promedio_global, 1),
        'top_clases': top_clases,
        'rango': rango_dias,
        'rango_str': rango_str,
    }
    
    return render(request, 'recognition/admin/admin_estadisticas.html', context)
