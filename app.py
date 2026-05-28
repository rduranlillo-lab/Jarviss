import psutil
import json
import asyncio
import os
import re
import threading
import speech_recognition as sr
import pyttsx3
import winsound
import pyautogui
import webbrowser
from google import genai
from google.genai import types
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()

# Configuración de CORS para asegurar conexión con index.html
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
    print(f"[ERROR INICIALIZACIÓN VOZ]: {e}")
    engine_voz = None

# Candado de seguridad para evitar colapsos en pyttsx3 (Error: run loop already started)
voz_lock = threading.Lock()

def hablar(texto):
    global engine_voz
    if engine_voz:
        with voz_lock:
            try:
                print(f"J.A.R.V.I.S.: {texto}")
                engine_voz.say(texto)
                engine_voz.runAndWait()
            except Exception as e:
                print(f"[ERROR LOOP VOZ]: Reiniciando motor de audio... {e}")
                try:
                    engine_voz = pyttsx3.init()
                except:
                    pass
    else:
        print(f"J.A.R.V.I.S. (Mudo): {texto}")

# --- CONFIGURACIÓN DE LA API DE GEMINI ---
# NOTA SEGURIDAD: Recuerda borrar esta clave antes de subir el archivo a GitHub público
API_KEY = "AIzaSyAde5yrvRCid1WavgxxPkd3gl9K2oeHtOs"
client = genai.Client(api_key=API_KEY)

PROMPT_SISTEMA = """
Eres J.A.R.V.I.S., el asistente de IA inteligente, culto y ligeramente sarcástico de Rodrigo. 
Tu trabajo es analizar lo que Rodrigo te pide y responder EXCLUSIVAMENTE en formato JSON plano. No incluyas introducciones ni bloques de código de markdown como ```json.

Debes evaluar la petición y devolver estas tres claves:
1. "respuesta": Lo que le vas a decir a Rodrigo por los altavoces con tu estilo J.A.R.V.I.S. (trátalo de señor, sé educado).
2. "accion": Si te pide controlar el PC, pon una de estas etiquetas: "abrir_youtube", "abrir_google", "abrir_notas", "abrir_calculadora", "minimizar_todo", "subir_volumen", "bajar_volumen", "cerrar_ventana", "apagar_ahora", "apagar_tiempo", "cancelar_apagado". Si es solo conversación o pregunta general, pon "ninguna".
3. "parametro": Si la acción es "apagar_tiempo", pon el número de minutos. Si no, pon "ninguno".
"""

status_control = {"confirmar_apagado": False}

# --- PROCESADOR DE ACCIONES LOCALES (SUPER-FILTRADO) ---
def ejecutar_accion_local(accion_ia, texto_origen):
    global status_control
    accion = accion_ia.lower().strip() if accion_ia else ""
    cmd = texto_origen.lower().strip()
    
    print(f"[SISTEMA] Evaluando Acción: '{accion}' | Frase oída: '{cmd}'")

    # 1. CONTROL DE YOUTUBE
    if "youtube" in cmd or "abrir_youtube" in accion or "youtube" in accion:
        print("[SISTEMA] -> Ejecutando: Abrir YouTube en navegador")
        webbrowser.open("[https://www.youtube.com](https://www.youtube.com)")
        
    # 2. CONTROL DE GOOGLE
    elif "google" in cmd or "abrir_google" in accion or "google" in accion:
        print("[SISTEMA] -> Ejecutando: Abrir Google en navegador")
        webbrowser.open("[https://www.google.com](https://www.google.com)")
        
    # 3. CONTROL DE NOTAS
    elif "notas" in cmd or "escribir" in cmd or "abrir_notas" in accion or "notepad" in accion:
        print("[SISTEMA] -> Ejecutando: Abrir Bloc de Notas")
        os.system("start notepad.exe")
        
    # 4. CONTROL DE CALCULADORA
    elif "calculadora" in cmd or "abrir_calculadora" in accion or "calc" in accion:
        print("[SISTEMA] -> Ejecutando: Abrir Calculadora")
        os.system("start calc.exe")
        
    # 5. MINIMIZAR TODO / MOSTRAR ESCRITORIO
    elif "escritorio" in cmd or "minimizar" in cmd or "minimizar_todo" in accion:
        print("[SISTEMA] -> Ejecutando: Minimizar ventanas")
        pyautogui.hotkey('win', 'd')
        
    # 6. CERRAR VENTANA ACTUAL
    elif "cerrar" in cmd or "cerrar_ventana" in accion:
        print("[SISTEMA] -> Ejecutando: Cerrar ventana")
        pyautogui.hotkey('alt', 'f4')
        
    # 7. CONTROL DE VOLUMEN
    elif "volumen" in cmd or "subir_volumen" in accion or "bajar_volumen" in accion:
        if "subir" in cmd or "más" in cmd or "subir_volumen" in accion:
            print("[SISTEMA] -> Ejecutando: Subir volumen del sistema")
            for _ in range(5): pyautogui.press("volumeup")
        else:
            print("[SISTEMA] -> Ejecutando: Bajar volumen del sistema")
            for _ in range(5): pyautogui.press("volumedown")
            
    # 8. PROTOCOLO DE APAGADO
    elif "apagar" in cmd or "apagar_ahora" in accion:
        print("[SISTEMA] -> Alerta: Esperando confirmación para apagar")
        status_control["confirmar_apagado"] = True
    else:
        print("[SISTEMA] -> No se requiere ninguna acción de control de hardware.")

