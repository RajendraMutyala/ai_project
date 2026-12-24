import os
import time

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://api:8000")

st.set_page_config(page_title="Incident Analyzer", page_icon="🛠️")
st.title("AI Incident Analyzer")
st.caption("Paste a log and get severity, root cause, and remediation.")

if "job_id" not in st.session_state:
    st.session_state.job_id = None

log_text = st.text_area("Incident log", height=300, max_chars=20000)

if st.button("Analyze", type="primary") and log_text.strip():
    try:
        r = requests.post(
            f"{API_URL}/analyze",
            json={"log_text": log_text},
            timeout=30,
        )
        r.raise_for_status()
        st.session_state.job_id = r.json()["job_id"]
    except Exception as e:
        st.error(f"Could not start analysis: {type(e).__name__}: {e}")
        st.session_state.job_id = None

if st.session_state.job_id:
    st.info(f"Job {st.session_state.job_id}")
    placeholder = st.empty()

    while True:
        try:
            r = requests.get(
                f"{API_URL}/jobs/{st.session_state.job_id}",
                timeout=30,
            )
            r.raise_for_status()
            job = r.json()
        except Exception as e:
            placeholder.error(f"Status check failed: {e}")
            break

        status = job.get("status")

        if status == "completed":
            st.markdown(job["report"])
            st.session_state.job_id = None
            break

        if status == "failed":
            placeholder.error(f"Analysis failed: {job.get('error')}")
            st.session_state.job_id = None
            break

        placeholder.info(f"Status: {status}. Checking again in 5 seconds...")
        time.sleep(5)
