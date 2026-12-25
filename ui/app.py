"""Render the NEXUS landing page and live chat sandbox in Streamlit."""

import json
import os
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

UI_DIR = Path(__file__).resolve().parent
API_URL = os.getenv("HELPDESK_API_URL", "http://localhost:8000").rstrip("/")
EMPLOYEE_ID = os.getenv("NEXUS_EMPLOYEE_ID", "E102")

st.set_page_config(
    page_title="NEXUS — Ask Your HR & IT Agent Today",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

html = (UI_DIR / "nexus.html").read_text(encoding="utf-8")
css = (UI_DIR / "nexus.css").read_text(encoding="utf-8")
javascript = (UI_DIR / "nexus.js").read_text(encoding="utf-8")

# Streamlit's HTML component uses an isolated iframe, so inline the two local
# assets here. Their source remains split into one CSS file and one JS file.
html = html.replace('<link rel="stylesheet" href="nexus.css" />', f"<style>\n{css}\n</style>")
html = html.replace('<script src="nexus.js"></script>', f"<script>\n{javascript}\n</script>")
html = html.replace('"__HELPDESK_CHAT_ENDPOINT__"', json.dumps(f"{API_URL}/chat"))
html = html.replace('"__HELPDESK_EMPLOYEE_ID__"', json.dumps(EMPLOYEE_ID))

# The document is intentionally taller than the viewport so all landing-page
# sections and the live sandbox remain in one continuous, scrollable page.
components.html(html, height=5000, scrolling=True)
