from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import FileExtensionValidator
import random
import string


# ============================================================================
# MODELO: USUARIO CON ROLES
# ============================================================================

class Usuario(AbstractUser):
    """
    Modelo de usuario extendido con roles y perfil
    Roles: admin, profesor, estudiante
    """
    ROLES = [
        ('admin', 'Administrador'),
        ('profesor', 'Profesor'),
        ('estudiante', 'Estudiante'),
    ]
    
    rol = models.CharField(
        max_length=20, 
        choices=ROLES, 
        default='estudiante',
        verbose_name='Rol'
    )
    
    foto_perfil = models.ImageField(
        upload_to='perfiles/',
        blank=True,
        null=True,
        verbose_name='Foto de Perfil'
    )
    
    fecha_registro = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Registro'
    )
    
    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
        ordering = ['-fecha_registro']
    
    def __str__(self):
        return f"{self.username} ({self.get_rol_display()})"
    
    def es_admin(self):
        return self.rol == 'admin' or self.is_superuser
    
    def es_profesor(self):
        return self.rol == 'profesor'
    
    def es_estudiante(self):
        return self.rol == 'estudiante'


# ============================================================================
# MODELO: CLASE
# ============================================================================

class Clase(models.Model):
    """
    Clase creada por un profesor con código único de acceso
    """
    profesor = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='clases_creadas',
        limit_choices_to={'rol': 'profesor'},
        verbose_name='Profesor'
    )
    
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre de la Clase'
    )
    
    descripcion = models.TextField(
        blank=True,
        verbose_name='Descripción'
    )
    
    codigo = models.CharField(
        max_length=10,
        unique=True,
        editable=False,
        verbose_name='Código de Acceso'
    )
    
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )
    
    activa = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    
    class Meta:
        verbose_name = 'Clase'
        verbose_name_plural = 'Clases'
        ordering = ['-fecha_creacion']
    
    def save(self, *args, **kwargs):
        if not self.codigo:
            # Generar código único de 6 caracteres
            self.codigo = self.generar_codigo_unico()
        super().save(*args, **kwargs)
    
    def generar_codigo_unico(self):
        """Genera un código único de 6 caracteres alfanuméricos"""
        while True:
            codigo = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            if not Clase.objects.filter(codigo=codigo).exists():
                return codigo
    
    def __str__(self):
        return f"{self.nombre} ({self.codigo})"
    
    def total_estudiantes(self):
        return self.estudiantes.count()
    
    def total_sesiones(self):
        return self.sesiones.count()


# ============================================================================
# MODELO: ESTUDIANTE EN CLASE (Relación Many-to-Many)
# ============================================================================

class EstudianteClase(models.Model):
    """
    Relación entre estudiante y clase
    Un estudiante puede estar en múltiples clases
    """
    estudiante = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='clases_inscritas',
        limit_choices_to={'rol': 'estudiante'},
        verbose_name='Estudiante'
    )
    
    clase = models.ForeignKey(
        Clase,
        on_delete=models.CASCADE,
        related_name='estudiantes',
        verbose_name='Clase'
    )
    
    fecha_union = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Unión'
    )
    
    class Meta:
        unique_together = ['estudiante', 'clase']
        verbose_name = 'Estudiante en Clase'
        verbose_name_plural = 'Estudiantes en Clases'
        ordering = ['-fecha_union']
    
    def __str__(self):
        return f"{self.estudiante.username} → {self.clase.nombre}"


# ============================================================================
# MODELO: SESIÓN (EN VIVO o VIDEO)
# ============================================================================

