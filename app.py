import streamlit as st
import pandas as pd
import os
import time
from datetime import datetime
from chatbot import AdaptiveChatbot

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Mentor · AI Tutor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS for Premium Look ────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=DM+Sans:wght@300;400;500;600&display=swap');

/* Base styling */
html, body, [data-testid="stAppViewContainer"] {
    background: radial-gradient(circle at top left, #1e1b4b, #0f172a);
    color: #f8fafc;
    font-family: 'DM Sans', sans-serif;
}

[data-testid="stSidebar"] {
    background-color: rgba(15, 23, 42, 0.95) !important;
    border-right: 1px solid rgba(255,255,255,0.1);
    backdrop-filter: blur(10px);
}

/* Typography */
h1, h2, h3 {
    font-family: 'DM Serif Display', serif;
    font-weight: 400;
    letter-spacing: -0.02em;
}

/* Sidebar Chat History */
.history-item {
    padding: 12px 16px;
    border-radius: 12px;
    margin-bottom: 8px;
    cursor: pointer;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    font-size: 0.85rem;
    color: #94a3b8;
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.05);
}
.history-item:hover {
    background: rgba(99, 102, 241, 0.1);
    color: #f8fafc;
    border-color: rgba(99, 102, 241, 0.3);
    transform: translateX(4px);
}

/* Auth Cards */
.auth-container {
    max-width: 420px;
    margin: 80px auto;
    background: rgba(30, 41, 59, 0.7);
    padding: 48px;
    border-radius: 24px;
    border: 1px solid rgba(255,255,255,0.1);
    backdrop-filter: blur(20px);
    box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
}

/* Chat Bubbles */
.chat-message {
    padding: 24px;
    border-radius: 20px;
    margin-bottom: 16px;
    display: flex;
    gap: 24px;
    transition: all 0.3s ease;
}
.chat-message.ai { 
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.05);
}
.chat-message.user {
    background: transparent;
}
.message-content { 
    flex: 1; 
    font-size: 1.05rem; 
    line-height: 1.7;
    color: #e2e8f0;
}
.message-icon {
    width: 40px; height: 40px;
    border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
    font-weight: 600;
}
.ai .message-icon { 
    background: linear-gradient(135deg, #6366f1, #a855f7);
    color: white; 
    box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3);
}
.user .message-icon { 
    background: #334155; 
    color: #94a3b8; 
}

/* Form Elements */
.stButton button {
    width: 100%;
    border-radius: 12px !important;
    padding: 12px !important;
    font-weight: 600 !important;
    background: linear-gradient(135deg, #6366f1, #4f46e5) !important;
    border: none !important;
    transition: all 0.3s ease !important;
}
.stButton button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 20px rgba(99, 102, 241, 0.4) !important;
}

/* Hide decoration */
#MainMenu, footer, header { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Data Management ───────────────────────────────────────────────────────────
def load_users():
    if not os.path.exists("users.csv"):
        return pd.DataFrame(columns=["username", "password"])
    return pd.read_csv("users.csv")

def save_user(username, password):
    df = load_users()
    if username in df['username'].values:
        return False
    new_user = pd.DataFrame([[username, password]], columns=["username", "password"])
    pd.concat([df, new_user]).to_csv("users.csv", index=False)
    return True

def save_chat(username, subject, role, content):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_chat = pd.DataFrame([[username, timestamp, subject, content, role]], 
                          columns=["username", "timestamp", "subject", "message", "role"])
    if os.path.exists("history.csv"):
        new_chat.to_csv("history.csv", mode='a', header=False, index=False)
    else:
        new_chat.to_csv("history.csv", index=False)

def load_history(username):
    if not os.path.exists("history.csv"):
        return []
    df = pd.read_csv("history.csv")
    return df[df['username'] == username].to_dict('records')

