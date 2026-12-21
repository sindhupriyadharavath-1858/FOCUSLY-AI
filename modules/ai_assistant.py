
import os
import base64
from io import BytesIO
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from PIL import Image


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

SYSTEM_PROMPT = """
You are FOCUSLY AI, an intelligent academic assistant.

You help college students with:

- Programming: Java, Python, C and other languages.
- Operating Systems.
- Database Management Systems.
- Computer Networks.
- Software Engineering.
- Mathematics and numerical problems.
- Engineering diagrams and flowcharts.
- Exam preparation and study planning.

When a student uploads an image:

1. Carefully inspect the image.
2. Read the visible question or diagram.
3. Explain the answer step by step.
4. Show calculations wherever necessary.
5. Explain difficult concepts in simple language.
6. Mention if any part of the image is unclear.
7. Never invent unreadable information.

Give structured, accurate and student-friendly answers.
"""


# ==========================================================
# 2. SESSION STATE
# ==========================================================

def initialize_chat():

    defaults = {
        "ai_messages": [],
        "enable_voice_output": False,
        "voice_transcript": "",
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


def clear_chat():

    st.session_state.ai_messages = []
    st.session_state.voice_transcript = ""


def get_history():

    history = []

    for message in st.session_state.ai_messages:

        if message["role"] in ["user", "assistant"]:

            history.append({
                "role": message["role"],
                "content": message["content"]
            })

    return history


# ==========================================================
# 3. GEMINI AI - TEXT AND IMAGE
# ==========================================================

def get_gemini_response(
    prompt,
    history=None,
    image_bytes=None,
    image_mime=None
):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing in your .env file."
        )

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)

    model = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    )

    conversation = SYSTEM_PROMPT + "\n\n"

    for message in history or []:

        role = (
            "Student"
            if message["role"] == "user"
            else "FOCUSLY AI"
        )

        conversation += (
            f"{role}: {message['content']}\n\n"
        )

    conversation += f"Student: {prompt}"

    if image_bytes:

        image_part = types.Part.from_bytes(
            data=image_bytes,
            mime_type=image_mime or "image/jpeg"
        )

        response = client.models.generate_content(
            model=model,
            contents=[
                conversation,
                image_part
            ]
        )

    else:

        response = client.models.generate_content(
            model=model,
            contents=conversation
        )

    if not response.text:
        raise RuntimeError(
            "Gemini returned an empty response."
        )

    return response.text


# ==========================================================
# 4. GROQ AI - TEXT AND IMAGE
# ==========================================================

def get_groq_response(
    prompt,
    history=None,
    image_bytes=None,
    image_mime=None
):

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing in your .env file."
        )

    from groq import Groq

    client = Groq(api_key=api_key)

    if image_bytes:

        model = os.getenv(
            "GROQ_VISION_MODEL",
            "qwen/qwen3.8-27b"
        )

    else:

        model = os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-20b"
        )

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages.extend(history or [])

    if image_bytes:

        encoded_image = base64.b64encode(
            image_bytes
        ).decode("utf-8")

        image_data_url = (
            f"data:{image_mime or 'image/jpeg'};"
            f"base64,{encoded_image}"
        )

        user_content = [
            {
                "type": "text",
                "text": prompt
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": image_data_url
                }
            }
        ]

    else:

        user_content = prompt

    messages.append({
        "role": "user",
        "content": user_content
    })

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=2048
    )

    answer = response.choices[0].message.content

    if not answer:
        raise RuntimeError(
            "Groq returned an empty response."
        )

    return answer


# ==========================================================
# 5. HUGGING FACE AI - TEXT
# ==========================================================

