# 🎓 CampusMind — College Assistant (RAG)

[![Live Demo](https://img.shields.io/badge/🚀_Live_Demo-Open_App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://campusmind-college-assistant.streamlit.app/)

**🔗 Try it live:** https://campusmind-college-assistant.streamlit.app/

An AI college assistant that answers questions about college regulations using
**Retrieval-Augmented Generation**. It reads PDFs, finds the most relevant passages
with **FAISS**, and generates grounded, cited answers with **Google Gemini** —
all wrapped in a red & black **Streamlit** web app.

## 📸 Screenshots

### Intro page
![Intro page](docs/screenshots/01_intro.png)

| Features (with hover) | How it works |
|---|---|
| ![Features](docs/screenshots/02_features.png) | ![How it works](docs/screenshots/03_how_it_works.png) |

### Dashboard
| Chat Assistant | Answer with cited sources |
|---|---|
| ![Chat](docs/screenshots/04_chat_start.png) | ![Answer](docs/screenshots/05_chat_answer.png) |

| Documents | Insights | Settings |
|---|---|---|
| ![Documents](docs/screenshots/06_documents.png) | ![Insights](docs/screenshots/07_insights.png) | ![Settings](docs/screenshots/08_settings.png) |

### 🆕 Smart question suggestions
| Fresh chat — 6 suggested questions | After asking — remaining suggestions stay pinned on top |
|---|---|
| ![Suggestions start](docs/screenshots/09_suggestions_start.png) | ![Suggestions after answer](docs/screenshots/10_suggestions_after_answer.png) |

## 🆕 What's new
- **Suggested questions that actually work** — replaced questions the document can't answer
  (grading, malpractice) with six that it can: attendance, exam policy, credit requirements,
  students below 75% attendance, hall-ticket eligibility, and a summary.
- **Suggestions stay on top** — after you ask one, the rest stay pinned under *Clear chat / Export*
  as a "Try asking" row; questions you've already asked (clicked or typed) drop out.
- **Clear chat** resets to the full suggestion list; **Export** is disabled when the chat is empty.
- **New sample document** — `Student_Conversations.pdf`: two pages of everyday student chats
  (greetings, group study, new-student help, college fest, exam day, hostel life) to upload on
  the *Documents* page and test retrieval. Try asking:
  - *What are the library timings?* → 8 AM–8 PM weekdays, 9 AM–1 PM Saturdays
  - *How do I get a student ID card?* → admin office, 2 photos + admission receipt, 2 working days
  - *When does the hostel gate close?* → 9:30 PM
  - *Are mobile phones allowed in the exam hall?* → No

## Features
- 🏠 **Intro page** with features and a "how it works" walkthrough
- 💬 **Chat Assistant** — streaming answers with page-level source citations and follow-up memory
- 📁 **Documents** — upload extra PDFs, remove documents, and search indexed chunks
- 📊 **Insights** — relevance stats, most-cited pages chart, recent questions
- ⚙️ **Settings** — chunk size, overlap, top-k, Gemini model, temperature
- ⚡ Automatic fallback across Gemini models when one is overloaded (503)

## How it works
1. **Read** — extract text from each PDF page (`pypdf`)
2. **Chunk & embed** — split into overlapping chunks, embed with `all-MiniLM-L6-v2`
3. **Retrieve** — cosine-similarity search with FAISS
4. **Answer** — Gemini writes an answer using only the retrieved context

## Project structure
| File | Purpose |
|---|---|
| `streamlit_app.py` | Streamlit UI (intro page + dashboard) |
| `rag_engine.py` | PDF loading, chunking, embeddings, FAISS search, Gemini generation |
| `app.py` | Original command-line RAG script |
| `College_Regulations_and_Student_Data.pdf` | Sample (fictional) college regulations document |
| `Student_Conversations.pdf` | Sample (fictional) student conversations for testing uploads |
| `.streamlit/config.toml` | Theme configuration |

## Setup
```bash
git clone https://github.com/nani42346/college-assistant-rag.git
cd college-assistant-rag
python -m venv venv
venv\Scripts\activate          # Windows  (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
```

Create a `.env` file (see `.env.example`) with your Gemini API key from
[Google AI Studio](https://aistudio.google.com/apikey):
```
GEMINI_API_KEY=your_api_key_here
```

## Run
```bash
streamlit run streamlit_app.py
```
Then open http://localhost:8501.

Command-line version: `python app.py`

## Tech stack
Python · Streamlit · FAISS · Sentence-Transformers · Google Gemini (`google-genai`) · pypdf