# ── Session State ─────────────────────────────────────────────────────────────
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'user' not in st.session_state:
    st.session_state.user = None
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'chatbot' not in st.session_state:
    st.session_state.chatbot = None

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("<h2 style='color:#6366f1; font-size:1.8rem;'>Mentor AI</h2>", unsafe_allow_html=True)
    st.markdown("<p style='color:#64748b; font-size:0.8rem; margin-bottom:2rem;'>VOTRE TUTEUR PERSONNEL</p>", unsafe_allow_html=True)
    
    if st.session_state.logged_in:
        st.markdown(f"Salut, **{st.session_state.user}**")
        if st.button("Se déconnecter"):
            st.session_state.logged_in = False
            st.session_state.user = None
            st.rerun()
            
        st.divider()
        st.markdown("### Historique")
        history = load_history(st.session_state.user)
        if not history:
            st.info("Aucun historique pour le moment.")
        else:
            # Group by subject or just show last items
            past_subjects = list(set([h['subject'] for h in history]))
            for sub in past_subjects:
                with st.expander(f"Session {sub}"):
                    sub_hist = [h for h in history if h['subject'] == sub]
                    for msg in sub_hist[-5:]:
                        # Truncate message
                        txt = msg['message'][:30] + "..." if len(msg['message']) > 30 else msg['message']
                        st.markdown(f"<div class='history-item'>{txt}</div>", unsafe_allow_html=True)
    else:
        st.info("Connectez-vous pour voir votre historique.")

# ── Main Content ──────────────────────────────────────────────────────────────
if not st.session_state.logged_in:
    tab1, tab2 = st.tabs(["Connexion", "Inscription"])
    
    with tab1:
        st.markdown("<div class='auth-container'>", unsafe_allow_html=True)
        login_user = st.text_input("Nom d'utilisateur", key="l_user")
        login_pass = st.text_input("Mot de passe", type="password", key="l_pass")
        if st.button("Se connecter"):
            users = load_users()
            if not users[(users['username'] == login_user) & (users['password'] == login_pass)].empty:
                st.session_state.logged_in = True
                st.session_state.user = login_user
                st.success("Connexion réussie !")
                time.sleep(0.5)
                st.rerun()
            else:
                st.error("Identifiants incorrects.")
        st.markdown("</div>", unsafe_allow_html=True)
        
    with tab2:
        st.markdown("<div class='auth-container'>", unsafe_allow_html=True)
        reg_user = st.text_input("Nouveau pseudo", key="r_user")
        reg_pass = st.text_input("Mot de passe", type="password", key="r_pass")
        if st.button("S'inscrire"):
            if save_user(reg_user, reg_pass):
                st.success("Compte créé ! Veuillez maintenant vous connecter.")
                # We don't rerun immediately to let them see the success message
            else:
                st.error("Utilisateur déjà existant.")
        st.markdown("</div>", unsafe_allow_html=True)

else:
    # ── Learning Session ──
    if st.session_state.chatbot is None:
        st.markdown("### Nouvelle Session d'Apprentissage")
        col1, col2 = st.columns(2)
        with col1:
            subject = st.selectbox("Matière", ["Mathématiques", "Physique", "Chimie"])
        with col2:
            level = st.selectbox("Niveau initial", ["Débutant", "Intermédiaire", "Avancé"])
            
        if st.button("Initier la Session", use_container_width=True):
            level_map = {"Débutant": "beginner", "Intermédiaire": "intermediate", "Avancé": "advanced"}
            st.session_state.chatbot = AdaptiveChatbot(subject, level_map[level])
            welcome = st.session_state.chatbot.get_welcome_message()
            st.session_state.messages = [{"role": "assistant", "content": welcome}]
            save_chat(st.session_state.user, subject, "assistant", welcome)
            st.rerun()
    else:
        # Chat Interface
        st.markdown(f"### {st.session_state.chatbot.subject}")
        
        # Display messages
        for msg in st.session_state.messages:
            cl = "ai" if msg["role"] == "assistant" else "user"
            icon = "A" if msg["role"] == "assistant" else "U"
            st.markdown(f"""
                <div class="chat-message {cl}">
                    <div class="message-icon">{icon}</div>
                    <div class="message-content">{msg['content']}</div>
                </div>
            """, unsafe_allow_html=True)
            
        # Input
        if prompt := st.chat_input("Répondez ici..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            save_chat(st.session_state.user, st.session_state.chatbot.subject, "user", prompt)
            
            with st.spinner("Analyse du tuteur..."):
                response, _ = st.session_state.chatbot.respond(prompt, st.session_state.messages[:-1])
                st.session_state.messages.append({"role": "assistant", "content": response})
                save_chat(st.session_state.user, st.session_state.chatbot.subject, "assistant", response)
            st.rerun()

        if st.button("Terminer la session", type="secondary"):
            st.session_state.chatbot = None
            st.session_state.messages = []
            st.rerun()
