#!/usr/bin/env python3
"""Generate polished screenshots for the project README.

Creates two images in assets/:
  1. screenshot-carla.png    -- Carla CLI terminal interaction
  2. screenshot-swagger.png  -- FastAPI Swagger /docs page

Usage:
    uv run python3 generate_screenshots.py
"""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import os

ASSETS = Path(__file__).resolve().parent / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def load_font(size, mono=True):
    p = FONT_MONO if mono else FONT_SANS
    if p and os.path.exists(p):
        return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def text_w(text, font_obj):
    b = font_obj.getbbox(text)
    return b[2] - b[0]


# Colours
BG = (28, 28, 30)
HEADER_BG = (40, 42, 48)
GREEN = (72, 188, 108)
WHITE = (220, 220, 220)
BLUE = (140, 200, 240)
CYAN = (90, 190, 230)
DIM = (110, 120, 130)
SW_BG = (32, 34, 38)
SCHEMA_BG = (48, 52, 62)
GET_C = (71, 146, 237)
POST_C = (47, 181, 118)
PATCH_C = (200, 155, 45)


def rbox(d, xy, r, fill):
    d.rounded_rectangle(xy, radius=r, fill=fill)


# ------------------------------------------------------------------
# 1. Carla Screenshot
# ------------------------------------------------------------------

