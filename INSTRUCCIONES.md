# 🤖 Bot de Gastos - Guía de Instalación

## Lo que vas a necesitar (todo gratis)
- Cuenta en Telegram
- Cuenta en Google
- Cuenta en Railway (railway.app)
- Cuenta en GitHub (para subir el código)

---

## PASO 1 — Crear el Bot de Telegram (5 min)

1. Abrí Telegram y buscá el usuario **@BotFather**
2. Mandále el mensaje: `/newbot`
3. Te va a pedir un nombre para el bot (ej: "Mis Gastos")
4. Después un nombre de usuario que termine en `bot` (ej: `mis_gastos_bot`)
5. BotFather te va a dar un **token** que se ve así:
   ```
   1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
   ```
6. **Guardá ese token**, lo vas a necesitar después.

---

## PASO 2 — Obtener API Key de Gemini (5 min)

1. Entrá a: **https://aistudio.google.com/app/apikey**
2. Iniciá sesión con tu cuenta de Google
3. Hacé clic en **"Create API Key"**
4. Copiá la clave que te da (empieza con `AIza...`)
5. **Guardala**, la vas a necesitar después.

---

## PASO 3 — Configurar Google Sheets (10 min)

### 3a. Crear la planilla
1. Entrá a **Google Sheets** (sheets.google.com)
2. Creá una planilla nueva, llamala "Gastos"
3. Copiá el ID de la URL. La URL se ve así:
   ```
   https://docs.google.com/spreadsheets/d/ESTE_ES_EL_ID/edit
   ```
4. **Guardá ese ID**.

### 3b. Crear cuenta de servicio
1. Entrá a: **https://console.cloud.google.com**
2. Creá un proyecto nuevo (dale cualquier nombre)
3. En el menú izquierdo buscá **"APIs y servicios"** → **"Biblioteca"**
4. Buscá **"Google Sheets API"** y habilitala
5. Buscá **"Google Drive API"** y habilitala también
6. Andá a **"APIs y servicios"** → **"Credenciales"**
7. Hacé clic en **"Crear credenciales"** → **"Cuenta de servicio"**
8. Poné cualquier nombre y hacé clic en "Crear y continuar" → "Listo"
9. Hacé clic en la cuenta de servicio que acabás de crear
10. Andá a la pestaña **"Claves"** → **"Agregar clave"** → **"Crear clave nueva"** → **JSON**
11. Se va a descargar un archivo `.json`. **Abrilo con el bloc de notas y copiá TODO el contenido**.

### 3c. Compartir la planilla con la cuenta de servicio
1. Abrí el archivo JSON que descargaste
2. Buscá el campo `"client_email"` — va a tener algo como `nombre@proyecto.iam.gserviceaccount.com`
3. Abrí tu planilla de Google Sheets
4. Hacé clic en **"Compartir"** (arriba a la derecha)
5. Pegá ese email y dale permisos de **Editor**
6. Hacé clic en "Enviar"

---

## PASO 4 — Subir a Railway (10 min)

### 4a. Subir el código a GitHub
1. Creá una cuenta en **github.com** si no tenés
2. Creá un repositorio nuevo, llamalo `bot-gastos`
3. Subí los 3 archivos: `main.py`, `requirements.txt`, `railway.toml`
   - Podés arrastrarlos directamente en la web de GitHub

### 4b. Configurar Railway
1. Entrá a **railway.app** y creá una cuenta (podés entrar con GitHub)
2. Hacé clic en **"New Project"** → **"Deploy from GitHub repo"**
3. Seleccioná el repositorio `bot-gastos`
4. Railway va a detectar el proyecto automáticamente

### 4c. Configurar las variables de entorno
En Railway, andá a tu proyecto → **"Variables"** y agregá estas 4:

| Variable | Valor |
|----------|-------|
| `TELEGRAM_TOKEN` | El token que te dio BotFather |
| `GEMINI_API_KEY` | La clave de Gemini que copiaste |
| `GOOGLE_SHEET_ID` | El ID de tu planilla |
| `GOOGLE_CREDENTIALS_JSON` | TODO el contenido del archivo JSON |

5. Hacé clic en **"Deploy"**

---

## ¡Listo! 🎉

Abrí Telegram, buscá tu bot y mandále un audio diciendo por ejemplo:

> *"Almuerzo en el trabajo, dos mil quinientos pesos, pagué con débito"*

En segundos vas a ver la confirmación y la fila cargada en tu planilla.

---

## Ejemplos de lo que podés decir

- *"Supermercado, quince mil pesos, tarjeta de crédito"*
- *"Nafta, veinte mil, efectivo"*
- *"Delivery de pizza, ocho mil quinientos, transferencia"*
- *"Farmacia, tres mil doscientos, débito"*

---

## ¿Algo no funciona?

Los errores más comunes:
- **El bot no responde**: Revisá que el TELEGRAM_TOKEN esté bien copiado
- **Error de Sheets**: Revisá que hayas compartido la planilla con el email de la cuenta de servicio
- **Error de Gemini**: Revisá que la API key esté bien copiada
