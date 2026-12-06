"""Look and feel: theme CSS, hero banner and menu cards (with optional food photos)."""
import base64
import html
import io
import re
from pathlib import Path

import streamlit as st

NAME = "Spice Route Kitchen"
TAGLINE = "Chat with our AI waiter. Your order goes straight to the kitchen."
IMAGES_DIR = Path(__file__).parent / "images"
EXTS = (".jpg", ".jpeg", ".png", ".webp")

EMOJI = {
    "Veg Biryani": "🍛", "Chicken Biryani": "🍛", "Paneer Butter Masala": "🍲",
    "Butter Chicken": "🍗", "Masala Dosa": "🥞", "Idli (3 pcs)": "🍥",
    "Plain Naan": "🍞", "Butter Naan": "🍞", "Veg Fried Rice": "🍚",
    "Chicken 65": "🍗", "Gobi Manchurian": "🥦", "Mango Lassi": "🥭",
    "Masala Chai": "☕", "Cold Coffee": "🧋", "Gulab Jamun (2 pcs)": "🍮",
    "Ice Cream Scoop": "🍨",
}
CATEGORY_EMOJI = {"Main": "🍛", "Tiffin": "🥞", "Bread": "🍞", "Chinese": "🥡",
                  "Starter": "🍗", "Drink": "🥤", "Dessert": "🍨"}
CATEGORY_BG = {
    "Main": "#FFE3C2,#FFC78A", "Tiffin": "#FFF1C9,#FFE08A", "Bread": "#F6E7D2,#EBCB9E",
    "Chinese": "#FFE0D6,#FFB8A0", "Starter": "#FFD9D0,#FFAE9B", "Drink": "#FFEBC9,#FFD08A",
    "Dessert": "#FFE0EC,#FFC2DA",
}

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');
.stApp{font-family:'Poppins','Segoe UI',sans-serif;}
footer,.stDeployButton{display:none!important;}
.block-container,[data-testid="stMainBlockContainer"]{padding-top:1.5rem;padding-bottom:5rem;}
@keyframes fadeUp{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
@keyframes drift{0%{background-position:0% 50%}50%{background-position:100% 50%}100%{background-position:0% 50%}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
.hero{display:flex;align-items:center;gap:1rem;padding:1.3rem 1.5rem;margin-bottom:1rem;border-radius:20px;color:#fff;
background:linear-gradient(120deg,#7A1F1F,#C2410C,#E8590C,#C2410C);background-size:300% 300%;
animation:drift 12s ease infinite,fadeUp .6s ease;box-shadow:0 8px 24px rgba(122,31,31,.25);}
.hero-emoji{font-size:3rem;line-height:1;animation:bob 3s ease-in-out infinite;}
.hero-title{font-size:1.9rem;font-weight:700;line-height:1.15;margin:0;}
.hero-sub{font-size:.95rem;opacity:.92;margin:.3rem 0 0;}
.dish-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:.8rem;}
.dish{background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 2px 10px rgba(43,27,18,.08);
transition:transform .2s ease,box-shadow .2s ease;animation:fadeUp .5s ease both;}
.dish:hover{transform:translateY(-4px);box-shadow:0 10px 22px rgba(43,27,18,.16);}
.dish-img{height:96px;display:flex;align-items:center;justify-content:center;font-size:2.8rem;}
.dish-img img{width:100%;height:100%;object-fit:cover;display:block;}
.dish-body{padding:.6rem .75rem .75rem;}
.dish-name{font-weight:600;font-size:.86rem;line-height:1.25;color:#2B1B12;display:flex;gap:.4rem;align-items:flex-start;}
.dot{flex:none;width:.75rem;height:.75rem;border:2px solid;border-radius:3px;margin-top:.15rem;}
.dot.veg{border-color:#1B8A3A;background:radial-gradient(circle,#1B8A3A 42%,transparent 47%);}
.dot.non{border-color:#B3261E;background:radial-gradient(circle,#B3261E 42%,transparent 47%);}
.dish-meta{display:flex;justify-content:space-between;align-items:center;margin-top:.35rem;font-size:.85rem;}
.price{font-weight:700;color:#C2410C;}
.stButton>button{border-radius:999px;transition:transform .15s ease,box-shadow .15s ease;}
.stButton>button:hover{transform:translateY(-2px);box-shadow:0 6px 14px rgba(232,89,12,.25);}
[data-testid="stChatMessage"]{border-radius:16px;animation:fadeUp .35s ease;}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px;}
@media (max-width:640px){
.hero{padding:1rem;gap:.7rem;border-radius:16px}.hero-emoji{font-size:2.2rem}
.hero-title{font-size:1.35rem}.hero-sub{font-size:.8rem}
.dish-grid{grid-template-columns:repeat(2,1fr)}.dish-img{height:80px}
.block-container,[data-testid="stMainBlockContainer"]{padding-left:.8rem;padding-right:.8rem;}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""


def _one_line(text):
    # Streamlit's markdown breaks on blank lines / indented lines, so flatten the HTML.
    return "".join(line.strip() for line in text.splitlines())


def inject_css():
    st.markdown(f"<style>{_one_line(CSS)}</style>", unsafe_allow_html=True)


def hero(title=NAME, subtitle=TAGLINE, emoji="🍛"):
    st.markdown(_one_line(f"""
    <div class="hero"><div class="hero-emoji">{emoji}</div>
    <div><div class="hero-title">{html.escape(title)}</div>
    <div class="hero-sub">{html.escape(subtitle)}</div></div></div>"""), unsafe_allow_html=True)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def find_image(name):
    for ext in EXTS:
        p = IMAGES_DIR / (slug(name) + ext)
        if p.exists():
            return p
    return None


@st.cache_data(show_spinner=False)
def _data_uri(path_str, mtime):
    from PIL import Image  # installed together with Streamlit
    img = Image.open(path_str).convert("RGB")
    img.thumbnail((480, 480))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=82)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def _dish_card(m, i):
    name = html.escape(m["name"])
    photo = find_image(m["name"])
    if photo:
        uri = _data_uri(str(photo), photo.stat().st_mtime)
        inner, bg = f'<img src="{uri}" alt="{name}">', "#eee"
    else:
        inner = EMOJI.get(m["name"], CATEGORY_EMOJI.get(m["category"], "🍽️"))
        bg = f"linear-gradient(135deg,{CATEGORY_BG.get(m['category'], '#FFE3C2,#FFC78A')})"
    spice = "🌶️" * int(m["spicy"])
    return (f'<div class="dish" style="animation-delay:{i * 40}ms">'
            f'<div class="dish-img" style="background:{bg}">{inner}</div>'
            f'<div class="dish-body"><div class="dish-name">'
            f'<span class="dot {"veg" if m["veg"] else "non"}"></span>{name}</div>'
            f'<div class="dish-meta"><span class="price">₹{int(m["price"])}</span>'
            f'<span>{spice}</span></div></div></div>')


def menu_grid_html(menu):
    return '<div class="dish-grid">' + "".join(_dish_card(m, i) for i, m in enumerate(menu)) + "</div>"


if __name__ == "__main__":
    import db
    print(f"Put photos in: {IMAGES_DIR}\nName each file like this (.jpg / .png / .webp):\n")
    for n, *_ in db.SEED_MENU:
        print(f"  {slug(n)}.jpg   <- {n}")