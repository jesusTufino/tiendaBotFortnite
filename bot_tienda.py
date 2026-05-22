import discord
from discord.ext import commands
import subprocess
import os
from dotenv import load_dotenv

# CONFIGURA TUS DATOS AQUÍ
# Cargamos el archivo .env
load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
canal_str = os.getenv("CANAL_ID")

if not TOKEN:
    print("❌ ERROR: No se encontró DISCORD_TOKEN en el archivo .env")
    exit()

if not canal_str:
    print("❌ ERROR: No se encontró CANAL_ID en el archivo .env")
    exit()

ID_CANAL = int(canal_str)

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"✅ Bot conectado como {bot.user}")

@bot.command()
async def tienda(ctx):
    # Verificamos si el comando viene del canal correcto
    if ctx.channel.id != ID_CANAL:
        return

    await ctx.send("🔄 **Generando la tienda, espera un momento...**")

    # Ejecutamos tu script de la tienda desde el bot
    # Asegúrate de que el nombre del archivo coincida exactamente
    subprocess.run(["python3", "tienda_fortnite.py"])

    # Verificamos que la imagen se creó
    archivo = "fortnite_shop_premium.jpg"
    if os.path.exists(archivo):
        await ctx.send(file=discord.File(archivo))
    else:
        await ctx.send("❌ Error: No se pudo generar la imagen.")

bot.run(TOKEN)