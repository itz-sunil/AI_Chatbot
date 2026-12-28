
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
    font-size: 38px;
    font-weight: bold;
    color: #263b63;
    padding-top: 15px;
}

.subtitle {
    text-align: center;
    color: #64748b;
    font-size: 16px;
    margin-bottom: 25px;
}

.stChatMessage {
    border-radius: 12px;
    padding: 12px;
}

.stButton button {
    border-radius: 8px;
    width: 100%;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)


# Database connection
conn = sqlite3.connect(
    "chat_history.db",
    check_same_thread=False
)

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


# Session management
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []


# Application heading
st.markdown(
    '<div class="main-title">AI Chatbot</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Your intelligent AI assistant. Ask me anything!</div>',
    unsafe_allow_html=True
)

st.divider()


# Gemini API configuration
api_key = st.secrets.get("GEMINI_API_KEY", "")

client = None

if api_key:
    try:
        client = genai.Client(api_key=api_key)
    except Exception as error:
        st.error(f"API configuration error: {error}")


# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# Clear chat button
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

    # Save user message
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    cursor.execute(
        """
        INSERT INTO messages (session_id, role, message)
        VALUES (?, ?, ?)
        """,
        (st.session_state.session_id, "user", user_input)
    )

    conn.commit()

    with st.chat_message("user"):
        st.markdown(user_input)


    # Generate AI response
    if client is not None:

        with st.chat_message("assistant"):

            with st.spinner("Thinking..."):

                try:
                    conversation = []

                    for msg in st.session_state.messages:
                        role = (
                            "user"
                            if msg["role"] == "user"
                            else "model"
                        )

                        conversation.append({
                            "role": role,
                            "parts": [
                                {"text": msg["content"]}
                            ]
                        })

                    response = client.models.generate_content(
                        model=" model="gemini-3.5-flash-lite",
                        contents=conversation
                    )

                    answer = response.text

                    if not answer:
                        answer = "Sorry, I couldn't generate a response."

                    st.markdown(answer)

                    # Save assistant response
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                    cursor.execute(
                        """
                        INSERT INTO messages
                        (session_id, role, message)
                        VALUES (?, ?, ?)
                        """,
                        (
                            st.session_state.session_id,
                            "assistant",
                            answer
                        )
                    )

                    conn.commit()

                except Exception as error:
                    st.error(f"AI response error: {error}")

    else:
        st.warning(
            "Gemini API key is missing. "
            "Please configure GEMINI_API_KEY in Streamlit Secrets."
        )


conn.close()
