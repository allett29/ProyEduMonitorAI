from django.urls import path
from . import views

urlpatterns = [
    # ===== AUTENTICACIÓN =====
    path('', views.landing_page, name='landing_page'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('registro/estudiante/', views.registro_estudiante, name='registro_estudiante'),
    path('registro/profesor/', views.registro_profesor, name='registro_profesor'),
    path('redirect/', views.redirect_by_role, name='redirect_by_role'),
    
    # ===== DASHBOARDS =====
    path('dashboard/profesor/', views.dashboard_profesor, name='dashboard_profesor'),
    path('dashboard/estudiante/', views.dashboard_estudiante, name='dashboard_estudiante'),
    
    # ===== GESTIÓN DE CLASES =====
    path('clases/crear/', views.crear_clase, name='crear_clase'),
    path('clases/profesor/', views.mis_clases_profesor, name='mis_clases_profesor'),
    path('clases/estudiante/', views.mis_clases_estudiante, name='mis_clases_estudiante'),
    path('clases/unirse/', views.unirse_clase, name='unirse_clase'),
    path('clases/<int:clase_id>/', views.detalle_clase, name='detalle_clase'),
    
    # ===== GESTIÓN DE SESIONES =====
    path('clases/<int:clase_id>/sesion/crear/', views.crear_sesion, name='crear_sesion'),
    path('sesiones/<int:sesion_id>/toggle/', views.toggle_sesion, name='toggle_sesion'),
    path('sesiones/<int:sesion_id>/finalizar/', views.finalizar_sesion, name='finalizar_sesion'),
    
    # ===== ESTADÍSTICAS (Profesor) =====
    path('sesiones/<int:sesion_id>/estadisticas/', views.estadisticas_sesion, name='estadisticas_sesion'),
    path('sesiones/<int:sesion_id>/monitoreo-tiempo-real/', views.monitoreo_tiempo_real, name='monitoreo_tiempo_real'),
    path('sesiones/<int:sesion_id>/alertas/', views.gestionar_alertas, name='gestionar_alertas'),
    
    # ===== MONITOREO EN TIEMPO REAL =====
    path('sesiones/<int:sesion_id>/monitoreo-vivo/', views.monitoreo_vivo, name='monitoreo_vivo'),
    path('sesiones/<int:sesion_id>/ver-video/', views.ver_video, name='ver_video'),
    
    # ===== API DE MÉTRICAS =====
    path('api/metricas/guardar/', views.save_metrica, name='save_metrica'),
    path('api/sesiones/<int:sesion_id>/finalizar/', views.finalizar_monitoreo, name='finalizar_monitoreo'),
    
    # ===== PANEL DE ADMINISTRACIÓN =====
    path('panel-admin/', views.admin_dashboard, name='admin_dashboard'),
    path('panel-admin/usuarios/', views.admin_usuarios, name='admin_usuarios'),
    path('panel-admin/usuarios/crear/', views.admin_crear_usuario, name='admin_crear_usuario'),
    path('panel-admin/usuarios/<int:usuario_id>/editar/', views.admin_editar_usuario, name='admin_editar_usuario'),
    path('panel-admin/usuarios/<int:usuario_id>/resetear-password/', views.admin_resetear_password, name='admin_resetear_password'),
    path('panel-admin/usuarios/<int:usuario_id>/toggle/', views.admin_toggle_usuario, name='admin_toggle_usuario'),
    path('panel-admin/usuarios/<int:usuario_id>/eliminar/', views.admin_eliminar_usuario, name='admin_eliminar_usuario'),
    path('panel-admin/clases/', views.admin_clases, name='admin_clases'),
    path('panel-admin/clases/crear/', views.admin_crear_clase, name='admin_crear_clase'),
    path('panel-admin/clases/<int:clase_id>/editar/', views.admin_editar_clase, name='admin_editar_clase'),
    path('panel-admin/clases/<int:clase_id>/eliminar/', views.admin_eliminar_clase, name='admin_eliminar_clase'),
    path('panel-admin/estadisticas/', views.admin_estadisticas, name='admin_estadisticas'),
]
