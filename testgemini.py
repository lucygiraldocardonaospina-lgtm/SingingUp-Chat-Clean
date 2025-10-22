import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=api_key)

model = genai.GenerativeModel("gemini-1.5-flash")

prompt = "Hola, ¿qué puedes decirme sobre clases de guitarra para niños?"

try:
    response = model.generate_content(prompt)
    print(response.text)
except Exception as e:
    print("❌ Error:", e)
