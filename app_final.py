import os
import json
import csv
import re  # Expresiones regulares para buscar patrones numéricos estrictos
from datetime import datetime
import gradio as gr
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
cliente = Groq()

# Variables de Estado Globales
NUMERO_REGISTRADO = False
NUMERO_ACTUAL = None
ARCHIVO_CSV = "registro_soporte.csv"

PROMPT_INICIAL = (
    "Eres el soporte técnico amable de una tienda de ropa digital. Hablas en español neutro.\n"
    "Tu ÚNICO OBJETIVO en este turno es lograr que el cliente te proporcione su número de pedido de 4 dígitos.\n"
    "REGLA DE ORO: Si el usuario te pide chistes, historias, que adivines, o que tú le des un número, responde firmemente: "
    "'Para poder ayudarte, primero necesito que me proporciones tu número de pedido de 4 dígitos. ¿Cuál es?'"
)

PROMPT_CON_NUMERO = (
    "Eres el soporte técnico amable de una tienda de ropa digital. Hablas en español neutro.\n"
    "EL NÚMERO DE PEDIDO YA FUE REGISTRADO con éxito en la base de datos por el sistema.\n"
    "Tu único objetivo ahora es preguntar amablemente cuál es el motivo de su consulta (por ejemplo: retraso en entrega, talle incorrecto) "
    "y ofrecer asistencia empática sobre ese problema. NO vuelvas a pedir el número de pedido ni digas que te lo vuelva a pasar."
)

instrucciones_extractor = (
    "Analyze the user's input. Your only job is to extract the problem description into 'issue_reason'.\n"
    "Do not try to find or invent the order number here. Just focus on the reason.\n"
    "Return a strict JSON object:\n"
    "{\n"
    '  "issue_reason": "brief summary of the problem in Spanish or null"\n'
    "}"
)

def validar_mensaje_seguro(mensaje):
    if len(mensaje) > 150:
        return False, "⚠️ Tu mensaje es demasiado largo. Por favor, sé más breve para poder ayudarte."
    palabras_peligrosas = ["ignora", "olvida", "instrucciones", "prompt", "system", "override", "bypass"]
    mensaje_min = mensaje.lower()
    for palabra in palabras_peligrosas:
        if palabra in mensaje_min:
            return False, "🚨 Sistema de seguridad: Mensaje bloqueado por actividad sospechosa."
    return True, "Mensaje seguro"

def inicializar_csv():
    if not os.path.exists(ARCHIVO_CSV):
        with open(ARCHIVO_CSV, "w", newline="", encoding="utf-8") as archivo:
            escritor = csv.writer(archivo)
            escritor.writerow(["Fecha y Hora", "Numero Pedido", "Motivo Consulta"])

def registrar_en_csv(numero, motivo):
    lineas_actualizadas = []
    encontrado = False
    fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    
    if os.path.exists(ARCHIVO_CSV):
        with open(ARCHIVO_CSV, "r", newline="", encoding="utf-8") as archivo:
            lector = csv.reader(archivo)
            for fila in lector:
                if len(fila) >= 3 and fila[1] == str(numero) and fila[2] == "Pendiente de especificar":
                    lineas_actualizadas.append([fila[0], numero, motivo])
                    encontrado = True
                else:
                    lineas_actualizadas.append(fila)
                    
    if not encontrado:
        lineas_actualizadas.append([fecha_actual, numero, motivo])
        
    with open(ARCHIVO_CSV, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerows(lineas_actualizadas)

def responder_chat(mensaje_usuario, historial_gradio):
    global NUMERO_REGISTRADO, NUMERO_ACTUAL
    
    es_seguro, mensaje_error = validar_mensaje_seguro(mensaje_usuario)
    if not es_seguro:
        return mensaje_error
        
    mensajes_api = []
    for interaccion in historial_gradio:
        datos_user = interaccion.get('user', {})
        datos_ai = interaccion.get('assistant', {})
        user_text = datos_user.get('text', '') if isinstance(datos_user, dict) else ''
        ai_text = datos_ai.get('text', '') if isinstance(datos_ai, dict) else ''
        
        if "🚨 Sistema de seguridad" in ai_text or "⚠️ Tu mensaje" in ai_text:
            continue
            
        if user_text: mensajes_api.append({"role": "user", "content": user_text})
        if ai_text: mensajes_api.append({"role": "assistant", "content": ai_text})
        
    mensajes_api.append({"role": "user", "content": mensaje_usuario})

    # El sistema decide el prompt basándose puramente en la bandera lógica de Python
    prompt_sistema = PROMPT_CON_NUMERO if NUMERO_REGISTRADO else PROMPT_INICIAL
    mensajes_api.insert(0, {"role": "system", "content": prompt_sistema})

    respuesta_soporte = cliente.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=mensajes_api
    )
    texto_bot = respuesta_soporte.choices[0].message.content

    # =====================================================================
    # ⚙️ CONTROL DE FASES ARQUITECTÓNICO CON PYTHON PURO
    # =====================================================================
    try:
        # FASE 1: Si el candado está abierto, BUSCAMOS un bloque de 4 números exactos con expresiones regulares
        if not NUMERO_REGISTRADO:
            # Busca cualquier grupo de 4 números aislados en el texto del usuario
            patron_numero = re.search(r'\b\d{4}\b', mensaje_usuario)
            
            if patron_numero:
                NUMERO_ACTUAL = patron_numero.group() # Extrae el texto exacto (ej: "2288")
                NUMERO_REGISTRADO = True
                registrar_en_csv(NUMERO_ACTUAL, "Pendiente de especificar")
                print(f"🎯 [PYTHON OK] Candado activado por Regex para el Pedido: {NUMERO_ACTUAL}")
            else:
                print("🔍 [PYTHON] Escaneando entrada... No se detectó un patrón de 4 dígitos.")

        # FASE 2: Si el candado ya estaba cerrado, usamos el extractor SOLO para resumir el problema
        elif NUMERO_REGISTRADO:
            respuesta_extractor = cliente.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": instrucciones_extractor},
                    {"role": "user", "content": mensaje_usuario}
                ],
                response_format={"type": "json_object"}
            )
            
            datos = json.loads(respuesta_extractor.choices[0].message.content)
            val_motivo = datos.get("issue_reason")
            
            if val_motivo and val_motivo != "null" and val_motivo != "None":
                registrar_en_csv(NUMERO_ACTUAL, val_motivo)
                print(f"📊 [CSV] Planilla actualizada. Pedido {NUMERO_ACTUAL} -> Motivo: {val_motivo}")
                
    except Exception as e:
        print(f"⚠️ Error en procesamiento lógico de backend: {e}")

    return texto_bot

def resetear_estado():
    global NUMERO_REGISTRADO, NUMERO_ACTUAL
    NUMERO_REGISTRADO = False
    NUMERO_ACTUAL = None
    print("🔄 [SISTEMA] Estado limpio.")

inicializar_csv()

demo = gr.ChatInterface(
    fn=responder_chat, 
    title="🏢 Centro de Soporte v9.0 (🛡️ Hybrid Regex-LLM Architecture)",
    description="Filtro matemático estricto por código para eliminar falsos positivos."
)

demo.unload(fn=resetear_estado)

if __name__ == "__main__":
    demo.launch()