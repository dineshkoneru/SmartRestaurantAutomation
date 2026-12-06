
"""Kitchen dashboard. Streamlit shows this as a second page in the sidebar."""
import sys
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

# make `import db` work from inside the pages/ folder
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import db  # noqa: E402
import ui  # noqa: E402

db.init_db()
st.set_page_config(page_title="Kitchen Dashboard", page_icon="👨‍🍳", layout="wide")
ui.inject_css()
ui.hero("Kitchen Dashboard", "New orders appear here by themselves (every 5 seconds).", "👨‍🍳")

# current status -> (next status, button label)
NEXT = {
    "New": ("Preparing", "▶️ Start preparing"),
    "Preparing": ("Ready", "✅ Mark ready"),
    "Ready": ("Delivered", "🛎️ Mark delivered"),
}


ICON = {"New": "🆕", "Preparing": "🔥", "Ready": "✅"}


def local_time(ts):
    """The database stores UTC; show the time on this computer's clock."""
    try:
        dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        return dt.astimezone().strftime("%I:%M %p")
    except (ValueError, TypeError):
        return str(ts)


def advance(order_id, new_status):
    db.update_status(order_id, new_status)


def order_card(o):
    with st.container(border=True):
        st.markdown(f"**Order #{o['id']}** · {local_time(o['created_at'])}")
        for it in o["items"]:
            note = f" — _{it['note']}_" if it["note"] else ""
            st.write(f"{it['qty']} × {it['name']}{note}")
        st.caption(f"Total ₹{o['total']}")
        nxt = NEXT.get(o["status"])
        if nxt:
            st.button(nxt[1], key=f"btn_{o['id']}", on_click=advance,
                      args=(o["id"], nxt[0]), use_container_width=True)


@st.fragment(run_every="5s")
def board():
    orders = db.get_orders()
    active = [o for o in orders if o["status"] != "Delivered"]
    done = [o for o in orders if o["status"] == "Delivered"]

    m1, m2, m3 = st.columns(3)
    m1.metric("Active orders", len(active))
    m2.metric("Delivered", len(done))
    m3.metric("Total sales", f"₹{sum(o['total'] for o in orders)}")

    cols = st.columns(3)
    for col, status in zip(cols, ["New", "Preparing", "Ready"]):
        with col:
            group = sorted((o for o in active if o["status"] == status), key=lambda o: o["id"])
            st.subheader(f"{ICON[status]} {status} ({len(group)})")
            if not group:
                st.caption("Nothing here")
            for o in group:  # oldest first
                order_card(o)

    with st.expander(f"Delivered orders ({len(done)})"):
        if not done:
            st.caption("No delivered orders yet.")
        for o in done:
            items = ", ".join(f"{i['qty']} × {i['name']}" for i in o["items"])
            st.write(f"#{o['id']} · {local_time(o['created_at'])} · {items} · ₹{o['total']}")


board()
