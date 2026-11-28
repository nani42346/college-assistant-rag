"""CampusMind — College Assistant. Intro page + dashboard (Chat · Documents · Insights · Settings)."""

import hashlib
import html
import os
from collections import Counter
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import rag_engine as rag

BASE_DIR = Path(__file__).parent
DEFAULT_PDF = BASE_DIR / "College_Regulations_and_Student_Data.pdf"
load_dotenv(BASE_DIR / ".env")

# Every question here is answerable from the default regulations PDF.
SUGGESTED_QUESTIONS = [
    ("event_available", "What is the minimum attendance required?"),
    ("quiz", "What is the examination policy?"),
    ("school", "What are the credit requirements for a degree?"),
    ("person_alert", "Which students have attendance below 75%?"),
    ("confirmation_number", "Who is eligible to get a hall ticket?"),
    ("summarize", "Summarize the key regulations for students."),
]

st.set_page_config(page_title="CampusMind · College Assistant", page_icon="🎓",
                   layout="wide", initial_sidebar_state="expanded")

# ================================================================= STATE
ss = st.session_state
ss.setdefault("page", "intro")          # intro | chat | documents | insights | settings
ss.setdefault("messages", [])
ss.setdefault("pending", None)
ss.setdefault("uploads", {})            # name -> bytes (persist across pages)
ss.setdefault("use_default", DEFAULT_PDF.exists())
ss.setdefault("cfg", {"chunk_size": 500, "overlap": 50, "top_k": 4,
                      "model": rag.GEMINI_MODELS[0], "temperature": 0.2})
ss.setdefault("api_key_input", "")


THEME = dict(y0="#141414", y1="#262626", y2="#2b2b2b", y3="#404040", ink="#f5f5f4", muted="#a8a29e",
             card="#1d1d1d", tint1="#2a1414", tint2="#1d1d1d", accent="#f87171",
             side="linear-gradient(185deg,#0a0a0a 0%,#171717 55%,#3b0d0d 100%)")


def go(page):
    ss.page = page


def icon(name, cls=""):
    return f'<span class="material-symbols-rounded {cls}">{name}</span>'


# ================================================================= STYLES
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600;700;800;900&family=Lora:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,500,1,0');

:root{
  --o1:#dc2626; --o2:#b91c1c; --o3:#7f1d1d; --amber:#ef4444; --gold:#f87171; --accent:#f87171;
  --y0:#0b0b0c; --y1:#232327; --y2:#2c2c31; --y3:#3a3a41; --ink:#f4f4f5; --muted:#a1a1aa; --card:#17171a;
}
html, body, .stApp, .stMarkdown, button, input, textarea, label, p, li {font-family:'Lora',Georgia,serif !important;}
h1,h2,h3,h4,.hero h1,.sec-head h2,.logo,.dhead h2,.card .t,.cta h3,.empty h3,.stat .v,.strip .s b,.step b,.panel h4,[data-testid='stMetricValue']{font-family:'Playfair Display',Georgia,serif !important; letter-spacing:.01em;}
.material-symbols-rounded{font-family:'Material Symbols Rounded' !important; font-weight:normal; font-style:normal;
  line-height:1; letter-spacing:normal; text-transform:none; display:inline-block; white-space:nowrap;
  -webkit-font-feature-settings:'liga'; font-feature-settings:'liga'; vertical-align:middle;}
.stApp{background:
   radial-gradient(circle at 0% 0%, rgba(220,38,38,.20) 0%, transparent 35%),
   radial-gradient(circle at 100% 20%, rgba(239,68,68,.10) 0%, transparent 30%),
   radial-gradient(circle at 50% 100%, rgba(185,28,28,.14) 0%, transparent 40%), var(--y0);}
header[data-testid="stHeader"]{background:transparent;}
.block-container{padding-top:2.2rem; max-width:1200px;}
h1,h2,h3,h4{color:var(--ink);}

/* ---------- Buttons ---------- */
.stButton>button, .stDownloadButton>button{
  border-radius:14px !important; font-weight:600 !important; padding:.65rem 1.1rem !important;
  border:2px solid var(--y3) !important; background:var(--card) !important; color:var(--accent) !important;
  transition:all .25s ease !important; box-shadow:0 4px 12px rgba(220,38,38,.10);}
.stButton>button:hover, .stDownloadButton>button:hover{
  background:linear-gradient(135deg,var(--o1),var(--amber)) !important; color:#fff !important;
  border-color:transparent !important; transform:translateY(-3px) scale(1.02);
  box-shadow:0 14px 26px -10px rgba(185,28,28,.65) !important;}
.stButton>button[kind="primary"], [data-testid="stBaseButton-primary"]{
  background:linear-gradient(135deg,var(--o1),var(--o2)) !important; color:#fff !important; border-color:transparent !important;
  box-shadow:0 10px 24px -10px rgba(185,28,28,.8) !important;}
.stButton>button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover{
  background:linear-gradient(135deg,var(--o2),var(--o3)) !important;}

