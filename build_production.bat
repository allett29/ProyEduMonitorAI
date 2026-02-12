@echo off
REM Script de build para producción en Windows
echo ========================================
echo Build para Producción - Emotion Recognition Lab
echo ========================================
echo.

echo [1/3] Compilando Tailwind CSS...
call npm run build-css-prod
if %errorlevel% neq 0 (
    echo ERROR: Fallo al compilar Tailwind CSS
    exit /b 1
)
echo ✓ Tailwind CSS compilado correctamente
echo.

echo [2/3] Recopilando archivos estáticos de Django...
python manage.py collectstatic --noinput
if %errorlevel% neq 0 (
    echo ERROR: Fallo al recopilar archivos estáticos
    exit /b 1
)
echo ✓ Archivos estáticos recopilados en staticfiles/
echo.

echo [3/3] Verificando configuración...
python manage.py check --deploy
if %errorlevel% neq 0 (
    echo ADVERTENCIA: Revisa la configuración de producción
)
echo.

echo ========================================
echo ✓ Build completado exitosamente
echo ========================================
echo.
echo Archivos listos para producción:
echo - static/css/tailwind.css (minificado)
echo - staticfiles/ (todos los archivos estáticos)
echo.
echo Próximos pasos:
echo 1. Configura DEBUG=False en settings.py
echo 2. Configura ALLOWED_HOSTS con tu dominio
echo 3. Configura SECRET_KEY desde variable de entorno
echo 4. Configura tu servidor web para servir staticfiles/
pause

