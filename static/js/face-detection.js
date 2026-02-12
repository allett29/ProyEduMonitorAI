// Configuración de la cámara y detección facial
let video = document.getElementById('video');
let canvas = document.getElementById('canvas');
let ctx = canvas.getContext('2d');
let emotionDisplay = document.getElementById('emotion-display');
let startBtn = document.getElementById('start-btn');
let stopBtn = document.getElementById('stop-btn');
let stream = null;
let isDetecting = false;

// Iniciar la cámara
async function startCamera() {
    try {
        stream = await navigator.mediaDevices.getUserMedia({ 
            video: { 
                width: 640, 
                height: 480 
            } 
        });
        video.srcObject = stream;
        startBtn.disabled = true;
        stopBtn.disabled = false;
        isDetecting = true;
        detectEmotions();
    } catch (error) {
        console.error('Error al acceder a la cámara:', error);
        emotionDisplay.textContent = 'Error: No se pudo acceder a la cámara';
    }
}

// Detener la cámara
function stopCamera() {
    if (stream) {
        stream.getTracks().forEach(track => track.stop());
        stream = null;
    }
    isDetecting = false;
    startBtn.disabled = false;
    stopBtn.disabled = true;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    emotionDisplay.textContent = '';
}

// Detectar emociones (función base - se puede extender con ML)
function detectEmotions() {
    if (!isDetecting) return;
    
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    
    // Aquí se integraría la lógica de detección de emociones
    // Por ejemplo, usando TensorFlow.js o una API externa
    emotionDisplay.textContent = 'Detección activa...';
    
    requestAnimationFrame(detectEmotions);
}

// Event listeners
startBtn.addEventListener('click', startCamera);
stopBtn.addEventListener('click', stopCamera);

