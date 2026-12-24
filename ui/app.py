import os
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://api:8000")

st.set_page_config(page_title="Incident Analyzer", page_icon="🛠️")
st.title("AI Incident Analyzer")
st.caption("Paste a log and get severity, root cause, and remediation.")

log_text = st.text_area("Incident log", height=300, max_chars=20000)

if st.button("Analyze", type="primary") and log_text.strip():
    with st.spinner("Running the crew..."):
        try:
            r = requests.post(
                f"{API_URL}/analyze",
                json={"log_text": log_text},
                timeout=1800,
            )
            r.raise_for_status()
            st.markdown(r.json()["report"])
        except requests.exceptions.RequestException:
            st.error("Analysis failed. Check that the API is running.")
