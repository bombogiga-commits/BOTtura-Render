1️⃣ Carica su Render la cartella che contiene:
- bot_tura.py
- google_credentials.json
- Procfile
- requirements.txt
- README_RENDER.txt

2️⃣ In Render → Environment → Environment Variables, aggiungi:
DISCORD_TOKEN= (token bot)
GOOGLE_CREDENTIALS_PATH=google_credentials.json
NOMI_SPREADSHEET_ID= (ID del foglio Google)
NOMI_RANGE=Foglio1!A2:B1000
KYRA_CHANNEL_ID=1426862775099199548

3️⃣ Crea servizio → Web Service → Deploy.
Render capirà automaticamente il runtime (Python) e lancerà il bot.