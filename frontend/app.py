import streamlit as st
import requests

BACKEND_URL = "http://localhost:8000/chat"

st.set_page_config(page_title="Learning Chatbot")

st.title("📚 Personalized Learning Chatbot")

# Difficulty selector
level = st.selectbox(
    "Select your level",
    ["beginner", "intermediate", "advanced"]
)

# Chat history session state
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display previous messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# User input
if prompt := st.chat_input("Ask something..."):

    # Store user message
    st.session_state.messages.append(
        {"role": "user", "content": prompt}
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    # Call backend
    try:
        response = requests.post(
            BACKEND_URL,
            json={
                "query": prompt,
                "level": level
            }
        )

        bot_reply = response.json()["response"]

    except Exception as e:
        bot_reply = f"Error connecting to backend: {e}"

    # Store bot reply
    st.session_state.messages.append(
        {"role": "assistant", "content": bot_reply}
    )

    with st.chat_message("assistant"):
        st.markdown(bot_reply)