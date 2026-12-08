"""
VoxMind | AI Voice Assistant
Built by Sundas Waqas

Start the FastAPI backend in Terminal 1:
    uvicorn app:app --reload

Start this Streamlit client in Terminal 2:
    streamlit run voice_chatbot.py

Open:
    http://localhost:8501

The client sends requests to FastAPI. The Groq API key stays in the
backend .env file; it does not belong in this client.
"""

import json
import os

import requests
import streamlit as st
from dotenv import load_dotenv


# STEP 1: Read the backend address from the client environment.
# No Groq API key is needed in this file.
load_dotenv()
API_URL_DEFAULT = os.getenv(
    "FASTAPI_URL",
    "http://127.0.0.1:8000",
).rstrip("/")


# STEP 2: Configure the Streamlit page.
st.set_page_config(
    page_title="VoxMind | AI Voice Assistant",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# STEP 3: A light, calm and easy-to-read interface.
# Palette: page #F4F7FB, cards #FFFFFF, text #1B2A41, accent #3454D1.
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Noto+Naskh+Arabic:wght@400;600&display=swap');

      /* ---------- Base ---------- */
      .stApp {
        background: #F4F7FB;
        color: #1B2A41;
      }
      .stApp, .stApp p, .stApp label, .stApp li, .stApp input,
      .stApp textarea, .stApp button, .stApp h1, .stApp h2, .stApp h3,
      [data-testid="stMetricValue"], [data-testid="stMetricLabel"] p {
        font-family: 'Plus Jakarta Sans', 'Noto Naskh Arabic', sans-serif;
      }
      .stApp p, .stApp li, .stApp label {
        font-size: 17px;
        line-height: 1.7;
        color: #1B2A41;
      }
      .stApp h2, .stApp h3 {
        color: #14213D;
        font-weight: 700;
      }
      [data-testid="stCaptionContainer"] p {
        font-size: 14.5px;
        color: #5B6B82;
      }

      /* ---------- Sidebar ---------- */
      [data-testid="stSidebar"] {
        background: #FFFFFF;
        border-right: 1px solid #DCE4EF;
      }

      /* ---------- Header card ---------- */
      .hero {
        border-radius: 20px;
        padding: 28px 32px;
        background: #3454D1;
        margin-bottom: 18px;
      }
      .hero h1 {
        color: #FFFFFF !important;
        font-size: 44px;
        font-weight: 800;
        margin: 0;
        padding: 0;
        line-height: 1.15;
      }
      .hero .byline {
        color: #DCE6FF;
        font-size: 13px;
        margin: 4px 0 12px;
      }
      .hero p {
        color: #FFFFFF !important;
        font-size: 17px;
        margin: 0;
      }

      /* ---------- Status cards ---------- */
      [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #DCE4EF;
        padding: 16px 18px;
        border-radius: 14px;
      }
      [data-testid="stMetricLabel"] p {
        font-size: 15px;
        color: #5B6B82;
      }
      [data-testid="stMetricValue"] {
        color: #14213D;
        font-size: 24px;
        font-weight: 700;
      }
      [data-testid="stMetricValue"] div {
        white-space: normal;
      }

      /* ---------- Buttons ---------- */
      div.stButton > button,
      [data-testid="stFormSubmitButton"] > button,
      [data-testid="stLinkButton"] a {
        border-radius: 12px;
        border: 1.5px solid #3454D1;
        background: #FFFFFF;
        color: #3454D1;
        font-weight: 600;
        font-size: 16px;
        padding: 0.65rem 1rem;
      }
      div.stButton > button:hover,
      [data-testid="stLinkButton"] a:hover {
        background: #E6ECFD;
        border-color: #2A44AD;
        color: #2A44AD;
      }
      button[kind="primary"],
      button[data-testid="stBaseButton-primary"],
      [data-testid="stFormSubmitButton"] > button {
        background: #3454D1;
        color: #FFFFFF;
      }
      button[kind="primary"]:hover,
      button[data-testid="stBaseButton-primary"]:hover,
      [data-testid="stFormSubmitButton"] > button:hover {
        background: #2A44AD;
        border-color: #2A44AD;
        color: #FFFFFF;
      }
      div.stButton > button:disabled,
      [data-testid="stFormSubmitButton"] > button:disabled {
        background: #E3E8F0;
        border-color: #E3E8F0;
        color: #7A8798;
      }

      /* ---------- Inputs ---------- */
      .stTextInput input {
        background: #FFFFFF;
        color: #1B2A41;
        border: 1.5px solid #C5D1E3;
        border-radius: 10px;
        font-size: 17px;
        padding: 0.6rem 0.8rem;
      }
      .stTextInput input:focus {
        border-color: #3454D1;
        box-shadow: 0 0 0 3px rgba(52, 84, 209, 0.18);
      }
      [data-baseweb="select"] > div {
        background: #FFFFFF;
        border: 1.5px solid #C5D1E3;
        border-radius: 10px;
        font-size: 16px;
      }

      /* ---------- Tabs ---------- */
      [data-testid="stTabs"] button p {
        font-size: 17px;
        font-weight: 600;
      }
      [data-testid="stTabs"] button[aria-selected="true"] p {
        color: #3454D1;
      }

      /* ---------- Chat bubbles ---------- */
      [data-testid="stChatMessage"] {
        background: #FFFFFF;
        border: 1px solid #DCE4EF;
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 10px;
      }

      /* ---------- Small footer credit ---------- */
      .credit {
        text-align: center;
        font-size: 13px;
        color: #5B6B82;
        padding: 6px 0 14px;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


# STEP 4: Create reusable functions to communicate with FastAPI.
def get_health(url: str):
    try:
        # A free hosting server can be asleep; waking it takes up to a minute.
        response = requests.get(f"{url}/health", timeout=60)
        response.raise_for_status()
        return response.json()
    except requests.RequestException:
        return None


def call_chat(url: str, message: str, history: list):
    response = requests.post(
        f"{url}/chat",
        json={"message": message, "history": history},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()


def call_voice(url: str, audio_bytes: bytes, language: str, history: list):
    response = requests.post(
        f"{url}/voice",
        files={"file": ("recording.wav", audio_bytes, "audio/wav")},
        data={
            "language": language,
            "history_json": json.dumps(history),
        },
        timeout=300,
    )
    response.raise_for_status()
    return response.json()


# STEP 5: Keep the conversation and latest result during Streamlit reruns.
if "conversation" not in st.session_state:
    st.session_state.conversation = []

if "last_result" not in st.session_state:
    st.session_state.last_result = {}


# STEP 6: Sidebar controls.
with st.sidebar:
    st.markdown("### ⚙️ Settings")

    api_url = st.text_input(
        "FastAPI server URL",
        value=API_URL_DEFAULT,
    ).strip().rstrip("/")

    language = st.selectbox(
        "Voice language",
        ["auto", "en", "ur"],
        format_func=lambda value: {
            "auto": "Auto detect",
            "en": "English",
            "ur": "Urdu",
        }[value],
    )

    st.caption(
        "Text and audio are sent to your FastAPI backend. "
        "The Groq key remains on the backend."
    )

    if st.button("Clear conversation", use_container_width=True):
        st.session_state.conversation = []
        st.session_state.last_result = {}
        st.rerun()


# STEP 7: Check whether the FastAPI server is available.
with st.spinner("Connecting to the server. If it was asleep, this can take up to a minute..."):
    health = get_health(api_url) if api_url else None


# STEP 8: Display the project heading and connection status.
st.markdown(
    """
    <div class="hero">
      <h1>VoxMind</h1>
      <div class="byline">Built by Sundas Waqas</div>
      <p>Ask by text or voice, in English or Urdu.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

metric_cols = st.columns(3)
metric_cols[0].metric(
    "Backend",
    "Connected" if health else "Offline",
)
metric_cols[1].metric(
    "Your questions",
    sum(item["role"] == "user" for item in st.session_state.conversation),
)
metric_cols[2].metric(
    "AI model",
    health.get("llm_model", "Not available") if health else "Not connected",
)

if not health:
    st.warning(
        "FastAPI is not connected. Start app.py in another terminal, "
        "then refresh this page."
    )
elif not health.get("llm_configured"):
    st.warning(
        "The FastAPI server is running, but GROQ_API_KEY is missing "
        "from the backend .env file."
    )


# STEP 9: Keep text chat and voice input easy to find.
tab_chat, tab_voice, tab_api = st.tabs(
    ["💬 Ask AI", "🎙️ Voice input", "🔎 API details"]
)


with tab_chat:
    st.subheader("Chat with VoxMind")
    st.caption("Type your question below and press Ask AI.")

    for turn in st.session_state.conversation:
        with st.chat_message(turn["role"]):
            st.markdown(turn["content"])

    with st.form("ask_ai_form", clear_on_submit=True):
        question = st.text_input(
            "Your message",
            placeholder="For example: Explain how FastAPI works.",
            max_chars=1500,
        )
        ask_clicked = st.form_submit_button(
            "✨ Ask AI",
            use_container_width=True,
            disabled=not bool(health and health.get("llm_configured")),
        )

    if ask_clicked:
        if not question.strip():
            st.warning("Please type a question first.")
        else:
            history = st.session_state.conversation[-6:]
            st.session_state.conversation.append(
                {"role": "user", "content": question.strip()}
            )

            try:
                with st.spinner("Sending your question to the AI..."):
                    result = call_chat(api_url, question.strip(), history)

                st.session_state.last_result = result
                st.session_state.conversation.append(
                    {"role": "assistant", "content": result["reply"]}
                )
                st.rerun()

            except requests.RequestException as error:
                st.error(f"Chat request failed: {error}")
                # Remove the unsent user turn if the API request failed.
                st.session_state.conversation.pop()


with tab_voice:
    st.subheader("Ask using your voice")
    st.write(
        "Press the microphone, speak your question, then press "
        "Send voice question."
    )

    audio_input = st.audio_input(
        "Record your question",
        sample_rate=16000,
    )

    if audio_input:
        st.audio(audio_input)

    voice_disabled = (
        audio_input is None
        or not health
        or not health.get("llm_configured")
    )

    if st.button(
        "🎙️ Send voice question",
        type="primary",
        use_container_width=True,
        disabled=voice_disabled,
    ):
        history = st.session_state.conversation[-6:]

        try:
            with st.spinner("Whisper is transcribing your audio; the AI is preparing a reply..."):
                result = call_voice(
                    api_url,
                    audio_input.getvalue(),
                    language,
                    history,
                )

            st.session_state.last_result = result
            st.session_state.conversation.append(
                {"role": "user", "content": result["transcript"]}
            )
            st.session_state.conversation.append(
                {"role": "assistant", "content": result["reply"]}
            )

            st.success("Your voice question was processed successfully.")
            st.rerun()

        except requests.RequestException as error:
            st.error(f"Voice request failed: {error}")

    latest = st.session_state.last_result

    if latest.get("transcript"):
        st.divider()
        st.markdown("**What the microphone captured**")
        st.info(latest["transcript"])

        st.markdown("**AI response**")
        st.success(latest.get("reply", ""))

        st.caption(
            f"Detected language: {latest.get('detected_language', 'N/A')} "
            f"| Processing time: {latest.get('elapsed_seconds', 'N/A')} seconds"
        )


with tab_api:
    st.subheader("FastAPI connection")
    st.caption("The backend exposes these three endpoints.")

    st.code(
        f"GET  {api_url}/health\n"
        f"POST {api_url}/chat\n"
        f"POST {api_url}/voice",
        language="http",
    )

    if api_url:
        st.link_button(
            "Open FastAPI documentation",
            f"{api_url}/docs",
            use_container_width=True,
        )

    if health:
        st.markdown("**Server health response**")
        st.json(health)

    if st.session_state.last_result:
        st.markdown("**Latest AI response data**")
        st.json(st.session_state.last_result)


st.divider()
st.markdown(
    '<div class="credit">VoxMind | FastAPI + Groq + Whisper | '
    "Built by Sundas Waqas</div>",
    unsafe_allow_html=True,
)
