import os
import logging
import tempfile
from datetime import datetime
import requests
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
import google.generativeai as genai
from google.oauth2.service_account import Credentials
import gspread
import json

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Variables de entorno
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GOOGLE_SHEET_ID = os.environ.get("GOOGLE_SHEET_ID")
GOOGLE_CREDENTIALS_JSON = os.environ.get("GOOGLE_CREDENTIALS_JSON")

# Configurar Gemini
genai.configure(api_key=GEMINI_API_KEY)

def get_sheets_client():
    """Conectar con Google Sheets usando las credenciales."""
    creds_dict = json.loads(GOOGLE_CREDENTIALS_JSON)
    creds = Credentials.from_service_account_info(
        creds_dict,
        scopes=["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    )
    return gspread.authorize(creds)

def transcribir_y_extraer(audio_path: str) -> dict:
    """Usa Gemini para transcribir el audio y extraer los campos."""
    model = genai.GenerativeModel("gemini-2.0-flash")

    with open(audio_path, "rb") as f:
        audio_data = f.read()

    prompt = """Escuchá este audio. La persona está registrando un gasto personal.
    
Extraé exactamente estos campos y respondé ÚNICAMENTE con un JSON válido, sin texto adicional, sin markdown, sin backticks:
{
  "detalle": "descripción del gasto",
  "monto": 0000,
  "medio_de_pago": "efectivo/débito/crédito/transferencia/etc"
}

Si no podés identificar algún campo con certeza, usá null.
El monto debe ser un número sin símbolos ni texto.
El medio de pago normalizalo a: efectivo, débito, crédito, transferencia, o el que mencione."""

    response = model.generate_content([
        {"mime_type": "audio/ogg", "data": audio_data},
        prompt
    ])

    raw = response.text.strip()
    # Limpiar por si Gemini agrega backticks igual
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)

def agregar_a_sheets(datos: dict, fecha: str):
    """Agrega una fila nueva a Google Sheets."""
    client = get_sheets_client()
    sheet = client.open_by_key(GOOGLE_SHEET_ID).sheet1

    # Si la hoja está vacía, agregar encabezados
    if sheet.row_count == 0 or sheet.cell(1, 1).value is None:
        sheet.append_row(["Fecha", "Detalle", "Monto", "Medio de Pago"])

    sheet.append_row([
        fecha,
        datos.get("detalle", ""),
        datos.get("monto", ""),
        datos.get("medio_de_pago", "")
    ])

async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja mensajes de audio/voz."""
    message = update.message
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")

    await message.reply_text("🎙️ Recibí tu audio, procesando...")

    # Obtener el archivo de audio
    if message.voice:
        file = await message.voice.get_file()
        ext = "ogg"
    elif message.audio:
        file = await message.audio.get_file()
        ext = "mp3"
    else:
        await message.reply_text("❌ No pude leer el archivo de audio.")
        return

    # Descargar el audio a un archivo temporal
    with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tmp:
        tmp_path = tmp.name

    await file.download_to_drive(tmp_path)

    try:
        # Transcribir y extraer datos con Gemini
        datos = transcribir_y_extraer(tmp_path)

        # Validar que tenga los campos mínimos
        if not datos.get("detalle") and not datos.get("monto"):
            await message.reply_text("❌ No pude identificar los datos del gasto. Intentá de nuevo mencionando el detalle, monto y medio de pago.")
            return

        # Guardar en Google Sheets
        agregar_a_sheets(datos, fecha)

        # Confirmar al usuario
        monto_str = f"${datos['monto']:,}" if datos.get('monto') else "no detectado"
        respuesta = (
            f"✅ *Gasto registrado correctamente*\n\n"
            f"📅 *Fecha:* {fecha}\n"
            f"📝 *Detalle:* {datos.get('detalle', 'no detectado')}\n"
            f"💰 *Monto:* {monto_str}\n"
            f"💳 *Medio de pago:* {datos.get('medio_de_pago', 'no detectado')}"
        )
        await message.reply_text(respuesta, parse_mode="Markdown")

    except json.JSONDecodeError:
        await message.reply_text("❌ No pude interpretar los datos. Intentá hablar más claro mencionando detalle, monto y medio de pago.")
    except Exception as e:
        logger.error(f"Error: {e}")
        await message.reply_text(f"❌ Ocurrió un error: {str(e)}")
    finally:
        os.unlink(tmp_path)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Responde a mensajes de texto."""
    await update.message.reply_text(
        "👋 Hola! Mandame un *audio de voz* con tu gasto y lo registro automáticamente en tu planilla.\n\n"
        "Ejemplo: _\"Almuerzo en el trabajo, doscientos cincuenta mil pesos, pagué con débito\"_",
        parse_mode="Markdown"
    )

def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, handle_audio))
    app.add_handler(MessageHandler(filters.TEXT, handle_text))
    logger.info("Bot iniciado...")
    app.run_polling()

if __name__ == "__main__":
    main()
