from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import Usuario, Clase, EstudianteClase, Sesion, Metrica, Alerta, SesionEstudiante


# ============================================================================
# ADMIN: USUARIO
# ============================================================================

@admin.register(Usuario)
class UsuarioAdmin(BaseUserAdmin):
    """
    Configuración del admin para el modelo Usuario
    """
    list_display = ['username', 'email', 'rol', 'foto_preview', 'is_active', 'fecha_registro']
    list_filter = ['rol', 'is_active', 'is_staff', 'fecha_registro']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering = ['-fecha_registro']
    
    # Agregar 'rol' y 'foto_perfil' a los fieldsets
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Información Adicional', {
            'fields': ('rol', 'foto_perfil', 'fecha_registro')
        }),
    )
    
    readonly_fields = ['fecha_registro']
    
    def foto_preview(self, obj):
        if obj.foto_perfil:
            return format_html('<img src="{}" width="40" height="40" style="border-radius: 50%;" />', obj.foto_perfil.url)
        return '❌'
    foto_preview.short_description = 'Foto'


# ============================================================================
# ADMIN: CLASE
# ============================================================================

@admin.register(Clase)
class ClaseAdmin(admin.ModelAdmin):
    """
    Configuración del admin para el modelo Clase
    """
    list_display = ['nombre', 'codigo', 'profesor', 'total_estudiantes_display', 'activa', 'fecha_creacion']
    list_filter = ['activa', 'fecha_creacion', 'profesor']
    search_fields = ['nombre', 'codigo', 'profesor__username']
    readonly_fields = ['codigo', 'fecha_creacion']
    ordering = ['-fecha_creacion']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('profesor', 'nombre', 'descripcion')
        }),
        ('Código de Acceso', {
            'fields': ('codigo',),
            'description': 'El código se genera automáticamente al crear la clase'
        }),
        ('Estado', {
            'fields': ('activa', 'fecha_creacion')
        }),
    )
    
    def total_estudiantes_display(self, obj):
        count = obj.total_estudiantes()
        return format_html('<strong>{}</strong> estudiante(s)', count)
    total_estudiantes_display.short_description = 'Estudiantes'


# ============================================================================
# ADMIN: ESTUDIANTE EN CLASE
# ============================================================================

@admin.register(EstudianteClase)
class EstudianteClaseAdmin(admin.ModelAdmin):
    """
    Configuración del admin para EstudianteClase
    """
    list_display = ['estudiante', 'clase', 'fecha_union']
    list_filter = ['fecha_union', 'clase']
    search_fields = ['estudiante__username', 'clase__nombre']
    readonly_fields = ['fecha_union']
    ordering = ['-fecha_union']
    
    autocomplete_fields = ['estudiante', 'clase']


# ============================================================================
# ADMIN: SESIÓN
# ============================================================================

@admin.register(Sesion)
class SesionAdmin(admin.ModelAdmin):
    """
    Configuración del admin para Sesion
    """
    list_display = [
        'titulo', 
        'tipo_badge', 
        'clase', 
        'profesor', 
        'estado_badge',
        'total_estudiantes_monitoreados',
        'alertas_badge',
        'fecha_creacion'
    ]
    
    list_filter = ['tipo', 'activa', 'finalizada', 'fecha_creacion', 'clase']
    search_fields = ['titulo', 'clase__nombre', 'profesor__username']
    readonly_fields = ['fecha_creacion', 'duracion_video_segundos']
    ordering = ['-fecha_creacion']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('clase', 'profesor', 'tipo', 'titulo', 'descripcion')
        }),
        ('Configuración de Sesión EN VIVO', {
            'fields': ('fecha_hora_inicio', 'duracion_minutos'),
            'classes': ('collapse',),
            'description': 'Solo para sesiones en vivo (Zoom/Meet)'
        }),
        ('Configuración de Sesión con VIDEO', {
            'fields': ('video', 'duracion_video_segundos', 'fecha_limite'),
            'classes': ('collapse',),
            'description': 'Solo para sesiones con video educativo'
        }),
        ('Estado', {
            'fields': ('activa', 'finalizada', 'fecha_creacion')
        }),
        ('Configuración de Alertas', {
            'fields': ('umbral_score', 'duracion_minima_alerta'),
            'description': 'Score mínimo: % de atención requerido. Duración mínima: segundos con score bajo antes de alerta'
        }),
    )
    
    def tipo_badge(self, obj):
        colors = {
            'en_vivo': '#4CAF50',
            'video': '#2196F3',
        }
        icons = {
            'en_vivo': '🎥',
            'video': '📹',
        }
        return format_html(
            '<span style="background: {}; color: white; padding: 3px 8px; border-radius: 5px;">{} {}</span>',
            colors.get(obj.tipo, '#999'),
            icons.get(obj.tipo, ''),
            obj.get_tipo_display()
        )
    tipo_badge.short_description = 'Tipo'
    
    def estado_badge(self, obj):
        if obj.finalizada:
            return format_html('<span style="background: #9E9E9E; color: white; padding: 3px 8px; border-radius: 5px;">✅ Finalizada</span>')
        elif obj.activa:
            return format_html('<span style="background: #4CAF50; color: white; padding: 3px 8px; border-radius: 5px;">🟢 Activa</span>')
        else:
            return format_html('<span style="background: #FFC107; color: black; padding: 3px 8px; border-radius: 5px;">⏸️ Pendiente</span>')
    estado_badge.short_description = 'Estado'
    
    def alertas_badge(self, obj):
        total = obj.total_alertas()
        rojas = obj.alertas_rojas_pendientes()
        
        if rojas > 0:
            return format_html(
                '<span style="background: #F44336; color: white; padding: 3px 8px; border-radius: 5px; font-weight: bold;">🚨 {} rojas pendientes</span>',
                rojas
            )
        elif total > 0:
            return format_html('<span style="color: #666;">{} alerta(s)</span>', total)
        return '✅ Sin alertas'
    alertas_badge.short_description = 'Alertas'


