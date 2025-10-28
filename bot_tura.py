import os
import asyncio
import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
import pytz
import json

# -------------------------------
# CARICAMENTO VARIABILI .ENV
# -------------------------------
load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GOOGLE_CREDENTIALS_PATH = os.getenv("GOOGLE_CREDENTIALS_PATH", "google_credentials.json")
NOMI_SPREADSHEET_ID = os.getenv("NOMI_SPREADSHEET_ID")
NOMI_RANGE = os.getenv("NOMI_RANGE", "Foglio1!A2:B1000")
KYRA_CHANNEL_ID = int(os.getenv("KYRA_CHANNEL_ID", "0"))

STAFF_IDS = {768023102453186570, 1372539934279208991, 1405455735596257340}

# -------------------------------
# GOOGLE SHEETS
# -------------------------------
scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
creds = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_PATH, scopes=scopes)
gc = gspread.authorize(creds)

def read_nomi_rows():
    """Legge la lista nomi/città dal foglio Google"""
    ws = gc.open_by_key(NOMI_SPREADSHEET_ID).sheet1
    values = ws.get(NOMI_RANGE)
    rows = []
    for r in values:
        if len(r) >= 2:
            rows.append(f"**{r[0]}** → {r[1]}")
    return rows

# -------------------------------
# DISCORD SETUP
# -------------------------------
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

PIN_FILE = "pinned_message.json"

def _load_pins():
    try:
        with open(PIN_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def _save_pins(data):
    with open(PIN_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

async def _update_or_create_pin(channel, content: str):
    pins = _load_pins()
    ch_key = str(channel.id)
    # se esiste, modifica
    if ch_key in pins:
        try:
            msg = await channel.fetch_message(pins[ch_key])
            await msg.edit(content=content)
            return msg
        except:
            pass
    # se non esiste, crea
    msg = await channel.send(content)
    await msg.pin()
    pins[ch_key] = msg.id
    _save_pins(pins)
    return msg

# -------------------------------
# EVENTO ON_READY
# -------------------------------
@bot.event
async def on_ready():
    print(f"✅ BOT_tura connesso come {bot.user} (id={bot.user.id})")
    auto_guerre.start()

# -------------------------------
# COMANDI
# -------------------------------

@bot.command(name="setnomi")
async def setnomi(ctx):
    """Aggiorna il messaggio pinnato dei nomi (solo staff)"""
    if ctx.author.id not in STAFF_IDS:
        await ctx.send("⛔ Solo lo staff può aggiornare la lista nomi.")
        return
    try:
        rows = read_nomi_rows()
        testo = "📘 **Chi è chi?!?**\n\n" + "\n".join(rows)
        await _update_or_create_pin(ctx.channel, testo)
        await ctx.send("✅ Lista nomi aggiornata e messaggio pinnato.")
    except Exception as e:
        await ctx.send(f"❌ Errore nel leggere il foglio nomi: `{e}`")

@bot.command(name="nomi")
async def nomi(ctx):
    """Mostra la lista dei nomi/città attuale"""
    pins = _load_pins()
    ch_key = str(ctx.channel.id)
    if ch_key not in pins:
        await ctx.send("ℹ️ Nessun messaggio dei nomi trovato. Usa `!setnomi`.")
        return
    try:
        msg = await ctx.channel.fetch_message(pins[ch_key])
        await ctx.send(f"**Chi è chi?!?**\n{msg.content}")
    except:
        await ctx.send("⚠️ Messaggio non trovato. Usa `!setnomi` per ricrearlo.")

@bot.command(name="setguerre")
async def setguerre(ctx, *, testo: str):
    """Aggiorna o crea la lista guerre in corso (solo staff)"""
    if ctx.author.id not in STAFF_IDS:
        await ctx.send("⛔ Solo lo staff può aggiornare la lista guerre.")
        return
    testo = testo.strip()
    if not testo:
        await ctx.send("ℹ️ Usa `!setguerre <testo>` per aggiornare la lista.")
        return
    await _update_or_create_pin(ctx.channel, testo)
    await ctx.send("📌 Lista guerre aggiornata e pinnata.")

@bot.command(name="guerre")
async def guerre(ctx):
    """Mostra la lista guerre in corso"""
    pins = _load_pins()
    ch_key = str(ctx.channel.id)
    if ch_key not in pins:
        await ctx.send("🕊️ Nessuna guerra trovata. Usa `!setguerre`.")
        return
    try:
        msg = await ctx.channel.fetch_message(pins[ch_key])
        await ctx.send(f"**🔥 Guerre in corso:**\n{msg.content}")
    except:
        await ctx.send("⚠️ Messaggio non trovato. Usa `!setguerre` per ricrearlo.")

@bot.command(name="comandi")
async def comandi(ctx):
    """Elenco dei comandi disponibili"""
    staff = ctx.author.id in STAFF_IDS
    testo = [
        "📜 **Comandi pubblici:**",
        "`!nomi` — Mostra la lista nomi/città",
        "`!guerre` — Mostra le guerre in corso",
        "`!comandi` — Mostra questa lista",
    ]
    if staff:
        testo += [
            "\n🛠️ **Comandi Staff:**",
            "`!setnomi` — Aggiorna la lista nomi/città",
            "`!setguerre <testo>` — Aggiorna la lista guerre",
        ]
    await ctx.send("\n".join(testo))

# -------------------------------
# TASK AUTOMATICO GUERRE
# -------------------------------
@tasks.loop(minutes=60)
async def auto_guerre():
    tz = pytz.timezone("Europe/Rome")
    ora = datetime.now(tz).hour
    if 8 <= ora <= 20:
        channel = bot.get_channel(KYRA_CHANNEL_ID)
        if channel:
            pins = _load_pins()
            ch_key = str(channel.id)
            if ch_key in pins:
                try:
                    msg = await channel.fetch_message(pins[ch_key])
                    await channel.send(f"**🔥 Guerre in corso (auto-refresh):**\n{msg.content}")
                    print(f"[AUTO] rilancio guerre ore {ora}:00 Europe/Rome")
                except:
                    pass

# -------------------------------
bot.run(DISCORD_TOKEN)