class Sesion(models.Model):
    """
    Sesión de monitoreo: puede ser EN VIVO (Zoom/Meet) o VIDEO educativo
    """
    TIPOS = [
        ('en_vivo', 'Sesión en Vivo'),
        ('video', 'Video Educativo'),
    ]
    
    clase = models.ForeignKey(
        Clase,
        on_delete=models.CASCADE,
        related_name='sesiones',
        verbose_name='Clase'
    )
    
    profesor = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='sesiones_creadas',
        limit_choices_to={'rol': 'profesor'},
        verbose_name='Profesor'
    )
    
    tipo = models.CharField(
        max_length=10,
        choices=TIPOS,
        verbose_name='Tipo de Sesión'
    )
    
    titulo = models.CharField(
        max_length=200,
        verbose_name='Título'
    )
    
    descripcion = models.TextField(
        blank=True,
        verbose_name='Descripción'
    )
    
    # ===== PARA TIPO "en_vivo" =====
    fecha_hora_inicio = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Fecha y Hora de Inicio',
        help_text='Para sesiones en vivo'
    )
    
    duracion_minutos = models.IntegerField(
        blank=True,
        null=True,
        verbose_name='Duración (minutos)',
        help_text='Duración estimada de la sesión en vivo'
    )
    
    # ===== PARA TIPO "video" =====
    video = models.FileField(
        upload_to='videos/%Y/%m/',
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=['mp4', 'avi', 'mov', 'mkv'])],
        verbose_name='Archivo de Video',
        help_text='Formatos permitidos: mp4, avi, mov, mkv (máx 500MB)'
    )
    
    duracion_video_segundos = models.IntegerField(
        blank=True,
        null=True,
        verbose_name='Duración del Video (segundos)',
        help_text='Calculado automáticamente'
    )
    
    fecha_limite = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Fecha Límite',
        help_text='Fecha límite para completar el video'
    )
    
    # ===== ESTADO =====
    activa = models.BooleanField(
        default=False,
        verbose_name='Activa'
    )
    
    finalizada = models.BooleanField(
        default=False,
        verbose_name='Finalizada'
    )
    
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )
    
    # ===== CONFIGURACIÓN DE ALERTAS =====
    umbral_score = models.IntegerField(
        default=50,
        verbose_name='Umbral de Score (%)',
        help_text='Score mínimo aceptable antes de generar alerta'
    )
    
    duracion_minima_alerta = models.IntegerField(
        default=30,
        verbose_name='Duración Mínima para Alerta (segundos)',
        help_text='Tiempo mínimo con score bajo antes de alerta'
    )
    
    class Meta:
        verbose_name = 'Sesión'
        verbose_name_plural = 'Sesiones'
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"{self.titulo} ({self.get_tipo_display()}) - {self.clase.nombre}"
    
    def total_estudiantes_monitoreados(self):
        """Retorna cuántos estudiantes tienen métricas en esta sesión"""
        return self.metricas.values('estudiante').distinct().count()
    
    def total_alertas(self):
        return self.alertas.count()
    
    def alertas_rojas_pendientes(self):
        return self.alertas.filter(tipo='roja', gestionada=False).count()


# ============================================================================
# MODELO: MÉTRICA (Reemplaza EmotionRecord)
# ============================================================================

class Metrica(models.Model):
    """
    Métrica de atención capturada en tiempo real
    Incluye: Score de atención, EAR, Pose, Emoción
    """
    sesion = models.ForeignKey(
        Sesion,
        on_delete=models.CASCADE,
        related_name='metricas',
        verbose_name='Sesión'
    )
    
    estudiante = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='metricas',
        limit_choices_to={'rol': 'estudiante'},
        verbose_name='Estudiante'
    )
    
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha y Hora'
    )
    
    # ===== SCORE DE ATENCIÓN (0-100%) =====
    score_atencion = models.FloatField(
        verbose_name='Score de Atención (%)',
        help_text='Calculado con fórmula: 0.2×EAR + 0.4×Pose + 0.4×Emoción'
    )
    
    # ===== EYE ASPECT RATIO (Somnolencia) =====
    ear = models.FloatField(
        verbose_name='EAR (Eye Aspect Ratio)',
        help_text='Valor entre 0.15-0.35. <0.2 indica ojos cerrados'
    )
    
    eyes_closed = models.BooleanField(
        default=False,
        verbose_name='Ojos Cerrados'
    )
    
    # ===== POSE DE CABEZA (Dirección) =====
    pose_yaw = models.FloatField(
        verbose_name='Yaw (Rotación Horizontal)',
        help_text='Grados -90 a +90. 0 = mirando al frente'
    )
    
    pose_pitch = models.FloatField(
        verbose_name='Pitch (Rotación Vertical)',
        help_text='Grados -90 a +90. 0 = mirando al frente'
    )
    
    pose_roll = models.FloatField(
        verbose_name='Roll (Rotación Lateral)',
        help_text='Grados -45 a +45. 0 = cabeza recta'
    )
    
    looking_away = models.BooleanField(
        default=False,
        verbose_name='Mirando Fuera de Pantalla'
    )
    
    # ===== EMOCIÓN DETECTADA =====
    emocion = models.CharField(
        max_length=20,
        verbose_name='Emoción',
        help_text='happy, sad, angry, surprised, fearful, disgusted, neutral'
    )
    
    emocion_confidence = models.FloatField(
        verbose_name='Confianza de Emoción',
        help_text='Valor entre 0-1'
    )
    
    # ===== DETECCIÓN DE CELULAR (Opcional) =====
    usando_celular = models.BooleanField(
        default=False,
        verbose_name='Usando Celular',
        help_text='Detectado por pose extrema (<-45° pitch)'
    )
    
    class Meta:
        verbose_name = 'Métrica'
        verbose_name_plural = 'Métricas'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['sesion', 'estudiante', '-timestamp']),
            models.Index(fields=['sesion', '-timestamp']),
        ]
    
    def __str__(self):
        return f"{self.estudiante.username} - {self.score_atencion:.1f}% - {self.timestamp.strftime('%H:%M:%S')}"


