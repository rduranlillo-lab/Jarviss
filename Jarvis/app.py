import psutil
import json
import asyncio
import webbrowser
import pyautogui
import threading
import speech_recognition as sr
import pyttsx3
import winsound
import os
import re
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()

# Permitir conexiones desde cualquier origen (necesario para GitHub Pages o local)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CONFIGURACIÓN DEL MOTOR DE VOZ ---
try:
    engine_voz = pyttsx3.init()
    voices = engine_voz.getProperty('voices')
    engine_voz.setProperty('voice', voices[0].id) # Voz predeterminada de Windows
    engine_voz.setProperty('rate', 185)            # Velocidad de habla óptima
except Exception as e:
    print(f"Aviso: No se pudo iniciar el motor de voz de salida: {e}")
    engine_voz = None

def hablar(texto):
    if engine_voz:
        print(f"J.A.R.V.I.S.: {texto}")
        engine_voz.say(texto)
        engine_voz.runAndWait()
    else:
        print(f"J.A.R.V.I.S. (Mudo): {texto}")

# Estado global para sistemas de seguridad
status_control = {"confirmar_apagado": False}

# --- PROCESADOR DE ACCIONES MAESTRO ---
def ejecutar_protocolo(comando):
    cmd = comando.lower()
    winsound.Beep(1000, 100) # Feedback sonoro de que escuchó
    
    # 1. PROTOCOLO DE APAGADO INTELIGENTE
    if "apagar" in cmd or "desconectar" in cmd:
        minutos = re.findall(r'\d+', cmd)
        if minutos:
            segundos = int(minutos[0]) * 60
            hablar(f"Entendido. Programando el apagado del sistema en {minutos[0]} minutos.")
            os.system(f"shutdown /s /t {segundos}")
        elif "ahora" in cmd or "instante" in cmd:
            status_control["confirmar_apagado"] = True
            hablar("¿Está seguro de que desea apagar el equipo inmediatamente? Diga 'Confirmar' para proceder.")
        else:
            hablar("Por favor, indique el tiempo o diga ahora.")

    elif "confirmar" in cmd and status_control["confirmar_apagado"]:
        hablar("Cerrando todos los sistemas. Adiós, Rodrigo.")
        os.system("shutdown /s /t 0")

    elif "cancelar" in cmd:
        os.system("shutdown /a")
        status_control["confirmar_apagado"] = False
        hablar("Protocolo de apagado abortado. Sistemas en línea.")

    # 2. CONTROL DE NAVEGACIÓN (WEB)
    elif "youtube" in cmd:
        hablar("Accediendo a YouTube.")
        webbrowser.open_new_tab("https://www.youtube.com")
        
    elif "google" in cmd:
        hablar("Abriendo el buscador, señor.")
        webbrowser.open_new_tab("https://www.google.com")

    # 3. CONTROL DE APLICACIONES LOCALES
    elif "escribir" in cmd or "notas" in cmd:
        hablar("Abriendo el editor de texto.")
        os.system("start notepad.exe")
        
    elif "calculadora" in cmd:
        hablar("Iniciando la calculadora del sistema.")
        os.system("start calc.exe")

    # 4. AUTOMATIZACIÓN DE INTERFAZ
    elif "cerrar" in cmd:
        hablar("Cerrando la ventana actual.")
        pyautogui.hotkey('alt', 'f4')
        
    elif "escritorio" in cmd or "minimizar" in cmd:
        pyautogui.hotkey('win', 'd')
        
    elif "volumen" in cmd:
        if "subir" in cmd or "más" in cmd:
            for _ in range(5): pyautogui.press("volumeup")
        else:
            for _ in range(5): pyautogui.press("volumedown")

# --- HILO DE ESCUCHA CONTINUA ---
def bucle_voz():
    reconocedor = sr.Recognizer()
    with sr.Microphone() as source:
        print(">>> J.A.R.V.I.S. CORE - Escucha activa iniciada")
        while True:
            try:
                # Ajuste rápido al ruido ambiente de la habitación
                reconocedor.adjust_for_ambient_noise(source, duration=0.5)
                audio = reconocedor.listen(source, timeout=None, phrase_time_limit=5)
                texto = reconocedor.recognize_google(audio, language='es-ES').lower()
                
                if status_control["confirmar_apagado"]:
                    ejecutar_protocolo(texto)
                elif "jarvis" in texto:
                    print(f"Audio detectado: {texto}")
                    ejecutar_protocolo(texto)
            except Exception:
                continue

# Lanzar el hilo de voz en paralelo para no congelar los WebSockets
threading.Thread(target=bucle_voz, daemon=True).start()

# --- CANAL DE COMUNICACIÓN (WEBSOCKET) ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            try:
                # Escuchar si se pulsa un botón en la web
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.01)
                mensaje = json.loads(data)
                if "comando" in mensaje:
                    ejecutar_protocolo(mensaje["comando"])
            except asyncio.TimeoutError:
                pass

            # Enviar telemetría del hardware al Reactor Arc de la web
            payload = {
                "cpu": psutil.cpu_percent(),
                "ram": psutil.virtual_memory().percent,
                "status": "CONTROL TOTAL ACTIVO"
            }
            await websocket.send_json(payload)
            await asyncio.sleep(0.5)
    except Exception:
        pass

if __name__ == "__main__":
    # Cambiado a 0.0.0.0 para que sea accesible desde otros dispositivos si lo deseas
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)