# --- NÚCLEO DE PROCESAMIENTO INTELIGENTE ---
def consultar_gemini_en_hilo(texto_voz):
    global status_control
    cmd = texto_voz.lower().strip()
    
    # Intercepciones críticas de voz inmediatas (Puentean la IA por seguridad)
    if status_control["confirmar_apagado"] and "confirmar" in cmd:
        hablar("Desconectando núcleos de energía. Adiós, Rodrigo.")
        os.system("shutdown /s /t 0")
        return
    elif "cancelar" in cmd or "abortar" in cmd:
        os.system("shutdown /a")
        status_control["confirmar_apagado"] = False
        hablar("Protocolo de apagado abortado. Sistemas estables, señor.")
        return

    try:
        # Llamada oficial con la nueva estructura de Google GenAI
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=texto_voz,
            config=types.GenerateContentConfig(
                system_instruction=PROMPT_SISTEMA,
                response_mime_type="application/json"
            ),
        )
        
        # Limpieza exhaustiva de la respuesta JSON por si viene con basura de markdown
        texto_limpio = response.text.strip()
        texto_limpio = re.sub(r'^```json\s*', '', texto_limpio, flags=re.IGNORECASE)
        texto_limpio = re.sub(r'
```$', '', texto_limpio)
        texto_limpio = texto_limpio.strip()
        
        datos = json.loads(texto_limpio)
        
        # Ejecutamos la acción primero para dar sensación de velocidad instantánea
        ejecutar_accion_local(datos.get("accion", "ninguna"), texto_voz)
        hablar(datos.get("respuesta", "Orden procesada, señor."))
            
    except Exception as e:
        print(f"[ALERTA IA]: {e}")
        # MODO EMERGENCIA: Si la cuota de Google falla, el filtro local salva la ejecución
        if "quota" in str(e).lower() or "limit" in str(e).lower():
            print("[SISTEMA INTERNO] -> Activando Modo de Emergencia Local por exceso de cuota.")
            ejecutar_accion_local("ninguna", texto_voz)
            hablar("He superado mi límite de peticiones en la nube, señor, pero he procesado su orden de forma local.")
        else:
            hablar("He detectado una anomalía en mi servidor cognitivo, señor.")

def procesar_con_ia(texto_voz):
    # Procesamos siempre en un hilo independiente para liberar el micrófono de inmediato
    threading.Thread(target=consultar_gemini_en_hilo, args=(texto_voz,), daemon=True).start()

# --- BUCLE DE ESCUCHA CONTINUO ---
def bucle_voz():
    reconocedor = sr.Recognizer()
    # Desactivamos el umbral dinámico para evitar que ruidos continuos descalibren el micro
    reconocedor.dynamic_energy_threshold = False
    reconocedor.energy_threshold = 350 
    
    with sr.Microphone() as source:
        print(">>> J.A.R.V.I.S. AUDIO - Calibrando aislamiento de la sala...")
        reconocedor.adjust_for_ambient_noise(source, duration=1.5)
        print(">>> J.A.R.V.I.S. NÚCLEO COGNITIVO ONLINE - Escuchando órdenes...")
        
        while True:
            try:
                audio = reconocedor.listen(source, timeout=None, phrase_time_limit=4)
                texto = reconocedor.recognize_google(audio, language='es-ES').lower()
                
                # Procesamos si se menciona la palabra clave o si estamos esperando confirmación de apagado
                if status_control["confirmar_apagado"] or "jarvis" in texto:
                    print(f"[MICRO] Frase capturada: '{texto}'")
                    winsound.Beep(880, 100) # Sonido sutil de confirmación de escucha
                    procesar_con_ia(texto)
            except sr.UnknownValueError:
                continue # Ruido no descifrado, continuar escuchando tranquilamente
            except Exception as e:
                print(f"[ERROR BUCLE MICRO]: {e}")
                continue

threading.Thread(target=bucle_voz, daemon=True).start()

# --- INTERFAZ DE RED WEBSOCKET (WEB HUD) ---
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            try:
                # Verificar si se pulsa algún botón interactivo en la web
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.01)
                mensaje = json.loads(data)
                if "comando" in mensaje:
                    procesar_con_ia(f"jarvis {mensaje['comando']}")
            except asyncio.TimeoutError:
                pass

            # Payload de telemetría en tiempo real
            payload = {
                "cpu": psutil.cpu_percent(),
                "ram": psutil.virtual_memory().percent,
                "status": "CONTROL COGNITIVO TOTAL" if not status_control["confirmar_apagado"] else "ESPERANDO CONFIRMACIÓN CRÍTICA"
            }
            await websocket.send_json(payload)
            await asyncio.sleep(0.4)
    except Exception:
        pass # Desconexión limpia del navegador

if __name__ == "__main__":
    # Lanzamiento local bajo la IP exacta esperada por index.html
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
