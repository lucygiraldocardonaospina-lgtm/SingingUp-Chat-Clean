from flask import Flask, request, jsonify
from ai_module import get_ai_response
from memory import get_user, add_message, update_user, default_memory
import re
from twilio.twiml.messaging_response import MessagingResponse

app = Flask(__name__)

QUESTION_ORDER = ["nombre", "hijo", "instrumento", "horario", "tipo_clase"]
QUESTION_TEXT = {
    "nombre": "1️⃣ Por favor escribe tu *nombre completo* (padre/madre o acudiente):",
    "hijo": "2️⃣ ¿Cuál es el *nombre del estudiante*?",
    "instrumento": "3️⃣ ¿Qué *instrumento* o área desea (guitarra, piano, canto, etc.)?",
    "horario": "4️⃣ ¿Qué *horario* prefieres? (ej. martes 4pm / tardes)",
    "tipo_clase": "5️⃣ ¿Prefieres *individual* o *grupal*?"
}

def next_field(current):
    try:
        idx = QUESTION_ORDER.index(current)
        return QUESTION_ORDER[idx + 1]
    except (ValueError, IndexError):
        return None

def parse_bulk_answers(text):
    """
    Intenta detectar respuestas numeradas como:
    "1) Laura\n2) Juan\n3) guitarra\n4) martes\n5) individual"
    Devuelve dict de campo->valor.
    """
    answers = {}
    # normalizar guiones y paréntesis
    lines = re.split(r'[\n;]+', text)
    for line in lines:
        # buscar "1)", "1." o "1 -"
        m = re.match(r'^\s*(?:1|2|3|4|5)\s*[\)\.\-:]*\s*(.*)$', line.strip(), re.IGNORECASE)
        if m:
            # detectamos número por posición: asumimos orden 1..5
            # extraemos which number
            num_match = re.match(r'^\s*(\d)', line.strip())
            if num_match:
                n = int(num_match.group(1))
                if 1 <= n <= 5:
                    key = QUESTION_ORDER[n-1]
                    answers[key] = m.group(1).strip()
        else:
            # también intentamos "nombre: Laura" o "nombre - Laura"
            m2 = re.match(r'^\s*(nombre|hijo|instrumento|horario|individual|grupal|tipo_clase)\s*[:\-]\s*(.*)$', line.strip(), re.IGNORECASE)
            if m2:
                k = m2.group(1).lower()
                if k in ("individual","grupal"):
                    answers["tipo_clase"] = k
                elif k == "tipo_clase":
                    answers["tipo_clase"] = m2.group(2).strip()
                else:
                    # mapear 'nombre'/'hijo'/'instrumento'/'horario'
                    map_keys = {"nombre":"nombre","hijo":"hijo","instrumento":"instrumento","horario":"horario"}
                    if k in map_keys:
                        answers[map_keys[k]] = m2.group(2).strip()
    return answers

def clean_simple_name(text):
    """Si el usuario responde con 'Soy Laura' o 'Laura', devuelve nombre limpio."""
    m = re.search(r"(?:soy|me llamo|mi nombre es)\s+(.+)", text, re.IGNORECASE)
    if m:
        return m.group(1).strip().title()
    # si solo una o dos palabras, considerarlo nombre
    if len(text.strip().split()) <= 3:
        return text.strip().title()
    return None