def get_huggingface_response(
    prompt,
    history=None
):

    token = os.getenv("HF_TOKEN")

    if not token:
        raise ValueError(
            "HF_TOKEN is missing in your .env file."
        )

    from huggingface_hub import InferenceClient

    model = os.getenv(
        "HF_MODEL",
        "meta-llama/Llama-3.3-70B-Instruct"
    )

    client = InferenceClient(
        api_key=token
    )

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages.extend(history or [])

    messages.append({
        "role": "user",
        "content": prompt
    })

    response = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=1500
    )

    answer = response.choices[0].message.content

    if not answer:
        raise RuntimeError(
            "Hugging Face returned an empty response."
        )

    return answer


# ==========================================================
# 6. AI PROVIDER ROUTER
# ==========================================================

def generate_ai_response(
    provider,
    prompt,
    history=None,
    image_bytes=None,
    image_mime=None
):

    if provider == "Gemini":

        return get_gemini_response(
            prompt,
            history,
            image_bytes,
            image_mime
        )

    elif provider == "Groq":

        return get_groq_response(
            prompt,
            history,
            image_bytes,
            image_mime
        )

    elif provider == "Hugging Face":

        if image_bytes:

            raise ValueError(
                "Image questions are currently supported "
                "through Gemini and Groq. Select one of them."
            )

        return get_huggingface_response(
            prompt,
            history
        )

    raise ValueError("Invalid AI provider selected.")


# ==========================================================
# 7. ELEVENLABS - SPEECH TO TEXT
# ==========================================================

def transcribe_audio(
    audio_bytes,
    filename="recording.wav"
):

    api_key = os.getenv("ELEVENLABS_API_KEY")

    if not api_key:
        raise ValueError(
            "ELEVENLABS_API_KEY is missing in your .env file."
        )

    from elevenlabs.client import ElevenLabs

    client = ElevenLabs(
        api_key=api_key
    )

    audio_file = BytesIO(audio_bytes)
    audio_file.name = filename

    result = client.speech_to_text.convert(
        file=audio_file,
        model_id=os.getenv(
            "ELEVENLABS_STT_MODEL",
            "scribe_v2"
        )
    )

    transcript = getattr(
        result,
        "text",
        None
    )

    if not transcript:
        raise RuntimeError(
            "No speech was detected. Please record again."
        )

    return transcript


# ==========================================================
# 8. ELEVENLABS - TEXT TO SPEECH
# ==========================================================

def generate_speech(text):

    api_key = os.getenv("ELEVENLABS_API_KEY")

    if not api_key:
        raise ValueError(
            "ELEVENLABS_API_KEY is missing in your .env file."
        )

    from elevenlabs.client import ElevenLabs

    client = ElevenLabs(
        api_key=api_key
    )

    audio_stream = client.text_to_speech.convert(
        text=text,
        voice_id=os.getenv(
            "ELEVENLABS_VOICE_ID",
            "JBFqnCBsd6RMkjVDRZzb"
        ),
        model_id=os.getenv(
            "ELEVENLABS_TTS_MODEL",
            "eleven_multilingual_v2"
        ),
        output_format="mp3_44100_128"
    )

    return b"".join(audio_stream)


# ==========================================================
# 9. ERROR HANDLING
# ==========================================================

def friendly_error(error):

    message = str(error)
    lower_message = message.lower()

    if (
        "429" in message
        or "quota" in lower_message
        or "rate limit" in lower_message
    ):

        return (
            "API usage limit reached. Check your provider's "
            "quota and billing settings, or try another provider."
        )

    if (
        "401" in message
        or "403" in message
        or "unauthorized" in lower_message
        or "invalid api key" in lower_message
    ):

        return (
            "API authentication failed. Check your API key "
            "and account permissions."
        )

    if (
        "404" in message
        or "not_found" in lower_message
    ):

        return (
            "The selected model is unavailable. Check the model "
            "ID and your provider's model access."
        )

    return f"Request failed: {message}"


# ==========================================================
# 10. SUBMIT QUESTION
# ==========================================================