# ============================================================================
# ADMIN: MÉTRICA
# ============================================================================

@admin.register(Metrica)
class MetricaAdmin(admin.ModelAdmin):
    """
    Configuración del admin para Metrica
    """
    list_display = [
        'estudiante',
        'sesion',
        'score_badge',
        'ear_badge',
        'pose_info',
        'emocion_badge',
        'alertas_badge',
        'timestamp'
    ]
    
    list_filter = ['sesion', 'emocion', 'eyes_closed', 'looking_away', 'usando_celular', 'timestamp']
    search_fields = ['estudiante__username', 'sesion__titulo']
    readonly_fields = ['timestamp']
    ordering = ['-timestamp']
    
    fieldsets = (
        ('Información', {
            'fields': ('sesion', 'estudiante', 'timestamp')
        }),
        ('Score de Atención', {
            'fields': ('score_atencion',),
            'description': 'Score calculado: 0.2×EAR + 0.4×Pose + 0.4×Emoción'
        }),
        ('Eye Aspect Ratio (Somnolencia)', {
            'fields': ('ear', 'eyes_closed')
        }),
        ('Pose de Cabeza (Dirección)', {
            'fields': ('pose_yaw', 'pose_pitch', 'pose_roll', 'looking_away')
        }),
        ('Emoción Detectada', {
            'fields': ('emocion', 'emocion_confidence')
        }),
        ('Detección Adicional', {
            'fields': ('usando_celular',)
        }),
    )
    
    def score_badge(self, obj):
        score = obj.score_atencion
        if score >= 70:
            color = '#4CAF50'
            icon = '✅'
        elif score >= 50:
            color = '#FFC107'
            icon = '⚠️'
        else:
            color = '#F44336'
            icon = '🚨'
        
        return format_html(
            '<span style="background: {}; color: white; padding: 5px 10px; border-radius: 5px; font-weight: bold;">{} {:.1f}%</span>',
            color, icon, score
        )
    score_badge.short_description = 'Score'
    
    def ear_badge(self, obj):
        color = '#F44336' if obj.eyes_closed else '#4CAF50'
        icon = '😴' if obj.eyes_closed else '👀'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{} {:.3f}</span>',
            color, icon, obj.ear
        )
    ear_badge.short_description = 'EAR'
    
    def pose_info(self, obj):
        return format_html(
            'Y: {:.0f}° | P: {:.0f}° | R: {:.0f}°',
            obj.pose_yaw, obj.pose_pitch, obj.pose_roll
        )
    pose_info.short_description = 'Pose (Y/P/R)'
    
    def emocion_badge(self, obj):
        emociones_icons = {
            'happy': '😊',
            'sad': '😢',
            'angry': '😠',
            'surprised': '😮',
            'fearful': '😨',
            'disgusted': '🤢',
            'neutral': '😐',
        }
        icon = emociones_icons.get(obj.emocion, '❓')
        return format_html(
            '{} {} ({:.0f}%)',
            icon, obj.emocion.capitalize(), obj.emocion_confidence * 100
        )
    emocion_badge.short_description = 'Emoción'
    
    def alertas_badge(self, obj):
        badges = []
        if obj.eyes_closed:
            badges.append('<span style="background: #FF5722; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">😴 Ojos cerrados</span>')
        if obj.looking_away:
            badges.append('<span style="background: #FF9800; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">👀 Mirando fuera</span>')
        if obj.usando_celular:
            badges.append('<span style="background: #9C27B0; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">📱 Celular</span>')
        
        if badges:
            return format_html(' '.join(badges))
        return '✅'
    alertas_badge.short_description = 'Indicadores'


# ============================================================================
# ADMIN: ALERTA
# ============================================================================

