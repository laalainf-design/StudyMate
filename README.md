# 📚 Study Mate

**Study Mate** is an AI study assistant built with **Retrieval-Augmented Generation (RAG)**. Upload your notes (`.txt` or `.pdf`), ask questions in plain language, and get answers based **only on your own documents**, with the source file and page shown for every answer.

🔗 **Live demo:** _https://studymate-wuuzfbmuwx3v9etkjxadapp.streamlit.app/_

---

## ✨ Features

- 📄 Upload multiple `.txt` and `.pdf` files at once
- ✂️ Smart chunking: splits by paragraph first, then by sentence, so chunks never cut a sentence in half
- 🔍 Semantic search: finds the right answer even when your words differ from the notes (e.g. "money back" finds "refund")
- 💬 Chat memory: remembers recent messages, so follow-ups like "explain it simply" work
- 📌 Sources shown under every answer (file name, page number, similarity distance)
- 🚫 Honest answers: if the answer is not in your documents, it replies `I don't know` instead of guessing
- 🎚️ Adjustable number of chunks retrieved per question
- 👤 Each visitor gets a separate knowledge base, so users never see each other's documents

---

## 🧠 How it works

```
 YOUR FILES (.txt / .pdf)
        |
   1. LOAD      read the text, keep source + page number
        |
   2. CHUNK     paragraphs -> sentences (max 400 characters)
        |
   3. STORE     embed each chunk and save it in ChromaDB
        |
 ----------------------------------  (done once per upload)
        |
 YOUR QUESTION
        |
   4. RETRIEVE  ChromaDB finds the chunks closest in meaning
        |
   5. ANSWER    Groq LLM answers using ONLY those chunks + chat history
        |
   ANSWER + SOURCES
```

---

## 🛠️ Tech stack

| Part | Tool |
|---|---|
| Interface | [Streamlit](https://streamlit.io) |
| Vector database | [ChromaDB](https://www.trychroma.com) |
| Embeddings | ChromaDB default embedding function (MiniLM) |
| LLM | [Groq](https://groq.com) (`openai/gpt-oss-120b`) |
| PDF reading | [pypdf](https://pypdf.readthedocs.io) |

---

## 🚀 Run locally

**1. Clone the repo**

```bash
git clone https://github.com/laalainf-design/StudyMate.git
cd StudyMate
```

**2. Create a virtual environment and install dependencies**

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac / Linux
pip install -r requirements.txt
```

**3. Add your Groq API key**

Create a file named `.env` in the project folder:

```
GROQ_API_KEY=your_key_here
```

Get a free key at [console.groq.com](https://console.groq.com).

**4. Start the app**

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

---

## 📖 How to use

1. Upload one or more `.txt` / `.pdf` files in the sidebar
2. Click **Build knowledge base** and wait for the green "Ready" message
3. Ask questions in the chat box
4. Open the **Sources** box under any answer to see where it came from

> **Note:** Scanned PDFs (images of text) have no extractable text and will be skipped. They need OCR.

---

## ☁️ Deploy on Streamlit Community Cloud

1. Push this repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io) and click **Create app**
3. Select this repo, branch `main`, main file `app.py`
4. Under **Advanced settings → Secrets**, add:
   ```
   GROQ_API_KEY = "your_key_here"
   ```
5. Click **Deploy**

---

## 📁 Project structure

```
StudyMate/
├── app.py              # the whole app (load, chunk, store, retrieve, answer, UI)
├── requirements.txt    # dependencies
├── .gitignore          # keeps .env and venv out of GitHub
└── README.md
```

---

## 🔮 Future improvements

- Rewrite follow-up questions before searching, for better retrieval on short questions
- Similarity cut-off to improve the `I don't know` behaviour
- OCR support for scanned PDFs
- Persistent storage so the knowledge base survives restarts
- Expose the chatbot as an API with FastAPI

---

## 🔒 Security

Never commit your `.env` file or API key. `.gitignore` already excludes `.env`.

---

Built as a learning project on RAG with ❤️
