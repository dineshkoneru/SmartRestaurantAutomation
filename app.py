
"""Customer ordering page. Run: python -m streamlit run app.py"""
import os

import streamlit as st

import db
import ordering
import ui

db.init_db()
menu = db.get_menu()

st.set_page_config(page_title=ui.NAME, page_icon="🍛", layout="centered")
ui.inject_css()
ui.hero()

# Links to the other pages (the sidebar can be hidden, especially on phones)
nav1, nav2 = st.columns(2)
try:
    nav1.page_link("pages/1_Kitchen.py", label="Kitchen dashboard", icon="👨‍🍳")
    nav2.page_link("pages/2_Forecast.py", label="Sales forecast", icon="📈")
except Exception:
    pass  # pages folder missing: the app still works without the links

# Locally the key comes from the terminal; when deployed it comes from Streamlit "Secrets".
if not os.environ.get("GEMINI_API_KEY"):
    try:
        os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass

if not os.environ.get("GEMINI_API_KEY"):
    st.error("GEMINI_API_KEY is not set. See README.md, Step 2.")
    st.stop()

if "history" not in st.session_state:
    st.session_state.history = [{"role": "assistant",
                                 "text": "Hi! Welcome 👋 What would you like to eat today?"}]
    st.session_state.cart = []
    st.session_state.done = False


def set_pending(text):
    st.session_state.pending = text


# ---- menu cards (a grid that works on phones too) ----
with st.expander("📖 View menu", expanded=len(st.session_state.history) <= 1):
    st.markdown(ui.menu_grid_html(menu), unsafe_allow_html=True)

# ---- cart ----
cart = st.session_state.cart
if cart:
    with st.container(border=True):
        st.markdown("**🛒 Your cart**")
        for i in cart:
            note = f" _({i['note']})_" if i["note"] else ""
            st.write(f"{i['qty']} × {i['name']} — ₹{i['qty'] * i['price']}{note}")
        st.markdown(f"**Total: ₹{sum(i['qty'] * i['price'] for i in cart)}**")

# ---- quick-start buttons (only at the start) ----
if len(st.session_state.history) <= 1 and not st.session_state.done:
    st.caption("Not sure what to type? Tap one:")
    quick = [("🍗 Chicken biryani + lassi", "1 chicken biryani and 1 mango lassi"),
             ("🥬 Veg and not spicy", "Suggest something vegetarian and not spicy"),
             ("⭐ What's popular?", "What are your most popular dishes?")]
    for col, (label, text) in zip(st.columns(3), quick):
        col.button(label, on_click=set_pending, args=(text,), use_container_width=True)

# ---- chat ----
for h in st.session_state.history:
    with st.chat_message(h["role"], avatar="🍛" if h["role"] == "assistant" else "🙂"):
        st.write(h["text"])

typed = st.chat_input("Type your order...", disabled=st.session_state.done)
prompt = typed or st.session_state.pop("pending", None)

if prompt and not st.session_state.done:
    st.session_state.history.append({"role": "user", "text": prompt})
    with st.spinner("Thinking..."):
        try:
            result = ordering.ask_llm(st.session_state.history, menu)
        except Exception as e:
            result = {"reply": f"Sorry, something went wrong: {e}", "cart": None, "confirmed": False}

    if result["cart"] is not None:
        st.session_state.cart = ordering.validate_cart(result["cart"], menu)

    reply = result["reply"]
    if result["confirmed"] and st.session_state.cart:
        order_id = db.save_order("Guest", st.session_state.cart)
        reply += f"\n\n✅ Order #{order_id} placed! The kitchen is on it."
        st.session_state.done = True

    st.session_state.history.append({"role": "assistant", "text": reply})
    st.rerun()

if st.session_state.done and st.button("Start a new order"):
    for k in ("history", "cart", "done", "pending"):
        st.session_state.pop(k, None)
    st.rerun()
