import os
from dotenv import load_dotenv
import google.generativeai as genai

# Cargar variables de entorno
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("❌ No se encontró GEMINI_API_KEY en el archivo .env")

# Configurar la API
genai.configure(api_key=api_key)

MODEL = "models/gemini-2.5-flash"

def get_ai_response(message):
    try:
        model = genai.GenerativeModel(MODEL)
        prompt = (
            "Eres SinginUpChat, el asistente virtual de una escuela de música llamada 'SinginUp'. "
            "Tu personalidad es formal, amable y profesional. "
            "Respondes dudas sobre clases, pagos, profesores y horarios de los estudiantes. "
            "Nunca inventes información si no la tienes, y responde siempre con tono respetuoso.\n\n"
            f"Mensaje del padre o acudiente: {message}"
        )

        response = model.generate_content(prompt)
        if hasattr(response, "text") and response.text:
            return response.text.strip()
        else:
            print("⚠️ Respuesta vacía o inesperada de Gemini:", response)
            return "Lo siento, no pude procesar la respuesta correctamente."

    except Exception as e:
        print("❌ Error detallado de Gemini:", e)
        return "Lo siento, no pude obtener respuesta del servicio de IA en este momento."
