"""Streamlit text and voice UI for the HR and IT helpdesk API."""

import os

import requests
import streamlit as st

API_URL = os.getenv("HELPDESK_API_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="HR and IT Helpdesk", page_icon="🛠️")
st.title("HR and IT Helpdesk")
st.caption("Ask about HR or IT policies, your assigned assets, or open a helpdesk ticket.")

with st.sidebar:
    st.subheader("Employee")
    employee_id = st.text_input("Employee ID (optional)", placeholder="e.g. E102")
    st.caption(f"API: {API_URL}")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

for item in st.session_state.chat_history:
    with st.chat_message(item["role"]):
        st.markdown(item["text"])
        if item["role"] == "assistant" and item.get("details"):
            with st.expander("Sources, tools, and guardrail status"):
                st.json(item["details"])

prompt = st.chat_input("Ask an HR or IT question")
if prompt:
    st.session_state.chat_history.append({"role": "user", "text": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        try:
            response = requests.post(
                f"{API_URL}/chat",
                json={"message": prompt, "employee_id": employee_id or None},
                timeout=120,
            )
            response.raise_for_status()
            result = response.json()
            answer = result.get("answer", "No answer returned.")
            st.markdown(answer)
            details = {key: result.get(key) for key in ("sources", "tool_calls", "blocked", "block_reason")}
            with st.expander("Sources, tools, and guardrail status"):
                st.json(details)
            st.session_state.chat_history.append({"role": "assistant", "text": answer, "details": details})
        except requests.RequestException as exc:
            st.error(f"Could not reach the helpdesk API: {exc}")

st.divider()
st.subheader("Voice question")
recording = st.audio_input("Record a question")
if recording is not None:
    st.audio(recording)
    if st.button("Send recording", type="primary"):
        with st.spinner("Transcribing and answering…"):
            try:
                response = requests.post(
                    f"{API_URL}/voice",
                    files={"audio": (recording.name or "recording.wav", recording.getvalue(), recording.type or "audio/wav")},
                    data={"employee_id": employee_id} if employee_id else {},
                    timeout=180,
                )
                response.raise_for_status()
                result = response.json()
                st.markdown(f"**Transcript:** {result.get('transcript', '')}")
                st.markdown(f"**Answer:** {result.get('answer', '')}")
                if result.get("audio_base64"):
                    import base64
                    st.audio(base64.b64decode(result["audio_base64"]), format="audio/mp3")
                with st.expander("Sources, tools, and guardrail status"):
                    st.json({key: result.get(key) for key in ("sources", "tool_calls", "blocked", "block_reason")})
            except requests.RequestException as exc:
                st.error(f"Voice request failed: {exc}")