@app.route("/message", methods=["POST"])
def handle_message():
    # Obtener phone y message (JSON o Twilio form-data)
    if request.is_json:
        data = request.get_json()
        phone = data.get("phone")
        message = data.get("message", "").strip()
    else:
        phone = request.form.get("From", "").replace("whatsapp:", "")
        message = request.form.get("Body", "").strip()

    if not phone or not message:
        return jsonify({"error": "No se recibió teléfono o mensaje válido"}), 400

        # 💬 Comando manual para probar el scheduler
   
    if "recordatorio" in message.lower() or "recuérdame" in message.lower():
        try:
           from scheduler import programar_recordatorio
           programar_recordatorio(phone, minutos=1)  # programa en 1 minuto
           response_text = "✅ He programado un recordatorio de prueba. Te escribiré en 1 minuto 😉"
        except Exception as e:
           response_text = f"⚠️ Error al programar recordatorio: {e}"

        twiml = MessagingResponse()
        twiml.message(response_text)
        return str(twiml)


     # Twilio response (para WhatsApp)
        from twilio.twiml.messaging_response import MessagingResponse
        twiml = MessagingResponse()
        twiml.message(response_text)
        return str(twiml)
    

    # Cargar usuario y registrar el mensaje entrante
    user_data = get_user(phone) or {}
    add_message(phone, "user", message)

    # Inicializar estructura si es vacío
    if not user_data:
        user_data = {}
        update_user(phone, user_data)

    # Si no tiene estado, iniciamos flujo de cuestionario
    if "estado" not in user_data or user_data.get("estado") == "nuevo":
        # marcar como esperando datos y pedir primera pregunta
        user_data.update({"estado": "esperando_datos", "waiting_for": "nombre"})
        update_user(phone, user_data)
        prompt = (
            f"🎵 ¡Hola! Soy *SinginUpChat*, asistente de SinginUp. "
            f"Ubicación: *{default_memory['location']}*. Desarrollado por {default_memory['developer']}.\n\n"
            f"{default_memory['rules']}\n\n"
            "Para comenzar, por favor responde la siguiente pregunta.\n\n"
            f"{QUESTION_TEXT['nombre']}"
        )
        add_message(phone, "assistant", prompt)
        return enviar_respuesta(request, prompt)

    # Si está esperando datos, manejamos el flujo secuencial
    if user_data.get("estado") == "esperando_datos":
        waiting = user_data.get("waiting_for", "nombre")
        updates = {}

        # Primero, intentar parseo si enviaron todas las respuestas juntas
        bulk = parse_bulk_answers(message)
        if bulk:
            # usar los que encontremos
            for k, v in bulk.items():
                updates[k] = v.strip().title() if isinstance(v, str) else v
        else:
            # si no es bulk, intentar extraer según lo que se espera
            if waiting == "nombre":
                val = clean_simple_name(message)
                if val:
                    updates["nombre"] = val
            elif waiting == "hijo":
                # detectar "mi hijo se llama X" ó solo "Juan"
                m = re.search(r"(?:mi hijo es|mi hija es|mi hijo|mi hija|se llama)\s+(.+)", message, re.IGNORECASE)
                if m:
                    updates["hijo"] = m.group(1).strip().title()
                else:
                    # si texto corto, asumir nombre del hijo
                    if len(message.split()) <= 3:
                        updates["hijo"] = message.title()
            elif waiting == "instrumento":
                # buscar palabras clave
                m = re.search(r"(guitarra|piano|canto|violín|batería|ukelele|cello|violin)", message, re.IGNORECASE)
                if m:
                    updates["instrumento"] = m.group(1).strip().title()
                else:
                    updates["instrumento"] = message.title()
            elif waiting == "horario":
                # capturar día/hora simple
                m = re.search(r"(lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo|\d{1,2}(:\d{2})?\s*(am|pm)?)", message, re.IGNORECASE)
                if m:
                    updates["horario"] = m.group(1).strip().title()
                else:
                    updates["horario"] = message
            elif waiting == "tipo_clase":
                m = re.search(r"(individual|grupal|grupo)", message, re.IGNORECASE)
                if m:
                    updates["tipo_clase"] = "grupal" if m.group(1).lower().startswith("gru") else "individual"
                else:
                    updates["tipo_clase"] = message.lower()

        # Aplicar updates
        if updates:
            update_user(phone, updates)
            user_data.update(updates)

        # Determinar siguiente campo pendiente
        # si bulk contenía varios campos, recalcular
        for field in QUESTION_ORDER:
            if field not in user_data or not user_data.get(field):
                next_wait = field
                break
        else:
            next_wait = None

        if next_wait:
            user_data["waiting_for"] = next_wait
            update_user(phone, {"waiting_for": next_wait, "estado": "esperando_datos"})
            prompt = QUESTION_TEXT[next_wait]
            add_message(phone, "assistant", prompt)
            return enviar_respuesta(request, prompt)
        else:
            # completado: confirmar y pasar a registrado
            user_data["estado"] = "registrado"
            user_data.pop("waiting_for", None)
            update_user(phone, user_data)
            confirm = (
                f"✅ ¡Gracias {user_data.get('nombre','')}! He registrado a *{user_data.get('hijo','')}*.\n\n"
                f"Instrumento: *{user_data.get('instrumento','No especificado')}*\n"
                f"Tipo de clase: *{user_data.get('tipo_clase','No especificado')}*\n"
                f"Horario: *{user_data.get('horario','No especificado')}*\n\n"
                "Si quieres que te recuerde las clases, dime *sí* y configuro los recordatorios."
            )
            add_message(phone, "assistant", confirm)
            return enviar_respuesta(request, confirm)

    # Si ya está registrado -> modalidad normal: crear contexto y llamar IA
    context = (
        f"Información del padre/madre: {user_data}\n"
        f"Mensaje actual: {message}\n\n"
        f"Reglas generales: {default_memory['rules']}\n"
        f"Precios: individual {default_memory['pricing']['individual']} COP, grupal {default_memory['pricing']['group']} COP"
    )

    # Llamada a la IA (si tu get_ai_response espera phone, puedes pasar phone también)
    response_text = get_ai_response(context)
    add_message(phone, "assistant", response_text)

    # Formateo estético
    response_text = response_text.replace("\\n", "\n").replace("\n\n", "\n").strip()
    if not response_text.lower().startswith(("hola", "buenas", "estimado", "buenos")):
        response_text = f"{response_text}\n\n✨ *SinginUpChat* — tu asistente virtual musical 🎵"

    return enviar_respuesta(request, response_text)


def enviar_respuesta(request, text):
    """Auxiliar para responder Twilio (TwiML) o JSON en pruebas."""
    if not request.is_json:
        twiml = MessagingResponse()
        twiml.message(text)
        return str(twiml)
    return jsonify({"response": text})




if __name__ == "__main__":
    print("🚀 SinginUpChat iniciado en http://127.0.0.1:5000")
    app.run(debug=True)

from scheduler import scheduler  # importa y arranca automáticamente