# ============================================================================
# MODELO: ALERTA (Amarilla, Naranja, Roja)
# ============================================================================

class Alerta(models.Model):
    """
    Alertas generadas cuando el score de atención está bajo
    Progresión: Amarilla → Naranja → Roja
    """
    TIPOS = [
        ('amarilla', '🟨 Primera Advertencia'),
        ('naranja', '🟧 Segunda Advertencia'),
        ('roja', '🟥 Alerta Crítica'),
    ]
    
    sesion = models.ForeignKey(
        Sesion,
        on_delete=models.CASCADE,
        related_name='alertas',
        verbose_name='Sesión'
    )
    
    estudiante = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='alertas_recibidas',
        limit_choices_to={'rol': 'estudiante'},
        verbose_name='Estudiante'
    )
    
    tipo = models.CharField(
        max_length=10,
        choices=TIPOS,
        verbose_name='Tipo de Alerta'
    )
    
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha y Hora'
    )
    
    descripcion = models.TextField(
        verbose_name='Descripción',
        help_text='Descripción automática de la alerta'
    )
    
    # ===== GESTIÓN DE PENALIZACIÓN =====
    penalizacion_puntos = models.IntegerField(
        default=0,
        verbose_name='Penalización (puntos)',
        help_text='Puntos de penalización asignados'
    )
    
    gestionada = models.BooleanField(
        default=False,
        verbose_name='Gestionada',
        help_text='Indica si el profesor ya revisó esta alerta'
    )
    
    gestionada_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='alertas_gestionadas',
        verbose_name='Gestionada Por'
    )
    
    fecha_gestion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Gestión'
    )
    
    notas_profesor = models.TextField(
        blank=True,
        verbose_name='Notas del Profesor',
        help_text='Comentarios del profesor al gestionar la alerta'
    )
    
    class Meta:
        verbose_name = 'Alerta'
        verbose_name_plural = 'Alertas'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['sesion', 'estudiante', '-timestamp']),
            models.Index(fields=['tipo', 'gestionada']),
        ]
    
    def __str__(self):
        return f"{self.get_tipo_display()} - {self.estudiante.username} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"
    
    def save(self, *args, **kwargs):
        # Asignar penalización por defecto según tipo si no se especificó
        if self.penalizacion_puntos == 0:
            penalizaciones = {
                'amarilla': 0,
                'naranja': 5,
                'roja': 10,
            }
            self.penalizacion_puntos = penalizaciones.get(self.tipo, 0)
        
        super().save(*args, **kwargs)


# ============================================================================
# MODELO: PROGRESO DE ESTUDIANTE EN SESIÓN
# ============================================================================

class SesionEstudiante(models.Model):
    """
    Rastrea el progreso de cada estudiante en cada sesión de video.
    Permite saber si un estudiante ya inició, completó o abandonó una sesión.
    """
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('en_progreso', 'En Progreso'),
        ('completada', 'Completada'),
        ('abandonada', 'Abandonada'),
    ]
    
    sesion = models.ForeignKey(
        Sesion,
        on_delete=models.CASCADE,
        related_name='progreso_estudiantes',
        verbose_name='Sesión'
    )
    
    estudiante = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='progreso_sesiones',
        limit_choices_to={'rol': 'estudiante'},
        verbose_name='Estudiante'
    )
    
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default='pendiente',
        verbose_name='Estado'
    )
    
    fecha_inicio = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Inicio'
    )
    
    fecha_fin = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Finalización'
    )
    
    porcentaje_visto = models.FloatField(
        default=0,
        verbose_name='Porcentaje Visto (%)',
        help_text='Porcentaje del video que el estudiante ha visto'
    )
    
    tiempo_total_visto = models.IntegerField(
        default=0,
        verbose_name='Tiempo Total Visto (segundos)',
        help_text='Tiempo total que el estudiante estuvo viendo el video'
    )
    
    ultimo_segundo_visto = models.IntegerField(
        default=0,
        verbose_name='Último Segundo Visto',
        help_text='Posición del video donde se quedó el estudiante'
    )
    
    class Meta:
        unique_together = ['sesion', 'estudiante']
        verbose_name = 'Progreso de Estudiante en Sesión'
        verbose_name_plural = 'Progreso de Estudiantes en Sesiones'
        ordering = ['-fecha_inicio']
    
    def __str__(self):
        return f"{self.estudiante.username} - {self.sesion.titulo} ({self.get_estado_display()})"
    
    def puede_enviar_metricas(self):
        """Verifica si el estudiante puede enviar nuevas métricas"""
        return self.estado != 'completada'
