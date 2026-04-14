import streamlit as st
import requests

st.title("Greet Agent SSE Demo")

user_query = st.text_input("Enter your query:", "Hello!")

if st.button("Send"):    
    with st.spinner("Waiting for response..."):
        response = requests.post(
            "http://localhost:8090/greet/stream",
            json={"query": user_query},
            stream=True,
            headers={"accept": "text/event-stream"}
        )
        st.write("### Response:")
        response_text = ""
        for line in response.iter_lines():
            if line:
                decoded = line.decode("utf-8")
                if decoded.startswith("data: "):
                    event = decoded[6:]
                    st.write(event)
                    response_text += event + "\n"
        st.text_area("Full SSE Response", response_text, height=200)