/* ---------- Intro: top nav ---------- */
.topnav{display:flex; align-items:center; gap:.7rem; margin-bottom:1.2rem;}
.logo{display:flex; align-items:center; gap:.6rem; font-weight:800; font-size:1.45rem; color:var(--ink);}
.logo .badge-ic{width:44px; height:44px; border-radius:14px; display:grid; place-items:center; color:#fff;
  background:linear-gradient(135deg,var(--o1),var(--amber)); box-shadow:0 8px 20px -8px rgba(185,28,28,.7);}
.logo small{display:block; font-size:.72rem; font-weight:500; color:var(--muted);}

/* ---------- Intro: hero ---------- */
.hero{position:relative; overflow:hidden; border-radius:32px; padding:3.4rem 3rem; color:#fff;
  background:linear-gradient(125deg,#0a0a0a 0%,#2a0a0a 35%,#7f1d1d 70%,#dc2626 100%); border:1px solid #3f1515;
  box-shadow:0 30px 60px -25px rgba(127,29,29,.7);}
.hero h1{color:#fff; font-size:3.1rem; font-weight:800; line-height:1.12; margin:0 0 .8rem;}
.hero h1 em{font-style:italic; color:#f87171; text-shadow:0 2px 0 rgba(0,0,0,.08);}
.hero p{font-size:1.1rem; max-width:560px; opacity:.96; margin:0 0 1.2rem;}
.hero .chip{display:inline-flex; align-items:center; gap:.4rem; padding:.4rem 1rem; border-radius:999px;
  background:rgba(255,255,255,.22); font-size:.82rem; font-weight:600; margin-bottom:1.1rem; backdrop-filter:blur(6px);}
.hero .ticks{display:flex; flex-wrap:wrap; gap:1.2rem; font-size:.9rem; font-weight:500;}
.hero .ticks span{display:flex; align-items:center; gap:.35rem;}
.bubbles{position:absolute; right:3rem; top:50%; transform:translateY(-50%); width:330px; height:300px;}
.bub{position:absolute; display:grid; place-items:center; border-radius:24px; background:var(--card);
  color:var(--accent); box-shadow:0 18px 35px -15px rgba(0,0,0,.35); animation:bob 6s ease-in-out infinite;
  transition:transform .3s ease;}
.bub:hover{transform:scale(1.15) rotate(-6deg) !important;}
.bub .material-symbols-rounded{font-size:2.3rem;}
.bub.big{width:140px; height:140px; left:95px; top:80px; border-radius:36px;
  background:linear-gradient(135deg,var(--card),var(--tint1));}
.bub.big .material-symbols-rounded{font-size:4.5rem;}
.bub.b1{width:78px; height:78px; left:0; top:20px; animation-delay:-1s;}
.bub.b2{width:70px; height:70px; right:0; top:0; animation-delay:-2s;}
.bub.b3{width:74px; height:74px; left:10px; bottom:0; animation-delay:-3s;}
.bub.b4{width:84px; height:84px; right:10px; bottom:20px; animation-delay:-4s;}
@keyframes bob{0%,100%{translate:0 0}50%{translate:0 -14px}}
@media (max-width:1050px){.bubbles{display:none}.hero h1{font-size:2.3rem}}

/* ---------- Sections ---------- */
.sec-head{text-align:center; margin:3rem 0 1.4rem;}
.sec-head .kicker{display:inline-flex; gap:.35rem; align-items:center; color:var(--accent); font-weight:700;
  font-size:.82rem; letter-spacing:.08em; text-transform:uppercase; background:var(--y2);
  padding:.3rem .9rem; border-radius:999px;}
.sec-head h2{font-size:2rem; font-weight:800; margin:.6rem 0 0;}

.strip{display:grid; grid-template-columns:repeat(4,1fr); gap:1rem; margin-top:-2.2rem; padding:0 2rem; position:relative; z-index:2;}
.strip .s{background:var(--card); border-radius:20px; padding:1.1rem; text-align:center; border:2px solid var(--y2);
  box-shadow:0 14px 30px -18px rgba(127,29,29,.5); transition:all .3s ease;}
.strip .s:hover{transform:translateY(-6px); border-color:var(--o1);}
.strip .s b{display:block; font-size:1.6rem; font-weight:800; color:var(--accent);}
.strip .s small{color:var(--muted); font-weight:500;}

.grid{display:grid; gap:1.2rem; grid-template-columns:repeat(3,1fr);}
@media (max-width:900px){.grid,.strip{grid-template-columns:repeat(2,1fr)}}
.card{background:var(--card); border-radius:22px; padding:1.6rem 1.4rem; border:2px solid var(--y2);
  transition:all .35s cubic-bezier(.2,.8,.2,1); position:relative; overflow:hidden;}
.card::after{content:""; position:absolute; width:140px; height:140px; border-radius:50%; right:-50px; top:-50px;
  background:var(--y1); transition:all .45s ease; z-index:0;}
.card:hover{transform:translateY(-10px); border-color:var(--o1); box-shadow:0 24px 40px -20px rgba(185,28,28,.6);}
.card:hover::after{width:420px; height:420px; right:-120px; top:-120px; background:rgba(220,38,38,.10);}
.card > *{position:relative; z-index:1;}
.card .ic{width:58px; height:58px; border-radius:18px; display:grid; place-items:center; color:#fff; margin-bottom:1rem;
  background:linear-gradient(135deg,var(--o1),var(--amber)); transition:transform .4s ease;
  box-shadow:0 10px 20px -10px rgba(185,28,28,.8);}
.card .ic .material-symbols-rounded{font-size:1.9rem;}
.card:hover .ic{transform:rotate(-12deg) scale(1.12);}
.card .t{font-weight:700; font-size:1.08rem; color:var(--ink); margin-bottom:.3rem;}
.card .d{font-size:.9rem; color:var(--muted);}

.steps{display:grid; grid-template-columns:repeat(4,1fr); gap:1.2rem; position:relative;}
.steps::before{content:""; position:absolute; top:38px; left:12%; right:12%; height:3px;
  background:repeating-linear-gradient(90deg,var(--o1) 0 12px,transparent 12px 22px); z-index:0;}
.step{text-align:center; position:relative; z-index:1; padding:0 .5rem; transition:transform .3s ease;}
.step:hover{transform:translateY(-6px);}
.step .c{width:78px; height:78px; margin:0 auto .8rem; border-radius:50%; display:grid; place-items:center;
  background:var(--card); border:3px solid var(--o1); color:var(--accent); transition:all .3s ease;
  box-shadow:0 10px 22px -12px rgba(185,28,28,.7);}
.step .c .material-symbols-rounded{font-size:2.1rem;}
.step:hover .c{background:linear-gradient(135deg,var(--o1),var(--amber)); color:#fff; transform:scale(1.1);}
.step b{display:block; color:var(--ink);}
.step small{color:var(--muted);}

.cta{margin-top:3rem; border-radius:28px; padding:2.4rem; text-align:center;
  background:linear-gradient(135deg,var(--y1),var(--y3)); border:2px dashed var(--o1);}
.cta h3{font-size:1.7rem; font-weight:800; margin:0 0 .3rem;}
.cta p{color:var(--muted); margin:0;}
.footer{text-align:center; color:var(--muted); font-size:.82rem; margin:2.4rem 0 1rem;}

/* ---------- Dashboard: sidebar ---------- */
[data-testid="stSidebar"]{background:var(--side);}
[data-testid="stSidebar"] [data-baseweb="select"] > div{background:rgba(255,255,255,.14) !important; border-color:rgba(255,255,255,.3) !important;}
[data-testid="stSidebar"] *{color:#fff;}
[data-testid="stSidebar"] .logo, [data-testid="stSidebar"] .logo small{color:#fff;}
[data-testid="stSidebar"] .logo .badge-ic, [data-testid="stSidebar"] .logo .badge-ic *{background:var(--card); color:var(--accent) !important;}
[data-testid="stSidebar"] .stButton>button{background:rgba(255,255,255,.12) !important; color:#fff !important;
  border:1.5px solid rgba(255,255,255,.25) !important; justify-content:flex-start !important; box-shadow:none;}
[data-testid="stSidebar"] .stButton>button *{color:inherit !important;}
[data-testid="stSidebar"] .stButton>button:hover{background:var(--card) !important; color:var(--accent) !important; transform:translateX(6px);}
[data-testid="stSidebar"] .stButton>button[kind="primary"], [data-testid="stSidebar"] [data-testid="stBaseButton-primary"]{
  background:var(--y1) !important; color:var(--accent) !important; border-color:#fff !important;}
.side-card{background:rgba(255,255,255,.15); border:1px solid rgba(255,255,255,.3); border-radius:16px;
  padding:.8rem 1rem; font-size:.85rem; margin-top:.6rem;}
.side-card .material-symbols-rounded{font-size:1.1rem;}
.side-label{font-size:.72rem; letter-spacing:.1em; text-transform:uppercase; opacity:.8; margin:1rem 0 .4rem; font-weight:600;}

/* ---------- Dashboard: page header & stats ---------- */
.dhead{display:flex; align-items:center; gap:1rem; border-radius:24px; padding:1.3rem 1.6rem; color:#fff; margin-bottom:1.2rem;
  background:linear-gradient(120deg,#0a0a0a,#5c1010 55%,#dc2626); border:1px solid #3f1515; box-shadow:0 18px 40px -22px rgba(127,29,29,.8);}
.dhead .ic{width:56px; height:56px; border-radius:16px; background:rgba(255,255,255,.22); display:grid; place-items:center;}
.dhead .ic .material-symbols-rounded{font-size:2rem;}
.dhead h2{color:#fff; margin:0; font-size:1.6rem; font-weight:800;}
.dhead p{margin:0; opacity:.92; font-size:.9rem;}
.stats{display:grid; grid-template-columns:repeat(4,1fr); gap:1rem; margin-bottom:1.2rem;}
@media (max-width:900px){.stats{grid-template-columns:repeat(2,1fr)}}
.stat{display:flex; align-items:center; gap:.9rem; background:var(--card); border-radius:20px; padding:1rem 1.1rem;
  border:2px solid var(--y2); transition:all .3s ease;}
.stat:hover{transform:translateY(-6px); border-color:var(--o1); box-shadow:0 16px 30px -18px rgba(185,28,28,.7);}
.stat .ic{width:48px; height:48px; border-radius:14px; display:grid; place-items:center; color:#fff; flex-shrink:0;
  background:var(--g); transition:transform .35s ease;}
.stat:hover .ic{transform:rotate(-10deg) scale(1.1);}
.stat .v{font-size:1.5rem; font-weight:800; color:var(--ink); line-height:1.1;}
.stat .l{font-size:.78rem; color:var(--muted); font-weight:500;}

/* ---------- Chat ---------- */
[data-testid="stChatMessage"]{background:var(--card); border:2px solid var(--y2); border-radius:22px; padding:1rem 1.2rem;
  margin-bottom:.8rem; transition:all .3s ease; animation:pop .35s ease;}
[data-testid="stChatMessage"]:hover{border-color:var(--gold); box-shadow:0 12px 26px -16px rgba(185,28,28,.6);}
[data-testid="stChatMessage"]:has(.user-mark){background:linear-gradient(135deg,var(--tint1),var(--tint2)); border-color:var(--y3);}
@keyframes pop{from{opacity:0; transform:translateY(10px)}to{opacity:1; transform:none}}
[data-testid="stChatInput"]{border-radius:18px !important; border:2px solid var(--o1) !important; background:var(--card) !important;
  box-shadow:0 10px 26px -14px rgba(185,28,28,.7);}
[data-testid="stChatInput"] textarea{color:var(--ink) !important;}
[data-testid="stChatInput"]:focus-within{border-color:var(--o1) !important;}
.src{border-radius:14px; padding:.75rem 1rem; margin-bottom:.6rem; font-size:.86rem; color:var(--ink);
  background:linear-gradient(135deg,rgba(220,38,38,.10),var(--y1)); border-left:5px solid var(--o1); transition:all .25s ease;}
.src:hover{transform:translateX(6px); box-shadow:0 10px 20px -14px rgba(185,28,28,.8);}
.src .m{font-weight:700; color:var(--accent); display:flex; align-items:center; gap:.35rem;}
.pill{margin-left:auto; padding:.1rem .6rem; border-radius:999px; font-size:.72rem; color:#fff;
  background:linear-gradient(90deg,var(--o1),var(--amber));}
.mtag{display:inline-flex; align-items:center; gap:.25rem; font-size:.75rem; color:var(--accent); background:var(--y1);
  padding:.15rem .65rem; border-radius:999px; border:1px solid var(--y3);}
.mtag .material-symbols-rounded{font-size:1rem;}
[data-testid="stExpander"]{border-radius:14px !important; border:1.5px solid var(--y3) !important; background:var(--card);}
.empty{text-align:center; padding:2rem 1rem 1rem;}
.empty .big{width:90px; height:90px; margin:0 auto 1rem; border-radius:28px; display:grid; place-items:center; color:#fff;
  background:linear-gradient(135deg,var(--o1),var(--amber)); animation:bob 5s ease-in-out infinite;}
.empty .big .material-symbols-rounded{font-size:3rem;}
.empty h3{margin:0;} .empty p{color:var(--muted);}
.chips-label{font-size:.78rem; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color:var(--muted); margin:.4rem 0 -.3rem;}
.st-key-sugg_chips .stButton>button{padding:.4rem .8rem !important; border-radius:999px !important; border-width:1px !important;
  font-size:.85rem !important; font-weight:500 !important; box-shadow:none !important;}
.st-key-sugg_chips .stButton>button:hover{transform:translateY(-2px) !important;}
.st-key-sugg_chips .stButton>button p{font-size:.85rem !important;}

/* ---------- Documents ---------- */
.doc{display:flex; align-items:center; gap:1rem; background:var(--card); border:2px solid var(--y2); border-radius:18px;
  padding:.9rem 1.1rem; margin-bottom:.7rem; transition:all .3s ease;}
.doc:hover{border-color:var(--o1); transform:translateX(6px); box-shadow:0 12px 24px -16px rgba(185,28,28,.7);}
.doc .ic{width:46px; height:46px; border-radius:14px; display:grid; place-items:center; color:#fff;
  background:linear-gradient(135deg,#ef4444,var(--o1));}
.doc b{color:var(--ink);} .doc small{color:var(--muted); display:block;}
.doc .tag{margin-left:auto; font-size:.75rem; font-weight:600; color:var(--accent); background:var(--y1); padding:.2rem .7rem; border-radius:999px; white-space:nowrap;}
[data-testid="stFileUploaderDropzone"]{background:var(--card) !important; border:2px dashed var(--o1) !important; border-radius:18px !important;}
.panel{margin:.4rem 0 .8rem;}
.panel small{color:var(--muted);}
.qbox{background:var(--card); border:2px solid var(--y2); border-radius:20px; padding:1rem;}
.panel h4{margin:0 0 .2rem; font-size:1.15rem; font-weight:700; display:flex; align-items:center; gap:.4rem;}
.panel h4 .material-symbols-rounded{color:var(--accent);}
[data-testid="stMetric"]{background:var(--card); border:2px solid var(--y2); border-radius:20px; padding:1rem 1.2rem; transition:all .3s ease;}
[data-testid="stMetric"]:hover{border-color:var(--o1); transform:translateY(-5px); box-shadow:0 16px 30px -18px rgba(185,28,28,.7);}
[data-testid="stMetricValue"]{font-size:1.6rem !important; font-weight:800; color:var(--accent) !important;}
.qitem{padding:.55rem .8rem; border-radius:12px; margin-bottom:.4rem; background:var(--y0); border:1px solid var(--y2);
  font-size:.88rem; transition:all .2s ease;}
.qitem:hover{background:var(--y1); border-color:var(--o1);}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)
st.markdown('<style>:root{' + ''.join(f'--{k}:{v};' for k, v in THEME.items()) + '}</style>', unsafe_allow_html=True)


# ================================================================= RAG RESOURCES

@st.cache_resource(show_spinner="Loading embedding model…")
def get_embedder():
    return rag.load_embedder()


@st.cache_resource(show_spinner="Indexing documents…")
def get_store(files, chunk_size, overlap, _key):
    pages = []
    for name, data in files:
        pages.extend(rag.extract_pages(data, name))
    chunks = rag.chunk_pages(pages, chunk_size, overlap)
    if not chunks:
        return None, {}
    page_counts = Counter(p[0] for p in pages)
    return rag.VectorStore(get_embedder(), chunks), dict(page_counts)


def current_files():
    files = []
    if ss.use_default and DEFAULT_PDF.exists():
        files.append((DEFAULT_PDF.name, DEFAULT_PDF.read_bytes()))
    files.extend(ss.uploads.items())
    return files


def api_key():
    return os.getenv("GEMINI_API_KEY", "") or ss.api_key_input


# ================================================================= INTRO PAGE

def render_intro():
    st.markdown("<style>[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl']"
                "{display:none !important;}</style>", unsafe_allow_html=True)

    l, r = st.columns([4, 1.2], vertical_alignment="center")
    l.markdown(f'<div class="topnav"><div class="logo"><div class="badge-ic">{icon("school")}</div>'
               f'<div>CampusMind<small>AI College Assistant</small></div></div></div>',
               unsafe_allow_html=True)
    r.button("Open Dashboard", icon=":material/dashboard:", on_click=go, args=("chat",),
             use_container_width=True, key="nav_open")

    st.markdown(f"""
<div class="hero">
  <div class="chip">{icon("auto_awesome")} Powered by RAG · FAISS · Gemini</div>
  <h1>Every college rule,<br><em>answered in seconds.</em></h1>
  <p>Ask about attendance, exams, grading or fees in plain English. CampusMind reads your
     college PDFs and replies with accurate answers and the exact page they came from.</p>
  <div class="ticks">
    <span>{icon("check_circle")} Cited answers</span>
    <span>{icon("check_circle")} Upload any PDF</span>
    <span>{icon("check_circle")} Free &amp; instant</span>
  </div>
  <div class="bubbles">
    <div class="bub big">{icon("school")}</div>
    <div class="bub b1">{icon("menu_book")}</div>
    <div class="bub b2">{icon("forum")}</div>
    <div class="bub b3">{icon("search")}</div>
    <div class="bub b4">{icon("lightbulb")}</div>
  </div>
</div>
<div class="strip">
  <div class="s"><b>&lt; 3s</b><small>Average answer time</small></div>
  <div class="s"><b>100%</b><small>Grounded in your PDFs</small></div>
  <div class="s"><b>24/7</b><small>Always available</small></div>
  <div class="s"><b>Page-level</b><small>Source citations</small></div>
</div>
""", unsafe_allow_html=True)

    _, c, _ = st.columns([1.3, 1, 1.3])
    c.markdown("<div style='height:1.4rem'></div>", unsafe_allow_html=True)
    c.button("Get Started — it's free", icon=":material/rocket_launch:", type="primary",
             on_click=go, args=("chat",), use_container_width=True, key="cta_top")

    features = [
        ("forum", "Natural conversation", "Ask follow-up questions — the assistant remembers the context of your chat."),
        ("verified", "Cited & trustworthy", "Every answer shows the passage, file and page number it was taken from."),
        ("upload_file", "Bring your own PDFs", "Handbooks, syllabi, circulars — upload them and query instantly."),
        ("bolt", "Fast & reliable", "Automatic fallback across Gemini models so you always get an answer."),
        ("insights", "Usage insights", "See what's being asked and which pages are cited most."),
        ("tune", "Fully tunable", "Control chunk size, retrieval depth, model and creativity."),
    ]
    cards = "".join(f'<div class="card"><div class="ic">{icon(i)}</div><div class="t">{t}</div>'
                    f'<div class="d">{d}</div></div>' for i, t, d in features)
    st.markdown(f"""
<div class="sec-head"><span class="kicker">{icon("star")} Features</span><h2>Everything a student needs</h2></div>
<div class="grid">{cards}</div>

<div class="sec-head"><span class="kicker">{icon("route")} How it works</span><h2>From PDF to answer in 4 steps</h2></div>
<div class="steps">
  <div class="step"><div class="c">{icon("picture_as_pdf")}</div><b>1 · Read</b><small>Text is extracted from every PDF page</small></div>
  <div class="step"><div class="c">{icon("splitscreen")}</div><b>2 · Chunk & embed</b><small>Split into passages and turned into vectors</small></div>
  <div class="step"><div class="c">{icon("travel_explore")}</div><b>3 · Retrieve</b><small>FAISS finds the most relevant passages</small></div>
  <div class="step"><div class="c">{icon("psychology")}</div><b>4 · Answer</b><small>Gemini writes a grounded, cited reply</small></div>
</div>

<div class="cta"><h3>Ready to ask your first question?</h3>
<p>Jump into the dashboard — your college regulations are already loaded.</p></div>
""", unsafe_allow_html=True)

    _, c, _ = st.columns([1.3, 1, 1.3])
    c.markdown("<div style='height:.8rem'></div>", unsafe_allow_html=True)
    c.button("Launch Dashboard", icon=":material/arrow_forward:", type="primary",
             on_click=go, args=("chat",), use_container_width=True, key="cta_bottom")
    st.markdown('<div class="footer">CampusMind · Built with Streamlit, FAISS, Sentence-Transformers & Gemini</div>',
                unsafe_allow_html=True)


# ================================================================= DASHBOARD SHELL

NAV = [
    ("chat", "Chat Assistant", ":material/forum:"),
    ("documents", "Documents", ":material/folder_open:"),
    ("insights", "Insights", ":material/insights:"),
    ("settings", "Settings", ":material/tune:"),
]
HEADERS = {
    "chat": ("forum", "Chat Assistant", "Ask anything about your college documents"),
    "documents": ("folder_open", "Documents", "Manage the PDFs in your knowledge base"),
    "insights": ("insights", "Insights", "What students are asking and which pages answer them"),
    "settings": ("tune", "Settings", "Tune retrieval and the AI model"),
}


def render_sidebar():
    with st.sidebar:
        st.markdown(f'<div class="logo"><div class="badge-ic">{icon("school")}</div>'
                    f'<div>CampusMind<small>AI College Assistant</small></div></div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="side-label">Menu</div>', unsafe_allow_html=True)
        for key, label, ic in NAV:
            st.button(label, icon=ic, key=f"nav_{key}", use_container_width=True,
                      type="primary" if ss.page == key else "secondary",
                      on_click=go, args=(key,))
        st.markdown('<div class="side-label">Account</div>', unsafe_allow_html=True)
        st.button("Back to Home", icon=":material/home:", key="nav_home",
                  use_container_width=True, on_click=go, args=("intro",))
        status = ("check_circle", "Gemini key loaded") if api_key() else ("error", "No API key — see Settings")
        st.markdown(f'<div class="side-card">{icon(status[0])} {status[1]}<br>'
                    f'{icon("bolt")} {ss.cfg["model"]}</div>', unsafe_allow_html=True)


def page_header(stats):
    ic, title, sub = HEADERS[ss.page]
    st.markdown(f'<div class="dhead"><div class="ic">{icon(ic)}</div><div><h2>{title}</h2><p>{sub}</p></div></div>',
                unsafe_allow_html=True)
    tiles = [
        ("description", "Documents", stats["docs"], "linear-gradient(135deg,#b91c1c,#dc2626)"),
        ("auto_stories", "Pages", stats["pages"], "linear-gradient(135deg,#dc2626,#ef4444)"),
        ("view_module", "Chunks indexed", stats["chunks"], "linear-gradient(135deg,#ef4444,#f87171)"),
        ("quiz", "Questions asked", stats["questions"], "linear-gradient(135deg,#7f1d1d,#b91c1c)"),
    ]
    st.markdown('<div class="stats">' + "".join(
        f'<div class="stat"><div class="ic" style="--g:{g}">{icon(i)}</div>'
        f'<div><div class="v">{v}</div><div class="l">{l}</div></div></div>' for i, l, v, g in tiles
    ) + "</div>", unsafe_allow_html=True)


# ================================================================= PAGES

def render_sources(sources):
    with st.expander(f"Sources ({len(sources)})", icon=":material/menu_book:"):
        for n, s in enumerate(sources, 1):
            snippet = html.escape(s["text"][:600]).replace("\n", " ")
            st.markdown(f'<div class="src"><div class="m">{icon("description")} [{n}] '
                        f'{html.escape(s["source"])} · page {s["page"]}'
                        f'<span class="pill">{s["score"]:.0%} match</span></div>{snippet}</div>',
                        unsafe_allow_html=True)


def model_tag(name):
    st.markdown(f'<span class="mtag">{icon("bolt")} {name}</span>', unsafe_allow_html=True)


def page_chat(store):
    if store is None:
        st.warning("No documents loaded. Go to **Documents** to add a PDF.", icon=":material/folder_off:")
        return
    if not api_key():
        st.warning("Add your Gemini API key in **Settings**.", icon=":material/key:")
        return

    # Questions already asked (or being asked right now) drop out of the suggestions.
    asked = {m["content"] for m in ss.messages if m["role"] == "user"} | {ss.pending}
    remaining = [(ic, q) for ic, q in SUGGESTED_QUESTIONS if q not in asked]

    if not ss.messages and not ss.pending:
        st.markdown(f'<div class="empty"><div class="big">{icon("waving_hand")}</div>'
                    f'<h3>Hi! What would you like to know?</h3>'
                    f'<p>Pick a question below or type your own.</p></div>', unsafe_allow_html=True)
        cols = st.columns(2)
        for i, (ic, q) in enumerate(SUGGESTED_QUESTIONS):
            if cols[i % 2].button(q, icon=f":material/{ic}:", key=f"sugg{i}", use_container_width=True):
                ss.pending = q
                st.rerun()
    else:
        c1, c2, _ = st.columns([1, 1, 4])
        if c1.button("Clear chat", icon=":material/delete:", use_container_width=True):
            ss.messages = []
            ss.pending = None
            st.rerun()
        transcript = "\n\n".join(f"**{m['role'].capitalize()}:** {m['content']}" for m in ss.messages)
        c2.download_button("Export", transcript, icon=":material/download:",
                           file_name=f"chat_{datetime.now():%Y%m%d_%H%M}.md",
                           mime="text/markdown", use_container_width=True,
                           disabled=not ss.messages)
        # Keep the remaining suggestions pinned at the top of the conversation.
        if remaining:
            with st.container(key="sugg_chips"):
                st.markdown('<div class="chips-label">Try asking</div>', unsafe_allow_html=True)
                cols = st.columns(3)
                for i, (ic, q) in enumerate(remaining):
                    if cols[i % 3].button(q, icon=f":material/{ic}:", key=f"chip_{q}",
                                          use_container_width=True):
                        ss.pending = q
                        st.rerun()

    for m in ss.messages:
        with st.chat_message(m["role"], avatar=":material/person:" if m["role"] == "user" else ":material/school:"):
            if m["role"] == "user":
                st.markdown('<span class="user-mark"></span>', unsafe_allow_html=True)
            st.markdown(m["content"])
            if m.get("sources"):
                render_sources(m["sources"])
            if m.get("model"):
                model_tag(m["model"])

    question = st.chat_input("Ask about attendance, exams, grading, fees…")
    if ss.pending:
        question, ss.pending = ss.pending, None
    if not question:
        return

    cfg = ss.cfg
    history = list(ss.messages)
    ss.messages.append({"role": "user", "content": question, "time": datetime.now().strftime("%H:%M")})
    with st.chat_message("user", avatar=":material/person:"):
        st.markdown('<span class="user-mark"></span>', unsafe_allow_html=True)
        st.markdown(question)

    with st.chat_message("assistant", avatar=":material/school:"):
        hits = store.search(question, cfg["top_k"])
        sources = [{"source": c.source, "page": c.page, "score": s, "text": c.text} for c, s in hits]
        prompt = rag.build_prompt(question, hits, history)
        models = [cfg["model"]] + [m for m in rag.GEMINI_MODELS if m != cfg["model"]]
        used = {}

        def text_stream():
            for kind, value in rag.stream_answer(rag.make_client(api_key()), prompt, models, cfg["temperature"]):
                if kind == "model":
                    used["model"] = value
                else:
                    yield value

        try:
            with st.spinner("Searching documents and thinking…"):
                answer = st.write_stream(text_stream())
        except Exception as e:
            answer = f"⚠️ {e}"
            st.error(answer)

    ss.messages.append({"role": "assistant", "content": str(answer), "sources": sources,
                        "model": used.get("model")})
    st.rerun()


def page_documents(store, page_counts):
    left, right = st.columns([1.4, 1])
    with left:
        st.markdown(f'<div class="panel"><h4>{icon("library_books")} Your knowledge base</h4></div>',
                    unsafe_allow_html=True)
        names = ([DEFAULT_PDF.name] if ss.use_default and DEFAULT_PDF.exists() else []) + list(ss.uploads)
        if not names:
            st.info("No documents yet — upload a PDF on the right.", icon=":material/info:")
        n_chunks = Counter(c.source for c in store.chunks) if store else {}
        for name in names:
            row = st.columns([6, 1])
            row[0].markdown(
                f'<div class="doc"><div class="ic">{icon("picture_as_pdf")}</div><div><b>{html.escape(name)}</b>'
                f'<small>{page_counts.get(name, 0)} pages · {n_chunks.get(name, 0)} chunks</small></div>'
                f'<span class="tag">{"Built-in" if name == DEFAULT_PDF.name else "Uploaded"}</span></div>',
                unsafe_allow_html=True)
            if row[1].button("", icon=":material/delete:", key=f"del_{name}", help="Remove"):
                if name == DEFAULT_PDF.name:
                    ss.use_default = False
                else:
                    ss.uploads.pop(name, None)
                st.rerun()
        if DEFAULT_PDF.exists() and not ss.use_default:
            st.button("Restore college regulations PDF", icon=":material/restore:",
                      on_click=lambda: ss.update(use_default=True))

    with right:
        st.markdown(f'<div class="panel"><h4>{icon("upload_file")} Upload PDFs</h4>'
                    f'<small>Handbooks, syllabi, notices… text-based PDFs work best.</small></div>',
                    unsafe_allow_html=True)
        files = st.file_uploader("Upload", type="pdf", accept_multiple_files=True,
                                 label_visibility="collapsed", key="uploader")
        if files and st.button("Add to knowledge base", icon=":material/add_circle:",
                               type="primary", use_container_width=True):
            for f in files:
                ss.uploads[f.name] = f.getvalue()
            st.rerun()

    if store:
        st.markdown(f'<div class="panel"><h4>{icon("manage_search")} Chunk explorer</h4>'
                    f'<small>Search inside the indexed passages.</small></div>', unsafe_allow_html=True)
        q = st.text_input("Search", placeholder="e.g. attendance", label_visibility="collapsed",
                          key="chunk_search")
        shown = [c for c in store.chunks if q.lower() in c.text.lower()] if q else store.chunks
        st.caption(f"{len(shown)} of {len(store.chunks)} chunks")
        for i, c in enumerate(shown[:30], 1):
            with st.expander(f"{c.source} · page {c.page} · chunk {i}", icon=":material/article:"):
                st.write(c.text)


def page_insights():
    users = [m for m in ss.messages if m["role"] == "user"]
    bots = [m for m in ss.messages if m["role"] == "assistant"]
    if not users:
        st.markdown(f'<div class="empty"><div class="big">{icon("query_stats")}</div>'
                    f'<h3>No activity yet</h3><p>Ask a few questions in the Chat Assistant and insights will appear here.</p></div>',
                    unsafe_allow_html=True)
        st.button("Go to Chat", icon=":material/forum:", type="primary", on_click=go, args=("chat",))
        return

    scores = [s["score"] for b in bots for s in b.get("sources", [])]
    top = [b["sources"][0]["score"] for b in bots if b.get("sources")]
    models = Counter(b.get("model") for b in bots if b.get("model"))
    pages = Counter(f'Page {s["page"]} · {Path(s["source"]).stem[:18]}' for b in bots for s in b.get("sources", []))

    c1, c2, c3 = st.columns(3)
    c1.metric("Avg. top-match relevance", f"{(sum(top) / len(top) if top else 0):.0%}")
    c2.metric("Passages retrieved", len(scores))
    c3.metric("Most used model", models.most_common(1)[0][0].replace("gemini-", "") if models else "—")

    l, r = st.columns([1.3, 1])
    with l:
        st.markdown(f'<div class="panel"><h4>{icon("bar_chart")} Most cited pages</h4></div>', unsafe_allow_html=True)
        if pages:
            df = pd.DataFrame(pages.most_common(8), columns=["Page", "Citations"]).set_index("Page")
            st.bar_chart(df, color="#dc2626", horizontal=True)
    with r:
        st.markdown(f'<div class="panel"><h4>{icon("history")} Recent questions</h4></div><div class="qbox">' + "".join(
            f'<div class="qitem">{icon("chat_bubble")} {html.escape(m["content"])}</div>'
            for m in reversed(users[-8:])) + "</div>", unsafe_allow_html=True)


def page_settings():
    cfg = ss.cfg
    l, r = st.columns(2)
    with l:
        st.markdown(f'<div class="panel"><h4>{icon("splitscreen")} Retrieval</h4>'
                    f'<small>Changing chunk settings re-indexes your documents.</small></div>',
                    unsafe_allow_html=True)
        cfg["chunk_size"] = st.slider("Chunk size (characters)", 200, 1500, cfg["chunk_size"], 50)
        cfg["overlap"] = st.slider("Chunk overlap", 0, 300, cfg["overlap"], 10)
        cfg["top_k"] = st.slider("Passages retrieved per question (top-k)", 1, 10, cfg["top_k"])
    with r:
        st.markdown(f'<div class="panel"><h4>{icon("psychology")} AI model</h4>'
                    f'<small>If the preferred model is busy, the next one is used automatically.</small></div>',
                    unsafe_allow_html=True)
        cfg["model"] = st.selectbox("Preferred Gemini model", rag.GEMINI_MODELS,
                                    index=rag.GEMINI_MODELS.index(cfg["model"]))
        cfg["temperature"] = st.slider("Creativity (temperature)", 0.0, 1.0, cfg["temperature"], 0.05)

    st.markdown(f'<div class="panel"><h4>{icon("key")} Gemini API key</h4></div>', unsafe_allow_html=True)
    if os.getenv("GEMINI_API_KEY"):
        st.success("Loaded from your `.env` file.", icon=":material/check_circle:")
    else:
        ss.api_key_input = st.text_input("API key", value=ss.api_key_input, type="password",
                                         placeholder="Paste your Gemini API key")


# ================================================================= ROUTER

if ss.page == "intro":
    render_intro()
else:
    render_sidebar()
    files = current_files()
    store, page_counts = None, {}
    if files:
        key = hashlib.md5(b"".join(d for _, d in files)).hexdigest()
        try:
            store, page_counts = get_store(tuple(files), ss.cfg["chunk_size"], ss.cfg["overlap"], key)
        except Exception as e:
            st.error(f"Could not read the PDF(s): {e}")
    page_header({
        "docs": len(files), "pages": sum(page_counts.values()),
        "chunks": len(store.chunks) if store else 0,
        "questions": sum(m["role"] == "user" for m in ss.messages),
    })
    {"chat": lambda: page_chat(store),
     "documents": lambda: page_documents(store, page_counts),
     "insights": page_insights,
     "settings": page_settings}[ss.page]()
