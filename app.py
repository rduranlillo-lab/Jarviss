import psutil
import json
import asyncio
import os
import threading
import speech_recognition as sr
import pyttsx3
import winsound
import pyautogui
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

# --- CONFIGURACIÓN DE VOZ (SALIDA) ---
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

# --- CONFIGURACIÓN DE LA API DE GEMINI ---
API_KEY = "AIzaSyAde5yrvRCid1WavgxxPkd3gl9K2oeHtOs"
client = genai.Client(api_key=API_KEY)

PROMPT_SISTEMA = """
Eres J.A.R.V.I.S., el asistente de IA inteligente, culto y ligeramente sarcástico de Rodrigo. 
Tu trabajo es analizar lo que Rodrigo te pide y responder EXCLUSIVAMENTE en formato JSON plano, sin bloques de código markdown como ```json.

Debes evaluar la petición y devolver estas tres claves:
1. "respuesta": Lo que le vas a decir a Rodrigo por los altavoces con tu estilo J.A.R.V.I.S. (trátalo de señor, sé educado).
2. "accion": Si te pide controlar el PC, pon una de estas etiquetas: "abrir_youtube", "abrir_google", "abrir_notas", "abrir_calculadora", "minimizar_todo", "subir_volumen", "bajar_volumen", "cerrar_ventana", "apagar_ahora", "apagar_tiempo", "cancelar_apagado". Si es solo conversación o pregunta general, pon "ninguna".
3. "parametro": Si la acción es "apagar_tiempo", pon el número de minutos. Si no, pon "ninguno".
"""

status_control = {"confirmar_apagado": False}

# --- PROCESADOR DE ACCIONES CONTROLADO (MÉTODO NATIVO) ---
def ejecutar_accion_local(accion, texto_origen):
    cmd = texto_origen.lower()
    
    # Forzar YouTube si la palabra está en la frase (Filtro de seguridad anti-errores de la IA)
    if "youtube" in cmd or accion == "abrir_youtube":
        print("[SISTEMA] Abriendo YouTube por comando nativo...")
        os.system("start [https://www.youtube.com](https://www.youtube.com)")
    elif "google" in cmd or accion == "abrir_google":
        print("[SISTEMA] Abriendo Google...")
        os.system("start [https://www.google.com](https://www.google.com)")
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
    elif accion == "cancelar_apagado":
        os.system("shutdown /a")
        status_control["confirmar_apagado"] = False

# --- CONSULTA ASÍNCRONA A LA IA (EVITA CONGELAR EL MICRO) ---
def consultar_gemini_en_hilo(texto_voz):
    global status_control
    cmd = texto_voz.lower()
    
    if status_control["confirmar_apagado"] and "confirmar" in cmd:
        hablar("Cerrando todos los sistemas. Adiós, Rodrigo.")
        os.system("shutdown /s /t 0")
        return
    elif "cancelar" in cmd or "abortar" in cmd:
        os.system("shutdown /a")
        status_control["confirmar_apagado"] = False
        hablar("Protocolos cancelados, señor.")
        return

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=texto_voz,
            config=types.GenerateContentConfig(
                system_instruction=PROMPT_SISTEMA,
                response_mime_type="application/json"
            ),
        )
        
        datos = json.loads(response.text.strip())
        hablar(datos["respuesta"])
        
        # Ejecutamos pasando también el texto original para el doble chequeo
        ejecutar_accion_local(datos["accion"], texto_voz)
            
    except Exception as e:
        print(f"Error en IA: {e}")
        hablar("Interferencia en la red, señor. Inténtelo de nuevo.")

def procesar_con_ia(texto_voz):
    # Lanzamos la petición a Gemini en un hilo separado para que el micro siga escuchando al instante
    threading.Thread(target=consultar_gemini_en_hilo, args=(texto_voz,), daemon=True).start()

# --- BUCLE DE ESCUCHA ROBUSTO ---
def bucle_voz():
    reconocedor = sr.Recognizer()
    # Ajustamos umbrales para que sea más sensible a tu voz
    reconocedor.dynamic_energy_threshold = False
    reconocedor.energy_threshold = 300 
    
    with sr.Microphone() as source:
        print(">>> J.A.R.V.I.S. AUDIO - Calibrando silencio de la habitación...")
        reconocedor.adjust_for_ambient_noise(source, duration=1)
        print(">>> J.A.R.V.I.S. ONLINE - Escuchando...")
        
        while True:
            try:
                audio = reconocedor.listen(source, timeout=None, phrase_time_limit=4)
                texto = reconocedor.recognize_google(audio, language='es-ES').lower()
                
                if status_control["confirmar_apagado"] or "jarvis" in texto:
                    print(f"[MICRO] Escuchado con éxito: {texto}")
                    winsound.Beep(800, 100) # Pitido rápido para saber que te ha entendido
                    procesar_con_ia(texto)
            except sr.UnknownValueError:
                # El micro escuchó un ruido pero no una palabra, ignorar de forma segura
                continue
            except Exception as e:
                print(f"Error en bucle de voz: {e}")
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
