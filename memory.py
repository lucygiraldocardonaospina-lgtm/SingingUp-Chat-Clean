import json
import os

# 📂 Archivo donde se guarda toda la información
DATA_FILE = "parents.json"

# 💾 Datos globales permanentes (aprendidos por la IA)
default_memory = {
    "location": "Palermo",
    "developer": "Mateo Cardona (equipo de desarrollo SinginUp)",
    "pricing": {
        "individual": 52500,
        "group": 20000
    },
    "rules": (
        "🎸 Las clases individuales cuestan 52.500 COP cada una y se dictan 4 veces al mes. "
        "Se cobra solo por las clases asistidas.\n"
        "🎶 Las clases grupales valen 20.000 COP cada una, con el mismo sistema de cobro."
    )
}

# 🔹 Crear archivo si no existe
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump({}, f, ensure_ascii=False, indent=4)


# 🧠 Cargar toda la base de datos
def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}


# 💾 Guardar datos en disco
def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


# 🔍 Obtener usuario (por número de teléfono)
def get_user(phone):
    data = load_data()
    user = data.get(phone, {})
    # Garantizar estructura básica
    user.setdefault("messages", [])
    return user


# ✍️ Agregar mensaje al historial
def add_message(phone, sender, message):
    data = load_data()
    if phone not in data:
        data[phone] = {"messages": []}
    data[phone].setdefault("messages", []).append({"sender": sender, "text": message})
    save_data(data)


# 🔁 Actualizar o crear información del usuario
def update_user(phone, value):
    data = load_data()
    if phone not in data:
        data[phone] = {}
    data[phone].update(value)
    save_data(data)


# 📋 Obtener lista completa de usuarios
def get_all_users():
    return {
        "+573001234567": {"nombre": "Juan", "hijo": "Santiago", "clase": "clase de guitarra"},
        "+573014567890": {"nombre": "Ana", "hijo": "Lucía", "clase": "clase de piano"}
    }.items()



# 🧩 Crear contexto para IA combinando usuario + datos fijos
def get_context(phone):
    user = get_user(phone)
    context = (
        f"📍 Ubicación: {default_memory['location']}\n"
        f"👨‍💻 Desarrollado por: {default_memory['developer']}\n"
        f"💰 Tarifas: Individual {default_memory['pricing']['individual']} COP | "
        f"Grupal {default_memory['pricing']['group']} COP\n"
        f"📖 Reglas: {default_memory['rules']}\n\n"
        f"📞 Usuario ({phone}): {user}"
    )
    return context
