import os
import logging
import tempfile
from datetime import datetime
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from google.oauth2.service_account import Credentials
import gspread
import json
from groq import Groq

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
GOOGLE_SHEET_ID = os.environ.get("GOOGLE_SHEET_ID")
GOOGLE_CREDENTIALS_JSON = os.environ.get("GOOGLE_CREDENTIALS_JSON")

groq_client = Groq(api_key=GROQ_API_KEY)

def get_sheets_client():
    creds_dict = json.loads(GOOGLE_CREDENTIALS_JSON)
    creds = Credentials.from_service_account_info(
        creds_dict,
        scopes=["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    )
    return gspread.authorize(creds)

def transcribir_audio(audio_path: str) -> str:
    with open(audio_path, "rb") as f:
        transcripcion = groq_client.audio.transcriptions.create(
            file=(os.path.basename(audio_path), f.read()),
            model="whisper-large-v3",
            language="es"
        )
    return transcripcion.text

def extraer_campos(texto: str) -> dict:
    respuesta = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": """Sos un asistente que extrae datos de gastos personales.
Dado un texto, extraé estos campos y respondé ÚNICAMENTE con un JSON válido, sin texto adicional, sin markdown, sin backticks:
{
  "detalle": "descripción del gasto",
  "monto": 0000,
  "medio_de_pago": "efectivo/débito/crédito/transferencia/etc",
  "categoria": "categoría del gasto"
}

El monto debe ser un número sin símbolos ni texto.
El medio de pago normalizalo a: efectivo, débito, crédito, transferencia, o el que mencione.
Si no podés identificar algún campo, usá null.

Para la categoría, elegí ÚNICAMENTE una de estas opciones según el detalle del gasto:
- Salud: farmacia, médico, dentista, hospital, óptica, psicólogo, medicamentos
- Comida: supermercado, verdulería, carnicería, restaurante, café, delivery, almuerzo, cena
- Nafta: combustible, nafta, gasoil, YPF, Shell, Axion
- Colegio: cuota escolar, útiles, libros escolares, uniforme, viaje escolar
- Actividades: deporte, gimnasio, clases de música, teatro, natación, fútbol, actividades extracurriculares
- Servicios: electricidad, gas, agua, internet, cable, teléfono, Netflix, Spotify, suscripciones
- Tarjeta crédito: pago de tarjeta de crédito, resumen
- Expensas: expensas, consorcio
- Otros: cualquier gasto que no entre en las categorías anteriores"""
            },
            {
                "role": "user",
                "content": texto
            }
        ]
    )
    raw = respuesta.choices[0].message.content.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    logger.info(f"JSON extraído: {raw}")
    return json.loads(raw)

def agregar_a_sheets(datos: dict, fecha: str):
    logger.info("Conectando a Google Sheets...")
    client = get_sheets_client()
    logger.info("Abriendo planilla...")
    sheet = client.open("Gastos").sheet1

    if sheet.cell(1, 1).value is None:
        sheet.append_row(["Fecha", "Detalle", "Monto", "Medio de Pago", "Categoría"])

    fila = [
        fecha,
        datos.get("detalle", ""),
        datos.get("monto", ""),
        datos.get("medio_de_pago", ""),
        datos.get("categoria", "")
    ]
    logger.info(f"Agregando fila: {fila}")
    sheet.append_row(fila)
    logger.info("Fila agregada correctamente")

async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    fecha = datetime.now().strftime("%d/%m/%Y %H:%M")

    await message.reply_text("🎙️ Recibí tu audio, procesando...")

    if message.voice:
        file = await message.voice.get_file()
        ext = "ogg"
    elif message.audio:
        file = await message.audio.get_file()
        ext = "mp3"
    else:
        await message.reply_text("❌ No pude leer el archivo de audio.")
        return

    with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tmp:
        tmp_path = tmp.name

    await file.download_to_drive(tmp_path)

    try:
        texto = transcribir_audio(tmp_path)
        logger.info(f"Transcripción: {texto}")

        datos = extraer_campos(texto)

        if not datos.get("detalle") and not datos.get("monto"):
            await message.reply_text("❌ No pude identificar los datos. Mencioná detalle, monto y medio de pago.")
            return

        agregar_a_sheets(datos, fecha)

        monto_str = f"${datos['monto']:,}" if datos.get('monto') else "no detectado"
        respuesta = (
            f"✅ *Gasto registrado correctamente*\n\n"
            f"📅 *Fecha:* {fecha}\n"
            f"📝 *Detalle:* {datos.get('detalle', 'no detectado')}\n"
            f"💰 *Monto:* {monto_str}\n"
            f"💳 *Medio de pago:* {datos.get('medio_de_pago', 'no detectado')}\n"
            f"🏷️ *Categoría:* {datos.get('categoria', 'no detectado')}"
        )
        await message.reply_text(respuesta, parse_mode="Markdown")

    except Exception as e:
        logger.error(f"Error detallado: {type(e).__name__}: {e}")
        await message.reply_text(f"❌ Ocurrió un error: {type(e).__name__}: {str(e)}")
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Hola! Mandame un *audio de voz* con tu gasto y lo registro automáticamente en tu planilla.\n\n"
        "Ejemplo: _\"Almuerzo en el trabajo, dos mil pesos, pagué con débito\"_",
        parse_mode="Markdown"
    )

def main():
    app = (
        Application.builder()
        .token(TELEGRAM_TOKEN)
        .read_timeout(60)
        .write_timeout(60)
        .connect_timeout(60)
        .pool_timeout(60)
        .build()
    )
    app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, handle_audio))
    app.add_handler(MessageHandler(filters.TEXT, handle_text))
    logger.info("Bot iniciado...")
    app.run_polling()

if __name__ == "__main__":
    main()