@admin.register(Alerta)
class AlertaAdmin(admin.ModelAdmin):
    """
    Configuración del admin para Alerta
    """
    list_display = [
        'tipo_badge',
        'estudiante',
        'sesion',
        'penalizacion_badge',
        'estado_gestion_badge',
        'timestamp'
    ]
    
    list_filter = ['tipo', 'gestionada', 'timestamp', 'sesion']
    search_fields = ['estudiante__username', 'sesion__titulo', 'descripcion']
    readonly_fields = ['timestamp']
    ordering = ['-timestamp']
    
    fieldsets = (
        ('Información de la Alerta', {
            'fields': ('sesion', 'estudiante', 'tipo', 'timestamp', 'descripcion')
        }),
        ('Penalización', {
            'fields': ('penalizacion_puntos',)
        }),
        ('Gestión por Profesor', {
            'fields': ('gestionada', 'gestionada_por', 'fecha_gestion', 'notas_profesor')
        }),
    )
    
    def tipo_badge(self, obj):
        colors = {
            'amarilla': '#FFC107',
            'naranja': '#FF9800',
            'roja': '#F44336',
        }
        icons = {
            'amarilla': '🟨',
            'naranja': '🟧',
            'roja': '🟥',
        }
        return format_html(
            '<span style="background: {}; color: white; padding: 5px 10px; border-radius: 5px; font-weight: bold;">{} {}</span>',
            colors.get(obj.tipo, '#999'),
            icons.get(obj.tipo, ''),
            obj.get_tipo_display()
        )
    tipo_badge.short_description = 'Tipo'
    
    def penalizacion_badge(self, obj):
        if obj.penalizacion_puntos > 0:
            return format_html(
                '<span style="background: #E91E63; color: white; padding: 3px 8px; border-radius: 5px;">-{} pts</span>',
                obj.penalizacion_puntos
            )
        return '0 pts'
    penalizacion_badge.short_description = 'Penalización'
    
    def estado_gestion_badge(self, obj):
        if obj.gestionada:
            return format_html(
                '<span style="background: #4CAF50; color: white; padding: 3px 8px; border-radius: 5px;">✅ Gestionada</span><br><small>Por: {}</small>',
                obj.gestionada_por.username if obj.gestionada_por else 'N/A'
            )
        return format_html('<span style="background: #F44336; color: white; padding: 3px 8px; border-radius: 5px;">⏳ Pendiente</span>')
    estado_gestion_badge.short_description = 'Estado'


# ============================================================================
# CONFIGURACIÓN ADICIONAL DEL ADMIN
# ============================================================================

# Personalizar títulos del admin
admin.site.site_header = "Sistema de Monitoreo de Atención - Administración"
admin.site.site_title = "Admin - Monitoreo de Atención"
admin.site.index_title = "Panel de Administración"


# ============================================================================
# ADMIN: PROGRESO DE ESTUDIANTE EN SESIÓN
# ============================================================================

@admin.register(SesionEstudiante)
class SesionEstudianteAdmin(admin.ModelAdmin):
    """
    Configuración del admin para el modelo SesionEstudiante
    Permite ver el progreso de cada estudiante en cada sesión
    """
    list_display = [
        'estudiante', 
        'sesion', 
        'estado_badge', 
        'porcentaje_badge',
        'ultimo_segundo_visto',
        'fecha_inicio', 
        'fecha_fin'
    ]
    list_filter = ['estado', 'sesion__clase', 'fecha_inicio']
    search_fields = ['estudiante__username', 'sesion__titulo', 'sesion__clase__nombre']
    ordering = ['-fecha_inicio']
    
    readonly_fields = ['fecha_inicio', 'fecha_fin']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('sesion', 'estudiante', 'estado')
        }),
        ('Progreso', {
            'fields': ('porcentaje_visto', 'tiempo_total_visto', 'ultimo_segundo_visto')
        }),
        ('Fechas', {
            'fields': ('fecha_inicio', 'fecha_fin'),
            'classes': ['collapse']
        }),
    )
    
    def estado_badge(self, obj):
        colors = {
            'pendiente': '#FFC107',
            'en_progreso': '#2196F3',
            'completada': '#4CAF50',
            'abandonada': '#F44336'
        }
        icons = {
            'pendiente': '⏳',
            'en_progreso': '▶️',
            'completada': '✅',
            'abandonada': '❌'
        }
        return format_html(
            '<span style="background: {}; color: white; padding: 3px 8px; border-radius: 5px;">{} {}</span>',
            colors.get(obj.estado, '#999'),
            icons.get(obj.estado, ''),
            obj.get_estado_display()
        )
    estado_badge.short_description = 'Estado'
    
    def porcentaje_badge(self, obj):
        if obj.porcentaje_visto >= 90:
            color = '#4CAF50'
        elif obj.porcentaje_visto >= 50:
            color = '#FFC107'
        else:
            color = '#F44336'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}%</span>',
            color,
            round(obj.porcentaje_visto, 1)
        )
    porcentaje_badge.short_description = 'Progreso'
