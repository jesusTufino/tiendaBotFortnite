import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from io import BytesIO
from datetime import datetime
import math

# =========================================================
# CONFIGURACIÓN
# =========================================================

URL_SHOP = "https://fortnite-api.com/v2/shop"

ANCHO_CANVAS = 1400
COLUMNAS = 5

MARGEN = 20
ESPACIO_ENTRE = 15
RADIO_CARD = 18

# =========================================================
# CONEXIÓN SEGURA
# =========================================================

session = requests.Session()
retries = Retry(total=5, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
session.mount("https://", HTTPAdapter(max_retries=retries))

headers = {"User-Agent": "Mozilla/5.0"}

# =========================================================
# HERRAMIENTAS DE DIBUJO
# =========================================================

def convertir_hex_a_rgb(codigo_hex):
    try:
        codigo_hex = codigo_hex.replace("#", "")[:6]
        return (int(codigo_hex[0:2], 16), int(codigo_hex[2:4], 16), int(codigo_hex[4:6], 16))
    except:
        return (80, 80, 80)

def crear_gradiente(size, color_top, color_bottom):
    base = Image.new("RGB", size, color_top)
    top = Image.new("RGB", size, color_bottom)
    mask = Image.new("L", size)
    mask_data = []
    for y in range(size[1]):
        valor = int(255 * (y / size[1]))
        mask_data.extend([valor] * size[0])
    mask.putdata(mask_data)
    return Image.composite(top, base, mask)

def dibujar_texto_con_sombra(draw, pos, texto, font, fill=(255,255,255)):
    x, y = pos
    draw.text((x+2, y+2), texto, font=font, fill=(0,0,0))
    draw.text((x, y), texto, font=font, fill=fill)

def crear_mascara_redondeada(size, radius):
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0,0,size[0],size[1]], radius=radius, fill=255)
    return mask

def descargar_imagen(url):
    try:
        r = session.get(url, headers=headers, timeout=10)
        r.raise_for_status()
        return Image.open(BytesIO(r.content)).convert("RGBA")
    except:
        return None

# =========================================================
# OBTENER DATOS DE LA TIENDA
# =========================================================

print("🛒 Descargando la tienda de Fortnite...")

try:
    res = session.get(URL_SHOP, headers=headers, timeout=15)
    res.raise_for_status()
    data = res.json()["data"]
    entradas = data["entries"]
    
    vbuck_url = data.get("vbuckIcon", "https://fortnite-api.com/images/vbuck.png")
    icono_pavos = descargar_imagen(vbuck_url)
    if icono_pavos:
        icono_pavos = icono_pavos.resize((24,24))
except Exception as e:
    print(f"❌ Error al conectar: {e}")
    exit()

# =========================================================
# FILTRAR TODOS LOS TIPOS DE OBJETOS
# =========================================================

entradas_validas = []
for entrada in entradas:
    item = None
    
    # Revisamos si es un personaje, canción, instrumento, carro o lego
    if entrada.get("brItems"): item = entrada["brItems"][0]
    elif entrada.get("tracks"): item = entrada["tracks"][0]
    elif entrada.get("instruments"): item = entrada["instruments"][0]
    elif entrada.get("cars"): item = entrada["cars"][0]
    elif entrada.get("legoKits"): item = entrada["legoKits"][0]
    elif entrada.get("items"): item = entrada["items"][0]
        
    if item:
        entrada["item_seguro"] = item
        entradas_validas.append(entrada)

entradas_validas.sort(key=lambda x: x.get("sortPriority", 0), reverse=True)

total_items = len(entradas_validas)
if total_items == 0:
    print("No hay nada en la tienda hoy.")
    exit()

# =========================================================
# MEDIDAS DEL LIENZO
# =========================================================

ANCHO_CARD = (ANCHO_CANVAS - (2 * MARGEN) - (ESPACIO_ENTRE * (COLUMNAS - 1))) // COLUMNAS
ALTO_CARD = ANCHO_CARD + 30
FILAS = math.ceil(total_items / COLUMNAS)

MARGEN_SUPERIOR = 20
ALTO_FOOTER = 80
ALTO_CANVAS = MARGEN_SUPERIOR + FILAS * (ALTO_CARD + ESPACIO_ENTRE) + ALTO_FOOTER

lienzo = Image.new("RGB", (ANCHO_CANVAS, ALTO_CANVAS), (15,15,20))
dibujo = ImageDraw.Draw(lienzo)

# =========================================================
# FUENTES
# =========================================================

try:
    f_nombre = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
    f_precio = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 18)
    f_footer = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
except:
    f_nombre = f_precio = f_footer = ImageFont.load_default()

# =========================================================
# DIBUJAR TARJETAS
# =========================================================

