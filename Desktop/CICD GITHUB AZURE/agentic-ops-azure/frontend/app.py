import os

import requests
import streamlit as st


API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(
    page_title="AgenticOps | Andina Distribución",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :html, body, [class*="css"]  {
        font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }
    .stApp {
        background:
            radial-gradient(circle at 82% 8%, rgba(37, 99, 235, 0.12), transparent 28rem),
            radial-gradient(circle at 10% 95%, rgba(14, 165, 233, 0.09), transparent 24rem),
            linear-gradient(145deg, #f8fafc 0%, #f1f5fb 100%);
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(165deg, #111c35 0%, #0b1223 100%);
        border-right: 1px solid rgba(255, 255, 255, 0.06);
    }
    [data-testid="stSidebar"] * {
        color: #e5e7eb;
    }
    [data-testid="stSidebar"] .stButton > button {
        background: rgba(255, 255, 255, 0.08);
        border: 1px solid rgba(255, 255, 255, 0.12);
        color: #f8fafc;
        border-radius: 10px;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(255, 255, 255, 0.14);
        border-color: rgba(255, 255, 255, 0.22);
        color: #ffffff;
    }
    #MainMenu, footer, header { visibility: hidden; }
    .block-container {
        max-width: 1040px;
        padding-top: 2.5rem;
        padding-bottom: 7.5rem;
    }
    .brand {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 4px;
    }
    .brand-mark {
        width: 42px;
        height: 42px;
        border-radius: 12px;
        display: grid;
        place-items: center;
        color: white;
        font-size: 24px;
        background: linear-gradient(135deg, #2563eb, #0ea5e9);
        box-shadow: 0 8px 24px rgba(37, 99, 235, 0.22);
    }
    .brand-title {
        font-size: 20px;
        line-height: 1.1;
        font-weight: 750;
        color: #0f172a;
        letter-spacing: -0.02em;
    }
    .brand-subtitle {
        margin-top: 4px;
        color: #64748b;
        font-size: 13px;
    }
    .hero {
        margin: 24px 0 18px;
        padding: 28px 30px;
        border: 1px solid rgba(203, 213, 225, 0.72);
        border-radius: 20px;
        background:
            radial-gradient(circle at 100% 0%, rgba(56, 189, 248, 0.12), transparent 15rem),
            rgba(255, 255, 255, 0.88);
        box-shadow: 0 16px 40px rgba(15, 23, 42, 0.07);
    }
    .hero h1 {
        margin: 0;
        color: #0f172a;
        font-size: clamp(24px, 3vw, 30px);
        letter-spacing: -0.025em;
    }
    .hero p {
        margin: 7px 0 0;
        color: #64748b;
        font-size: 14px;
    }
    [data-testid="stChatMessage"] {
        border: 1px solid rgba(226, 232, 240, 0.9);
        background: rgba(255, 255, 255, 0.94);
        border-radius: 18px;
        padding: 17px 20px;
        margin-bottom: 10px;
        box-shadow: 0 8px 22px rgba(15, 23, 42, 0.035);
        transition: border-color 160ms ease, box-shadow 160ms ease;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
        background: #eff6ff;
        border-color: #dbeafe;
    }
    [data-testid="stChatInput"] {
        border: 1px solid #d5deeb;
        border-radius: 18px;
        background: rgba(255, 255, 255, 0.96);
        box-shadow: 0 14px 36px rgba(15, 23, 42, 0.12);
    }
    [data-testid="stChatInput"] textarea {
        font-size: 15px;
    }
    .status-row {
        display: flex;
        align-items: center;
        gap: 8px;
        margin: 18px 0 8px;
        color: #94a3b8;
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        font-weight: 700;
    }
    .status-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #22c55e;
        box-shadow: 0 0 0 4px rgba(34, 197, 94, 0.12);
    }
    .status-dot.offline {
        background: #ef4444;
        box-shadow: 0 0 0 4px rgba(239, 68, 68, 0.12);
    }
    .suggestion-title {
        color: #475569;
        font-size: 13px;
        font-weight: 700;
        margin: 14px 0 8px;
    }
    .sidebar-section {
        margin-top: 18px;
        color: #94a3b8;
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.09em;
        font-weight: 700;
    }
    .sidebar-url {
        color: #cbd5e1;
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 11px;
        word-break: break-all;
        margin: 7px 0 14px;
    }
    section.main .stButton > button {
        min-height: 52px;
        border: 1px solid #dbe5f1;
        border-radius: 14px;
        background: rgba(255, 255, 255, 0.88);
        color: #1e293b;
        font-weight: 650;
        box-shadow: 0 6px 18px rgba(15, 23, 42, 0.04);
        transition: transform 160ms ease, border-color 160ms ease, box-shadow 160ms ease;
    }
    section.main .stButton > button:hover {
        transform: translateY(-2px);
        border-color: #93c5fd;
        color: #1d4ed8;
        box-shadow: 0 10px 24px rgba(37, 99, 235, 0.10);
    }
    .cat-float {
        position: fixed;
        z-index: 0;
        right: 22px;
        pointer-events: none;
        user-select: none;
        font-size: 29px;
        line-height: 1;
        filter: drop-shadow(0 8px 10px rgba(15, 23, 42, 0.16));
        animation: cat-drift 5s ease-in-out infinite;
    }
    .cat-float.one { top: 20%; }
    .cat-float.two { top: 47%; right: 54px; animation-delay: -1.7s; font-size: 25px; }
    .cat-float.three { top: 73%; animation-delay: -3.2s; font-size: 27px; }
    .pet-hug {
        position: fixed;
        z-index: 0;
        right: 30px;
        bottom: 24px;
        display: flex;
        align-items: flex-end;
        padding: 8px 15px 7px 10px;
        border: 1px solid rgba(203, 213, 225, 0.75);
        border-radius: 999px;
        background: rgba(255, 255, 255, 0.82);
        box-shadow: 0 10px 24px rgba(15, 23, 42, 0.10);
        pointer-events: none;
        user-select: none;
        animation: cat-drift 5.5s ease-in-out infinite;
    }
    .pet-hug .dog { font-size: 43px; line-height: 1; }
    .pet-hug .cat { margin-left: -13px; font-size: 34px; line-height: 1; }
    .pet-hug .heart {
        position: absolute;
        top: -10px;
        right: 19px;
        font-size: 19px;
    }
    @keyframes cat-drift {
        0%, 100% { transform: translate3d(0, 0, 0) rotate(-5deg); }
        50% { transform: translate3d(-9px, -15px, 0) rotate(6deg); }
    }
    @media (max-width: 980px) {
        .cat-float, .pet-hug { display: none; }
    }
    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            scroll-behavior: auto !important;
            transition-duration: 0.01ms !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="cat-float one" aria-hidden="true">🐈</div>
    <div class="cat-float two" aria-hidden="true">🐈‍⬛</div>
    <div class="cat-float three" aria-hidden="true">🐈</div>
    <div class="pet-hug" aria-hidden="true">
        <span class="dog">🐶</span><span class="cat">🐱</span><span class="heart">💞</span>
    </div>
    """,
    unsafe_allow_html=True,
)


def check_backend():
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        response.raise_for_status()
        data = response.json()
        return True, data
    except requests.RequestException:
        return False, None


def ask_question(question):
    st.session_state.pending_question = question


with st.sidebar:
    st.markdown(
        """
        <div class="brand-mark" style="width:38px;height:38px;font-size:20px;">◈</div>
        <div style="font-weight:750;font-size:18px;margin-top:10px;">AgenticOps</div>
        <div style="color:#94a3b8;font-size:13px;margin-top:3px;">Andina Distribución</div>
        """,
        unsafe_allow_html=True,
    )

    online, health = check_backend()
    dot_class = "" if online else " offline"
    status_text = "Backend operativo" if online else "Backend desconectado"
    st.markdown(
        f'<div class="status-row"><span class="status-dot{dot_class}"></span>{status_text}</div>',
        unsafe_allow_html=True,
    )

    if health:
        version = health.get("version", "local")
        provider = health.get("provider", "desconocido")
        st.caption(f"Versión {version} · {provider}")

    st.markdown('<div class="sidebar-section">Conexión</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sidebar-url">{API_URL}</div>', unsafe_allow_html=True)

    if st.button("Nueva conversación", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_question = None
        st.rerun()

    st.markdown('<div class="sidebar-section">Información</div>', unsafe_allow_html=True)
    st.caption("Asistente para consultas operativas de pedidos, stock y políticas.")
    st.page_link("pages/1_LLMOps.py", label="Dashboard LLMOps")
    st.page_link("pages/2_Evaluacion.py", label="Evaluación de calidad")


if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None

st.markdown(
    """
    <div class="brand">
        <div class="brand-mark">◈</div>
        <div>
            <div class="brand-title">Asistente operativo</div>
            <div class="brand-subtitle">Andina Distribución · Operaciones</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not st.session_state.messages:
    st.markdown(
        """
        <div class="hero">
            <h1>Tu operación, más simple</h1>
            <p>Consulta pedidos, stock y procedimientos internos desde un solo lugar.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="suggestion-title">Consultas frecuentes</div>', unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("📦 Estado de un pedido", use_container_width=True):
            ask_question("¿Dónde está el pedido PED-1001?")
            st.rerun()
    with c2:
        if st.button("📊 Stock disponible", use_container_width=True):
            ask_question("¿Qué stock disponible hay para el producto SKU-101?")
            st.rerun()
    with c3:
        if st.button("↩️ Política de devolución", use_container_width=True):
            ask_question("¿Cuál es la política de devoluciones?")
            st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"], avatar="🧑" if message["role"] == "user" else "🤖"):
        st.markdown(message["content"])

question = st.chat_input("Escribe tu consulta operativa...")
if question:
    st.session_state.pending_question = question

pending_question = st.session_state.pending_question
if pending_question:
    st.session_state.pending_question = None
    st.session_state.messages.append({"role": "user", "content": pending_question})

    with st.chat_message("user", avatar="🧑"):
        st.markdown(pending_question)

    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("Analizando tu consulta..."):
            try:
                response = requests.post(
                    f"{API_URL}/chat",
                    json={"question": pending_question},
                    timeout=90,
                )
                response.raise_for_status()
                data = response.json()

                if data.get("blocked"):
                    answer = data.get("answer") or "Tu pregunta fue bloqueada por seguridad."
                else:
                    answer = data.get("answer") or "El backend respondió, pero no entregó el campo 'answer'."
            except requests.exceptions.ConnectionError:
                answer = "No pude conectar con el backend. Comprueba que FastAPI esté ejecutándose."
            except requests.exceptions.Timeout:
                answer = "La consulta tardó demasiado. Inténtalo nuevamente en unos segundos."
            except requests.exceptions.HTTPError as exc:
                status_code = exc.response.status_code if exc.response is not None else "desconocido"
                answer = f"El backend respondió con el error HTTP {status_code}. Revisa la terminal de FastAPI."
            except requests.exceptions.JSONDecodeError:
                answer = "El backend no devolvió una respuesta JSON válida."
            except ValueError:
                answer = "No fue posible procesar la respuesta del backend."

        st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})