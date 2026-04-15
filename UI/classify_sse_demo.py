import streamlit as st
import requests

st.title("Classify Agent SSE Demo")

pdf_url = st.text_input("Enter PDF URL:")
session_id = st.text_input("Enter Session ID:")

if st.button("Classify Document"):    
    with st.spinner("Waiting for classification response..."):
        response = requests.post(
            "http://localhost:8090/process/stream",
            json={"url": pdf_url, "session_id": session_id},
            stream=True,
            headers={"accept": "text/event-stream"}
        )
        st.write("### Classification Response:")
        response_text = ""
        for line in response.iter_lines():
            if line:
                decoded = line.decode("utf-8")
                if decoded.startswith("data: "):
                    event = decoded[6:]
                    st.write(event)
                    response_text += event + "\n"
        st.text_area("Full SSE Response", response_text, height=200)