for i, entrada in enumerate(entradas_validas):
    col = i % COLUMNAS
    fila = i // COLUMNAS
    x = MARGEN + col * (ANCHO_CARD + ESPACIO_ENTRE)
    y = MARGEN_SUPERIOR + fila * (ALTO_CARD + ESPACIO_ENTRE)
    
    item = entrada["item_seguro"]
    precio = entrada.get("finalPrice", 0)

    # 1. IDENTIFICAR NOMBRE Y FOTO (A prueba de fallos)
    img_url = None
    
    if entrada.get("bundle"):
        nombre = entrada["bundle"].get("name", "PAQUETE")
        img_url = entrada["bundle"].get("image")
    else:
        # Algunas cosas usan "name" y las canciones usan "title"
        nombre = item.get("name") or item.get("title") or "OBJETO"
        
    nombre = str(nombre).upper()
        
    # Si aún no tenemos la imagen de un paquete, buscamos la del objeto
    if not img_url:
        # Prioridad 1: Imágenes promocionales limpias (Renders)
        render_images = entrada.get("newDisplayAsset", {}).get("renderImages", [])
        if render_images and len(render_images) > 0:
            img_url = render_images[0].get("image")
            
        # Prioridad 2: Buscar en todas las ubicaciones posibles
        if not img_url:
            if "albumArt" in item:
                img_url = item["albumArt"]
            else:
                images = item.get("images", {})
                img_url = (images.get("featured") or images.get("large") or 
                           images.get("icon") or images.get("smallIcon") or 
                           images.get("small"))

    # 2. DEFINIR COLORES
    top_color = (60,60,60)
    bottom_color = (20,20,20)
    
    series = item.get("series")
    if series and series.get("colors"):
        colores = series["colors"]
        top_color = convertir_hex_a_rgb(colores[0])
        bottom_color = convertir_hex_a_rgb(colores[-1])
    elif entrada.get("colors"):
        colors = entrada["colors"]
        top_color = convertir_hex_a_rgb(colors.get("color1", "666666"))
        bottom_color = convertir_hex_a_rgb(colors.get("color3", "111111"))

    # 3. CREAR TARJETA
    card = Image.new("RGBA", (ANCHO_CARD, ALTO_CARD), (0,0,0,0))
    card_draw = ImageDraw.Draw(card)

    bg = crear_gradiente((ANCHO_CARD, ALTO_CARD), top_color, bottom_color)
    card.paste(bg, (0,0))
    
    overlay = Image.new("RGBA", (ANCHO_CARD, ALTO_CARD), (0,0,0,50))
    card.paste(overlay, (0,0), overlay)

    # 4. PEGAR IMAGEN
    if img_url:
        img = descargar_imagen(img_url)
        if img:
            max_w = int(ANCHO_CARD * 0.95)
            max_h = int(ALTO_CARD * 0.75)
            ratio = min(max_w / img.width, max_h / img.height)
            
            nuevo_w = int(img.width * ratio)
            nuevo_h = int(img.height * ratio)
            
            try:
                resample_method = Image.Resampling.LANCZOS
            except AttributeError:
                resample_method = Image.LANCZOS
                
            img = img.resize((nuevo_w, nuevo_h), resample_method)
            
            img_x = (ANCHO_CARD - nuevo_w) // 2
            img_y = (ALTO_CARD - nuevo_h) // 2 - 15
            
            # Sombra brillante atrás
            glow = Image.new("RGBA", (nuevo_w + 80, nuevo_h + 80), (255,255,255,0))
            glow_draw = ImageDraw.Draw(glow)
            glow_draw.ellipse([0,0,glow.width,glow.height], fill=(255,255,255,30))
            glow = glow.filter(ImageFilter.GaussianBlur(30))
            card.paste(glow, (img_x - 40, img_y - 20), glow)
            
            card.paste(img, (img_x, img_y), img)

    # 5. TEXTOS Y BORDES
    footer_color = (0,0,0)
    if entrada.get("colors"):
        footer_color = convertir_hex_a_rgb(entrada["colors"].get("textBackgroundColor", "000000"))
    
    alto_footer = 58
    footer = Image.new("RGBA", (ANCHO_CARD, alto_footer), footer_color + (220,))
    card.paste(footer, (0, ALTO_CARD - alto_footer), footer)

    if len(nombre) > 22:
        nombre = nombre[:20] + ".."
    dibujar_texto_con_sombra(card_draw, (12, ALTO_CARD - 52), nombre, f_nombre)

    precio_y = ALTO_CARD - 24
    if icono_pavos:
        card.paste(icono_pavos, (12, precio_y - 2), icono_pavos)
    dibujar_texto_con_sombra(card_draw, (42, precio_y), str(precio), f_precio)

    card_draw.rounded_rectangle([0,0,ANCHO_CARD-1,ALTO_CARD-1], radius=RADIO_CARD, outline=(255,255,255,70), width=2)

    mask = crear_mascara_redondeada((ANCHO_CARD, ALTO_CARD), RADIO_CARD)
    lienzo.paste(card, (x, y), mask)

# =========================================================
# PIE DE PÁGINA FINAL
# =========================================================

fecha = datetime.now().strftime("%d/%m/%Y")
texto_footer = f"FORTNITE ITEM SHOP • {fecha} / ZANEDII"
bbox = dibujo.textbbox((0,0), texto_footer, font=f_footer)
texto_w = bbox[2] - bbox[0]
x_texto = (ANCHO_CANVAS - texto_w) // 2
dibujar_texto_con_sombra(dibujo, (x_texto, ALTO_CANVAS - 55), texto_footer, f_footer)

archivo_salida = "fortnite_shop_premium.jpg"
lienzo.convert("RGB").save(archivo_salida, "JPEG", quality=85, optimize=True)

print("\n✅ IMAGEN DE LA TIENDA CREADA CON ÉXITO")