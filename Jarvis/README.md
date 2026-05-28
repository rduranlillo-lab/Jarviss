# J.A.R.V.I.S. - Asistente de Voz y Control de Escritorio

Este es un asistente virtual inspirado en J.A.R.V.I.S. (Iron Man) que monitoriza los recursos de un procesador Intel Core i7-8700T, cuenta con una interfaz web reactiva (Reactor Arc) y procesa comandos de voz avanzados con confirmación de seguridad para interactuar directamente con Windows.

## 🚀 Características
- **Control por Voz Estilo Stark:** Reconocimiento continuo usando micrófono mediante la palabra clave "Jarvis".
- **Feedback Vocal:** Respuestas de voz sintetizada dirigidas por los altavoces del ordenador.
- **Protocolo de Apagado Inteligente:** Capacidad de apagar el PC en un tiempo definido ("en 10 minutos") o apagado instantáneo con requerimiento de voz de "Confirmar".
- **Automatización Completa:** Apertura de pestañas del navegador (YouTube, Google), ejecución de programas internos (Calculadora, Bloc de notas), control del volumen maestro y atajos de teclado.
- **Telemetría en tiempo real:** Visualización gráfica en HTML del consumo de CPU y RAM a través de WebSockets de alta velocidad.

## 🛠️ Requisitos e Instalación

Para instalar las dependencias necesarias de Python, ejecuta el siguiente comando en tu terminal:

```bash
pip install SpeechRecognition pyttsx3 PyAudio pyautogui psutil fastapi uvicorn[standard]