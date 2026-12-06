"""AI ordering logic. The LLM talks to the customer; plain Python checks everything it returns."""
import json
import os

MODEL = "gemini-3.5-flash-lite"  # free-tier model; change here if Google renames it


def menu_as_text(menu):
    lines = []
    for m in menu:
        tags = ("Veg" if m["veg"] else "Non-veg") + f", spice {m['spicy']}/3"
        lines.append(f"{m['id']}. {m['name']} ({m['category']}) - Rs.{m['price']} [{tags}]")
    return "\n".join(lines)


def build_system_prompt(menu):
    return f"""You are the friendly ordering assistant for a small Indian restaurant.
Only sell items from this menu (use the exact item ids):

{menu_as_text(menu)}

Rules:
- Never invent items or prices. If something is not on the menu, say so and suggest a similar item.
- Keep replies short and warm. Suggest at most one add-on (e.g. a drink with a biryani).
- Keep track of the full current cart on every turn (not only new items).
- Put customer requests like "less spicy" in the item's note.
- Set "confirmed" to true ONLY after the customer clearly says to place/confirm the order.

Reply ONLY with JSON in exactly this shape:
{{"reply": "text to show the customer",
  "cart": [{{"item_id": 1, "qty": 2, "note": ""}}],
  "confirmed": false}}"""


def parse_llm_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {"reply": "Sorry, I didn't catch that. Could you say it again?", "cart": None, "confirmed": False}
    return {
        "reply": str(data.get("reply", "")),
        "cart": data.get("cart"),
        "confirmed": bool(data.get("confirmed", False)),
    }


def validate_cart(raw_cart, menu):
    """Never trust the LLM with prices or ids: rebuild the cart from the real menu."""
    by_id = {m["id"]: m for m in menu}
    clean = []
    for row in raw_cart or []:
        try:
            item_id, qty = int(row["item_id"]), int(row["qty"])
        except (KeyError, TypeError, ValueError):
            continue
        if item_id in by_id and 0 < qty <= 20:
            clean.append({
                "item_id": item_id,
                "name": by_id[item_id]["name"],
                "qty": qty,
                "price": by_id[item_id]["price"],
                "note": str(row.get("note", ""))[:100],
            })
    return clean


def ask_llm(history, menu):
    """history = [{'role': 'user'|'assistant', 'text': str}]"""
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    contents = [
        {"role": "user" if h["role"] == "user" else "model", "parts": [{"text": h["text"]}]}
        for h in history
    ]
    resp = client.models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=build_system_prompt(menu),
            response_mime_type="application/json",
            temperature=0.3,
        ),
    )
    return parse_llm_json(resp.text)
