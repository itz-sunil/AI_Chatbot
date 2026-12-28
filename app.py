
import streamlit as st
import sqlite3
import uuid
from google import genai

# Page configuration
st.set_page_config(
    page_title="AI Chatbot",
    page_icon="🤖",
    layout="centered"
)

# Custom CSS
st.markdown("""
<style>
.stApp {
    background-color: #f4f7fb;
}
.main-title {
    text-align: center;
    color: #263b63;
    font-size: 38px;
    font-weight: bold;
}
.subtitle {
    text-align: center;
    color: #64748b;
    margin-bottom: 25px;
}
.stChatMessage {
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

# Database setup
conn = sqlite3.connect("chat_history.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    role TEXT,
    message TEXT
)
""")
conn.commit()

# Session setup
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

# Header
st.markdown('<div class="main-title">AI Chatbot</div>',
            unsafe_allow_html=True)
st.markdown(
    '<div class="subtitle">Ask anything and get AI-powered answers.</div>',
    unsafe_allow_html=True
)

# API client
try:
    client = genai.Client(
        api_key=st.secrets["GEMINI_API_KEY"]
    )
except Exception:
    client = None

# Display previous messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Clear chat
if st.button("Clear Chat"):
    st.session_state.messages = []
    cursor.execute(
        "DELETE FROM messages WHERE session_id = ?",
        (st.session_state.session_id,)
    )
    conn.commit()
    st.rerun()

# Chat input
user_input = st.chat_input("Type your message here...")

if user_input:
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    cursor.execute(
        "INSERT INTO messages (session_id, role, message) VALUES (?, ?, ?)",
        (st.session_state.session_id, "user", user_input)
    )
    conn.commit()

    with st.chat_message("user"):
        st.markdown(user_input)

    if client is None:
        st.error("Gemini API key is missing. Please configure it.")
    else:
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    conversation = ""
                    for msg in st.session_state.messages:
                        role = "User" if msg["role"] == "user" else "Assistant"
                        conversation += f"{role}: {msg['content']}\n"

                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=conversation
                    )

                    answer = response.text
                    st.markdown(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                    cursor.execute(
                        """INSERT INTO messages
                        (session_id, role, message)
                        VALUES (?, ?, ?)""",
                        (st.session_state.session_id,
                         "assistant", answer)
                    )
                    conn.commit()

                except Exception as e:
                    st.error(f"Something went wrong: {e}")

conn.close()