def make_carla():
    f15 = load_font(15)
    ch = 20
    mx = 28

    scene = []

    def add(style, text):
        for t in text.split("\n"):
            scene.append((style, t))

    add("header",
        "Coffee Shop Inventory  |  AI-Powered Stock Assistant")
    add("gap", "")
    add("dim", "Session started.  Type your request or 'exit' to quit.")
    add("gap", "")
    add("prompt", "what's in stock?")
    add("gap", "")

    inv_lines = (
        "Here's our current inventory:\n"
        "\n"
        "  1. Oat Milk ................. 25 units\n"
        "  2. Arabica Coffee Beans ..... 8 kg\n"
        "  3. Vanilla Syrup ............ 15 bottles\n"
        "  4. Chocolate Powder ......... 5 kg\n"
        "  5. Almond Milk .............. 12 units\n"
        "  6. Coconut Milk ............. 10 units\n"
        "  7. Caramel Sauce ............ 6 bottles\n"
        "  8. Matcha Powder ............ 3 kg\n"
        "  9. Espresso Cups (100-pack) . 4 units\n"
        " 10. Paper Straws (500-pack) .. 2 units\n"
        " 11. Whipped Cream Canisters .. 9 units\n"
        " 12. Cold Brew Concentrate .... 7 liters\n"
        " 13. Cinnamon Powder .......... 1 kg\n"
        " 14. Honey .................... 3 bottles\n"
        " 15. Agave Syrup .............. 4 bottles"
    )
    add("resp", inv_lines)
    add("gap", "")
    add("prompt", "what's low on stock?")
    add("gap", "")
    add("dim", "Calling get_low_stock_alerts(threshold=10) ... done")
    add("gap", "")

    alerts = (
        "These products are running low (threshold <= 10):\n"
        "\n"
        "  - Arabica Coffee Beans ..... 8 kg\n"
        "  - Chocolate Powder ......... 5 kg\n"
        "  - Matcha Powder ............ 3 kg\n"
        "  - Espresso Cups ............ 4 units\n"
        "  - Paper Straws ............. 2 units\n"
        "  - Cinnamon Powder .......... 1 kg\n"
        "  - Honey .................... 3 bottles\n"
        "\n"
        "Would you like me to restock any of these?"
    )
    add("resp", alerts)
    add("gap", "")
    add("prompt",
         "restock Arabica Coffee Beans by 5, "
         "then add 20 boxes of Chai Tea Bags")
    add("gap", "")
    add("dim", "update_stock(product_id=2, delta=5) ... done")
    add("dim",
         "add_product(name='Chai Tea Bags', quantity=20, unit='boxes') "
         "... done")
    add("gap", "")

    done_lines = (
        "Done! Here's what I did:\n"
        "\n"
        "  * Arabica Coffee Beans: 8 -> 13 kg\n"
        "  * New product: Chai Tea Bags - 20 boxes\n"
        "\n"
        "Need anything else?"
    )
    add("resp", done_lines)
    add("gap", "")
    add("prompt", "exit")
    add("gap", "")
    add("resp", "Goodbye! Happy to help anytime.")

    # Calculate size
    max_w = 720
    total_h = mx * 2
    for style, _ in scene:
        if style != "gap":
            total_h += ch + 2

    img = Image.new("RGB", (max_w, total_h), BG)
    d = ImageDraw.Draw(img)

    y = mx
    for style, text in scene:
        if style == "gap":
            y += 4
            continue
        if style == "header":
            rbox(d, (mx // 2, y, max_w - mx // 2, y + 38), 6, HEADER_BG)
            d.text((mx + 16, y + 8), text, fill=CYAN, font=f15)
            y += 44
            continue
        if style == "dim":
            d.text((mx, y), text, fill=DIM, font=f15)
            y += ch + 2
            continue
        if style == "prompt":
            d.text((mx, y), "Carla > ", fill=GREEN, font=f15)
            pw = text_w("Carla > ", f15)
            d.text((mx + pw, y), text, fill=WHITE, font=f15)
            y += ch + 2
            continue
        if style == "resp":
            for line in text.split("\n"):
                d.text((mx, y), line, fill=BLUE, font=f15)
                y += ch + 2
            continue

    return img


# ------------------------------------------------------------------
# 2. Swagger Screenshot
# ------------------------------------------------------------------

def make_swagger():
    f13 = load_font(13)
    f15 = load_font(15)
    f20 = load_font(20, mono=False)
    ch = 20
    mx = 28
    cw = text_w("W", f13)
    img_w = int(cw * 76) + mx * 2

    img = Image.new("RGB", (img_w, 2000), SW_BG)
    d = ImageDraw.Draw(img)
    y = mx

    # Title bar
    rbox(d, (mx // 2, y, img_w - mx // 2, y + 40), 6, (44, 48, 55))
    d.text((mx + 12, y + 10),
           "FastAPI - API Documentation (Swagger UI)",
           fill=CYAN, font=f15)
    y += 52

    # Main title
    d.text((mx, y), "Inventory Agent API", fill=WHITE, font=f20)
    y += 34

    def section(title):
        nonlocal y
        y += 4
        rbox(d, (mx, y, img_w - mx, y + ch + 6), 4, (44, 47, 55))
        d.text((mx + 12, y + 4), title, fill=WHITE, font=f15)
        y += ch + 14

    def method_badge(method, x, y):
        col = {"GET": GET_C, "POST": POST_C, "PATCH": PATCH_C}.get(
            method, (180, 180, 180))
        bw = text_w(method + "  ", f13)
        rbox(d, (x, y - 2, x + bw + 10, y + ch - 2), 4, col)
        d.text((x + 5, y - 2), method, fill=WHITE, font=f13)
        return bw + 12

    def endpoint(method, path, desc):
        nonlocal y
        bw = method_badge(method, mx, y + 4)
        px = mx + bw + 8
        d.text((px, y + 4), path, fill=CYAN, font=f13)
        dy = y + ch + 2
        d.text((mx + 12, dy), desc, fill=DIM, font=f13)
        y = dy + ch + 4

    def schema_block(name, fields):
        nonlocal y
        rbox(d, (mx - 4, y, img_w - mx + 4, y + ch + 4), 4, SCHEMA_BG)
        d.text((mx + 8, y + 3), name, fill=CYAN, font=f15)
        y += ch + 10
        for fname, ftype, fdesc in fields:
            col1 = f"{fname}:  {ftype}"
            bw = text_w(col1, f13)
            d.text((mx + 16, y), col1, fill=GREEN, font=f13)
            d.text((mx + 20 + bw, y), f"- {fdesc}", fill=DIM, font=f13)
            y += ch + 1
        y += 6

    section("Endpoints")
    endpoint("GET", "/health",
             "Health check - returns {status: ok}")
    endpoint("GET", "/inventory",
             "List all products with current stock levels")
    endpoint("POST", "/inventory",
             "Create a new product - body: {name, quantity, unit}")
    endpoint("PATCH", "/inventory/{product_id}",
             "Update stock via delta - body: {delta: +/-N}")
    endpoint("GET", "/inventory/alerts?threshold={n}",
             "Low-stock alerts - default threshold=10")

    section("Schemas")
    schema_block("ProductCreate", [
        ("name", "string", "Product name"),
        ("quantity", "integer", "Stock quantity"),
        ("unit", "string", "Unit of measure (liters, kg, bottles)"),
    ])
    schema_block("ProductUpdate", [
        ("delta", "integer", "Positive or negative quantity change"),
    ])
    schema_block("Product", [
        ("id", "integer", "Auto-generated product ID"),
        ("name", "string", "Product name"),
        ("quantity", "integer", "Current stock level"),
        ("unit", "string", "Unit of measure"),
    ])

    y += 10
    d.text((mx, y),
           "Server: uvicorn  |  Framework: FastAPI  |  Docs: Swagger UI",
           fill=DIM, font=f13)
    y += 34

    return img.crop((0, 0, img_w, y))


# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------

def main():
    print("Generating screenshots ...")

    i1 = make_carla()
    p1 = ASSETS / "screenshot-carla.png"
    i1.save(str(p1))
    print(f"  Done {p1}  ({i1.size[0]}x{i1.size[1]}px)")

    i2 = make_swagger()
    p2 = ASSETS / "screenshot-swagger.png"
    i2.save(str(p2))
    print(f"  Done {p2}  ({i2.size[0]}x{i2.size[1]}px)")

    print()
    print("Add to README.md (before Setup):")
    print()
    print('  <div style="display: flex; gap: 12px; flex-wrap: wrap;">')
    print('    <img src="assets/screenshot-carla.png"'
          ' alt="Carla CLI demo" width="360">')
    print('    <img src="assets/screenshot-swagger.png"'
          ' alt="FastAPI Swagger documentation" width="360">')
    print('  </div>')


if __name__ == "__main__":
    main()