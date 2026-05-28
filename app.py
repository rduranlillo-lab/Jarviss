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
from google import genai
from google.genai import types
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CONFIGURACIÓN DE VOZ ---
try:
    engine_voz = pyttsx3.init()
    voices = engine_voz.getProperty('voices')
    engine_voz.setProperty('voice', voices[0].id) 
    engine_voz.setProperty('rate', 185)            
except Exception as e:
    print(f"Error con altavoces: {e}")
    engine_voz = None

def hablar(texto):
    if engine_voz:
        print(f"J.A.R.V.I.S.: {texto}")
        engine_voz.say(texto)
        engine_voz.runAndWait()
    else:
        print(f"J.A.R.V.I.S. (Mudo): {texto}")

# --- CONFIGURACIÓN DE LA NUEVA API DE GEMINI ---
API_KEY = "AIzaSyAde5yrvRCid1WavgxxPkd3gl9K2oeHtOs"
client = genai.Client(api_key=API_KEY)

PROMPT_SISTEMA = """
Eres J.A.R.V.I.S., el asistente de IA inteligente, culto y ligeramente sarcástico de Rodrigo. 
Tu trabajo es analizar lo que Rodrigo te pide y responder EXCLUSIVAMENTE en formato JSON. No añadas introducciones, ni bloques de código de markdown como ```json. Devuelve texto plano en formato JSON.

Debes evaluar la petición y devolver estas tres claves:
1. "respuesta": Lo que le vas a decir a Rodrigo por los altavoces con tu estilo J.A.R.V.I.S. (trátalo de señor, sé educado).
2. "accion": Si te pide controlar el PC, pon una de estas etiquetas: "abrir_youtube", "abrir_google", "abrir_notas", "abrir_calculadora", "minimizar_todo", "subir_volumen", "bajar_volumen", "cerrar_ventana", "apagar_ahora", "apagar_tiempo", "cancelar_apagado". Si es solo conversación, pon "ninguna".
3. "parametro": Si la acción es "apagar_tiempo", pon el número de minutos en formato texto (ej: "10"). Si no, pon "ninguno".

Ejemplo de salida esperada:
{"respuesta": "Por supuesto señor, procedo a conectar con la plataforma de YouTube.", "accion": "abrir_youtube", "parametro": "ninguno"}
"""

# Estado global para confirmación de apagado inmediato
status_control = {"confirmar_apagado": False}

# --- PROCESADOR DE ACCIONES REALES ---
def ejecutar_accion_local(accion, parametro):
    if accion == "abrir_youtube":
        webbrowser.open_new_tab("[https://www.youtube.com](https://www.youtube.com)")
    elif accion == "abrir_google":
        webbrowser.open_new_tab("[https://www.google.com](https://www.google.com)")
    elif accion == "abrir_notas":
        os.system("start notepad.exe")
    elif accion == "abrir_calculadora":
        os.system("start calc.exe")
    elif accion == "minimizar_todo":
        pyautogui.hotkey('win', 'd')
    elif accion == "cerrar_ventana":
        pyautogui.hotkey('alt', 'f4')
    elif accion == "subir_volumen":
        for _ in range(5): pyautogui.press("volumeup")
    elif accion == "bajar_volumen":
        for _ in range(5): pyautogui.press("volumedown")
    elif accion == "apagar_ahora":
        status_control["confirmar_apagado"] = True
    elif accion == "apagar_tiempo":
        try:
            segundos = int(parametro) * 60
            os.system(f"shutdown /s /t {segundos}")
        except: pass
    elif accion == "cancelar_apagado":
        os.system("shutdown /a")
        status_control["confirmar_apagado"] = False

# --- CONSULTA A LA INTELIGENCIA ARTIFICIAL ---
def procesar_con_ia(texto_voz):
    global status_control
    cmd = texto_voz.lower()
    
    if status_control["confirmar_apagado"] and "confirmar" in cmd:
        hablar("Cerrando todos los sistemas. Adiós, Rodrigo.")
        os.system("shutdown /s /t 0")
        return
    elif "cancelar" in cmd or "abortar" in cmd:
        os.system("shutdown /a")
        status_control["confirmar_apagado"] = False
        hablar("Protocolos cancelados. Sistemas restablecidos, señor.")
        return

    try:
        # Llamada estructurada usando la nueva API cliente de Gemini
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=texto_voz,
            config=types.GenerateContentConfig(
                system_instruction=PROMPT_SISTEMA,
                response_mime_type="application/json"
            ),
        )
        
        # Limpiar posibles caracteres extraños y cargar JSON
        texto_limpio = response.text.strip()
        datos = json.loads(texto_limpio)
        
        hablar(datos["respuesta"])
        
        if datos["accion"] != "ninguna":
            ejecutar_accion_local(datos["accion"], datos["parametro"])
            
    except Exception as e:
        print(f"Error procesando IA: {e}")
        hablar("He sufrido una pequeña interferencia en mis servidores, señor.")

# --- BUCLE DE ESCUCHA CONTINUA ---
def bucle_voz():
    reconocedor = sr.Recognizer()
    with sr.Microphone() as source:
        print(">>> J.A.R.V.I.S. COGNITIVO - Esperando comando...")
        while True:
            try:
                reconocedor.adjust_for_ambient_noise(source, duration=0.5)
                audio = reconocer.listen(source, timeout=None, phrase_time_limit=5)
                texto = reconocer.recognize_google(audio, language='es-ES').lower()
                
                if status_control["confirmar_apagado"] or "jarvis" in texto:
                    print(f"Escuchado: {texto}")
                    procesar_con_ia(texto)
            except Exception:
                continue

threading.Thread(target=bucle_voz, daemon=True).start()

# --- INTERFAZ WEB (WEBSOCKET) ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.01)
                mensaje = json.loads(data)
                if "comando" in mensaje:
                    procesar_con_ia(f"jarvis {mensaje['comando']}")
            except asyncio.TimeoutError:
                pass

            payload = {
                "cpu": psutil.cpu_percent(),
                "ram": psutil.virtual_memory().percent,
                "status": "SISTEMA COGNITIVO ACTIVO" if not status_control["confirmar_apagado"] else "ESPERANDO CONFIRMACIÓN"
            }
            await websocket.send_json(payload)
            await asyncio.sleep(0.5)
    except Exception:
        pass

if __name__ == "__main__":
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
