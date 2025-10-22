from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
from twilio.rest import Client
import os

# 📞 Credenciales de Twilio (pon las tuyas aquí)
ACCOUNT_SID = os.getenv("tWILIO_ACCOUNT_SID")
AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
FROM_WHATSAPP = os.getenv("TWILIO_WHATSAPP")  # Número oficial de Twilio WhatsApp

client = Client(ACCOUNT_SID, AUTH_TOKEN)

# ⚙️ Iniciar el scheduler global
scheduler = BackgroundScheduler()
scheduler.start()

def enviar_recordatorio(phone):
    """Envía un recordatorio de prueba al número del usuario."""
    try:
        mensaje = (
            "🎵 ¡Hola! Este es tu recordatorio de *SinginUpChat*.\n"
            "Recuerda que tienes tu clase musical próximamente 🎸🎹🥁"
        )

        client.messages.create(
            from_=FROM_WHATSAPP,
            body=mensaje,
            to=f"whatsapp:{phone}"
        )

        print(f"✅ Recordatorio enviado correctamente a {phone}")
    except Exception as e:
        print(f"⚠️ Error al enviar recordatorio a {phone}: {e}")

def programar_recordatorio(phone, minutos=1):
    """
    Programa un recordatorio para el número dado, por defecto en 1 minuto.
    """
    try:
        hora_ejecucion = datetime.now() + timedelta(minutes=minutos)

        scheduler.add_job(
            enviar_recordatorio,
            "date",
            run_date=hora_ejecucion,
            args=[phone],
            id=f"recordatorio_{phone}_{hora_ejecucion.timestamp()}"
        )

        print(f"📅 Recordatorio programado para {phone} a las {hora_ejecucion.strftime('%H:%M:%S')}")
    except Exception as e:
        print(f"⚠️ Error al programar recordatorio para {phone}: {e}")