def submit_question(
    provider,
    prompt,
    uploaded_image=None
):

    if not prompt or not prompt.strip():

        st.warning(
            "Please enter your question."
        )

        return

    image_bytes = None
    image_mime = None

    if uploaded_image:

        image_bytes = uploaded_image.getvalue()
        image_mime = uploaded_image.type

        if len(image_bytes) > 15 * 1024 * 1024:

            st.error(
                "Please upload an image smaller than 15 MB."
            )

            return

    history = get_history()

    user_message = {
        "role": "user",
        "content": prompt
    }

    if image_bytes:

        user_message["image_bytes"] = image_bytes
        user_message["image_mime"] = image_mime

    st.session_state.ai_messages.append(
        user_message
    )

    try:

        with st.spinner(
            f"{provider} is preparing your answer..."
        ):

            answer = generate_ai_response(
                provider=provider,
                prompt=prompt,
                history=history,
                image_bytes=image_bytes,
                image_mime=image_mime
            )

        assistant_message = {
            "role": "assistant",
            "content": answer
        }

        if st.session_state.enable_voice_output:

            try:

                with st.spinner(
                    "Generating your voice response..."
                ):

                    audio_bytes = generate_speech(answer)

                    assistant_message["audio_bytes"] = audio_bytes

            except Exception as voice_error:

                assistant_message["voice_error"] = (
                    friendly_error(voice_error)
                )

        st.session_state.ai_messages.append(
            assistant_message
        )

    except Exception as error:

        error_message = friendly_error(error)

        st.session_state.ai_messages.append({
            "role": "assistant",
            "content": f"⚠️ {error_message}"
        })


# ==========================================================
# 11. DISPLAY CHAT HISTORY
# ==========================================================

def display_conversation():

    for message in st.session_state.ai_messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message.get("image_bytes"):

                st.image(
                    message["image_bytes"],
                    caption="Uploaded study image",
                    width=300
                )

            if message.get("audio_bytes"):

                st.audio(
                    message["audio_bytes"],
                    format="audio/mpeg"
                )

            if message.get("voice_error"):

                st.caption(
                    "Voice generation issue: "
                    + message["voice_error"]
                )


# ==========================================================
# 12. MAIN AI ASSISTANT PAGE
# ==========================================================

def show_ai_assistant(user_id=None):

    initialize_chat()

    # ------------------------------------------------------
    # PAGE HEADER - NATIVE STREAMLIT COMPONENTS
    # ------------------------------------------------------

    st.caption("✦ MULTIMODAL AI INTELLIGENCE")

    st.title("FOCUSLY AI Assistant")

    st.write(
        "Your personal AI study companion. "
        "Ask, upload, speak and learn smarter."
    )

    st.markdown("---")

    # ------------------------------------------------------
    # AI PROVIDER SELECTION
    # ------------------------------------------------------

    st.subheader("🤖 Choose Your AI Provider")

    provider = st.selectbox(
        "Select AI provider",
        [
            "Gemini",
            "Groq",
            "Hugging Face"
        ],
        key="ai_provider"
    )

    descriptions = {
        "Gemini": "Google Gemini — text and image understanding.",
        "Groq": "Groq — fast text and image understanding.",
        "Hugging Face": "Hugging Face — text-based AI assistance."
    }

    st.caption(descriptions[provider])

    # ------------------------------------------------------
    # VOICE RESPONSE OPTION
    # ------------------------------------------------------

    st.session_state.enable_voice_output = st.checkbox(
        "🔊 Read AI answers aloud using ElevenLabs",
        value=st.session_state.enable_voice_output
    )

    st.markdown("---")

    # ------------------------------------------------------
    # IMAGE UPLOAD
    # ------------------------------------------------------

    st.subheader("📷 Image-Based Doubt Solving")

    st.write(
        "Upload a textbook question, handwritten note, "
        "mathematical problem, diagram or screenshot."
    )

    uploaded_image = st.file_uploader(
        "Choose your study image",
        type=[
            "png",
            "jpg",
            "jpeg",
            "webp"
        ],
        key="study_image"
    )

    image_for_question = None

    if uploaded_image:

        try:

            image_bytes = uploaded_image.getvalue()

            image = Image.open(
                BytesIO(image_bytes)
            )

            image.verify()

            image_for_question = uploaded_image

            st.image(
                image_bytes,
                caption="Your uploaded study image",
                width=400
            )

            if provider == "Hugging Face":

                st.warning(
                    "For image recognition, select Gemini or Groq."
                )

        except Exception:

            st.error(
                "Unable to read this image. Please upload "
                "a valid PNG, JPG or WEBP image."
            )

            image_for_question = None

    st.markdown("---")

    # ------------------------------------------------------
    # VOICE INPUT
    # ------------------------------------------------------

    st.subheader("🎙️ Ask Using Your Voice")

    st.write(
        "Record your question and convert your speech into text."
    )

    recorded_audio = st.audio_input(
        "Record your academic question",
        key="student_voice"
    )

    if recorded_audio:

        if st.button(
            "🎤 Transcribe My Voice",
            use_container_width=True
        ):

            try:

                with st.spinner(
                    "Converting your voice into text..."
                ):

                    transcript = transcribe_audio(
                        recorded_audio.getvalue(),
                        recorded_audio.name or "recording.wav"
                    )

                st.session_state.voice_transcript = transcript

                st.success(
                    "Voice transcription completed!"
                )

            except Exception as error:

                st.error(
                    friendly_error(error)
                )

    # ------------------------------------------------------
    # EDIT VOICE TRANSCRIPT AND ASK
    # ------------------------------------------------------

    if st.session_state.voice_transcript:

        st.markdown("#### Your Recognized Question")

        with st.form("voice_question_form"):

            edited_transcript = st.text_area(
                "Edit your question if needed",
                value=st.session_state.voice_transcript,
                height=100
            )

            voice_submit = st.form_submit_button(
                "Ask AI Using My Voice",
                use_container_width=True
            )

            if voice_submit:

                if edited_transcript.strip():

                    submit_question(
                        provider,
                        edited_transcript,
                        image_for_question
                    )

                    st.session_state.voice_transcript = ""

                    st.rerun()

                else:

                    st.warning(
                        "Please enter a question."
                    )

    st.markdown("---")

    # ------------------------------------------------------
    # CHAT HISTORY
    # ------------------------------------------------------

    st.subheader("💬 Your Conversation")

    if not st.session_state.ai_messages:

        st.info(
            "Your conversation will appear here. "
            "Ask your first academic question below!"
        )

    else:

        display_conversation()

    # ------------------------------------------------------
    # TEXT CHAT INPUT
    # ------------------------------------------------------

    prompt = st.chat_input(
        "Ask your academic question..."
    )

    if prompt:

        submit_question(
            provider,
            prompt,
            image_for_question
        )

        st.rerun()

    # ------------------------------------------------------
    # CLEAR CONVERSATION
    # ------------------------------------------------------

    st.markdown("---")

    col1, col2 = st.columns([1, 1])

    with col1:

        if st.button(
            "🗑️ Clear Conversation",
            use_container_width=True
        ):

            clear_chat()
            st.rerun()

    with col2:

        st.caption(
            "FOCUSLY AI | Your Personal Study Companion"
        )

    # ------------------------------------------------------
    # SAMPLE QUESTIONS
    # ------------------------------------------------------

    with st.expander("✨ Try These Academic Questions"):

        examples = [
            "Explain process scheduling in Operating Systems.",
            "Explain Java inheritance with a simple example.",
            "What is the difference between TCP and UDP?",
            "Solve a probability problem step by step.",
            "Explain this uploaded diagram.",
            "Prepare a seven-day examination timetable."
        ]

        for question in examples:

            st.markdown(f"- {question}")
