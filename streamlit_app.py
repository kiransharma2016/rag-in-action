"""DocLens: ask questions about your PDFs and get answers with quoted evidence and page citations.

Run:  py -m streamlit run streamlit_app.py        (Windows)
      python3 -m streamlit run streamlit_app.py   (macOS / Linux / Codespaces)
Retrieval and answering live in rag_engine.py (hybrid TF-IDF + embeddings, reciprocal rank fusion,
evidence-first prompt, citation check). This file is the web interface only.
"""
import hashlib
import html
import json
import os
import re
import sys
import threading
import time
import types
from collections import Counter
from datetime import datetime
from pathlib import Path

import streamlit as st

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    import tkinter  # noqa: F401  rag_engine also holds a desktop UI that imports tkinter; servers may lack it.
except ImportError:
    stub = types.ModuleType("tkinter")
    stub.filedialog = stub.ttk = types.ModuleType("tkinter.sub")
    sys.modules.update({"tkinter": stub, "tkinter.filedialog": stub.filedialog, "tkinter.ttk": stub.ttk})
import rag_engine as rag  # noqa: E402

DEFAULT_TOP_K = int(os.getenv("RAG_TOP_K") or rag.TOP_K)
ON_CPU_SERVER = bool(os.getenv("CODESPACES"))
CITE = re.compile(r"\s*\[PDF p\.?\s*[\d, ]+\]")

st.set_page_config(page_title="DocLens · Ask your documents", page_icon="🔍", layout="wide")

# ================================================================ styling
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {font-family: 'Inter', sans-serif;}
.block-container, [data-testid="stMainBlockContainer"] {padding-top: 2.4rem; max-width: 1200px;}
.stApp {background: radial-gradient(1100px 560px at 8% -12%, #12324a 0%, transparent 60%),
                    radial-gradient(900px 500px at 112% 8%, #2a1747 0%, transparent 55%), #0b1220;}
.stButton button p {white-space: normal; text-align: left;}
.stButton button div {overflow: visible; text-overflow: clip;}
.brand {display:flex; align-items:center; gap:1rem; padding:1.1rem 1.4rem; border-radius:18px;
        background: rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.08);
        backdrop-filter: blur(8px); margin-bottom: .9rem;}
.brand .logo {font-size:2rem; min-width:56px; height:56px; display:flex; align-items:center;
              justify-content:center; border-radius:14px; background: linear-gradient(135deg,#14b8a6,#8b5cf6);
              box-shadow: 0 8px 24px rgba(20,184,166,.25);}
.brand h1 {font-size:1.65rem; font-weight:800; margin:0; padding:0; letter-spacing:-.01em;
           background: linear-gradient(90deg,#5eead4,#c4b5fd); -webkit-background-clip:text;
           -webkit-text-fill-color:transparent;}
.brand p {margin:.15rem 0 0 0; color:#94a3b8; font-size:.92rem;}
.pill {display:inline-block; padding:3px 11px; margin:3px 5px 3px 0; border-radius:999px;
       font-size:.78rem; font-weight:600; border:1px solid rgba(94,234,212,.35);
       background: rgba(20,184,166,.12); color:#5eead4;}
.pill.violet {border-color: rgba(167,139,250,.4); background: rgba(139,92,246,.12); color:#c4b5fd;}
.badge-ok {background: rgba(34,197,94,.15); color:#86efac; border-color: rgba(34,197,94,.4);}
.badge-no {background: rgba(249,115,22,.15); color:#fdba74; border-color: rgba(249,115,22,.4);}
.card {background: rgba(255,255,255,.035); border:1px solid rgba(255,255,255,.08);
       border-radius:14px; padding:.9rem 1.1rem; margin-bottom:.7rem;}
.stat {text-align:center;}
.stat .v {font-size:1.55rem; font-weight:800; color:#e2e8f0;}
.stat .l {font-size:.72rem; color:#94a3b8; text-transform:uppercase; letter-spacing:.07em;}
.quote {border-left:3px solid #8b5cf6; padding:.45rem .85rem; margin:.45rem 0; color:#cbd5e1;
        background: rgba(139,92,246,.07); border-radius:0 8px 8px 0; font-size:.88rem;}
.excerpt {font-size:.84rem; color:#cbd5e1; line-height:1.55;}
mark {background: rgba(250,204,21,.28); color:#fef9c3; padding:0 2px; border-radius:3px;}
.meta {color:#64748b; font-size:.76rem; margin-top:.4rem;}
.step {color:#5eead4; font-weight:700; font-size:.76rem; letter-spacing:.09em; text-transform:uppercase;
       margin: .9rem 0 .25rem 0;}
.hit {font-size:.85rem; color:#cbd5e1; padding:.5rem .8rem; border-radius:10px; margin-bottom:.45rem;
      background: rgba(255,255,255,.03); border:1px solid rgba(255,255,255,.07);}
.hit b {color:#5eead4;}
.empty {text-align:center; padding:2.2rem 1rem; color:#94a3b8;}
.empty .big {font-size:2.6rem;}
.feature {height:100%;}
.feature h4 {margin:.2rem 0 .3rem 0; font-size:1rem; color:#e2e8f0;}
.feature p {margin:0; font-size:.85rem; color:#94a3b8;}
div[data-testid="stSidebar"] {background: rgba(8,14,28,.94); border-right:1px solid rgba(255,255,255,.06);}
div[data-testid="stSidebar"] .stButton button {width:100%;}
button[data-baseweb="tab"] {font-weight:600;}
</style>
""", unsafe_allow_html=True)


# ================================================================ data helpers
@st.cache_resource
def index_store():
    return {}  # path -> rag.PdfIndex, shared across reruns and browser sessions


QUESTIONS_FILE = HERE / "rag-test" / "questions.json"


@st.cache_data
def load_questions(mtime):  # mtime in the cache key: an updated questions.json is read again
    try:
        return json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def sample_questions():
    return load_questions(QUESTIONS_FILE.stat().st_mtime if QUESTIONS_FILE.exists() else 0)


@st.cache_data(ttl=30)
def ollama_models():
    from urllib.request import urlopen
    try:
        with urlopen(f"{rag.OLLAMA}/api/tags", timeout=3) as response:
            names = [m["name"].removesuffix(":latest") for m in json.load(response)["models"]]
    except Exception:  # noqa: BLE001
        return []
    return sorted(n for n in names if "embed" not in n)


SAMPLE_URLS = {
    # US government (NIST) publications: public domain, free to reuse.
    "NIST.SP.800-207.pdf": "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf",
    "NIST.CSWP.29.pdf": "https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf",
    "NIST.AI.100-1.pdf": "https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf",
    "NIST.SP.800-53r5.pdf": "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf",
}
SAMPLE_DIR = rag.CACHE_DIR / "samples"


@st.cache_resource(show_spinner="Downloading sample PDFs…")
def download_samples(names):  # the names in the cache key: a changed sample list downloads again
    # Used when the app runs without the sample PDFs next to it (for example on Streamlit Cloud).
    from urllib.request import Request, urlopen
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    for name in names:
        url = SAMPLE_URLS.get(name)
        target = SAMPLE_DIR / name
        if url is None or target.exists():
            continue
        try:
            request = Request(url, headers={"User-Agent": "Mozilla/5.0 (DocLens sample download)"})
            with urlopen(request, timeout=30) as response:
                data = response.read()
            if data[:4] == b"%PDF":
                target.write_bytes(data)
        except Exception:  # noqa: BLE001  A missing sample only hides it from the list.
            pass
    return True


def sample_pdfs():
    names = sorted({q["doc"] for q in sample_questions()})
    found = [p for n in names for p in (HERE / n, HERE / "rag-test" / n) if p.exists()]
    if not found:
        download_samples(tuple(names))
        found = [SAMPLE_DIR / n for n in names if (SAMPLE_DIR / n).exists()]
    return found


def save_upload(upload):
    # Content-hash file names let the same PDF reuse its page-text and embedding cache.
    data = upload.getvalue()
    folder = rag.CACHE_DIR / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{hashlib.sha256(data).hexdigest()[:16]}_{Path(upload.name).name}"
    if not path.exists():
        path.write_bytes(data)
    return path


def display_name(path):
    name = Path(path).name
    return name.split("_", 1)[-1] if Path(path).parent.name == "uploads" else name


def load_index(path):
    store, key = index_store(), str(path)
    if key not in store:
        with st.status(f"Indexing **{display_name(path)}**…", expanded=True) as status:
            line, started = st.empty(), time.time()
            store[key] = rag.PdfIndex(path, progress=lambda message: line.write(message))
            status.update(label=f"Indexed {display_name(path)} in {time.time() - started:.1f} s",
                          state="complete", expanded=False)
    index = store[key]
    # Indexed while Ollama was still starting (e.g. a fresh Codespace)? Build semantic search once it is up.
    if (rag.EMBED_MODEL and index.vectors is None and index.ready.is_set()
            and not getattr(index, "retried", False) and ollama_models()):
        index.retried = True
        index.ready.clear()
        index.embedded = 0
        threading.Thread(target=index.build_vectors, daemon=True).start()
    return index


def split_answer(text):
    # rag_engine returns "answer\n\nEvidence:\n...\n\nCited PDF pages: 3, 5".
    body, found, pages = text.rpartition("Cited PDF pages:")
    if not found:
        return text.strip(), "", []
    answer, _, evidence = body.partition("\n\nEvidence:\n")
    answer = "\n".join(line for line in answer.splitlines()
                       if not re.fullmatch(r"\s*\[?PDF p\.?\s*[\d, ]+\]?\s*", line))
    return answer.strip(), evidence.strip(), [p.strip() for p in pages.split(",") if p.strip()]


def evidence_phrases(msg):
    # Quoted evidence sentences (citations removed), used to highlight the source text.
    lines = [CITE.sub("", line).strip().strip("-•*\"' ") for line in msg.get("evidence", "").splitlines()]
    return [line for line in lines if len(line) >= 4]


def highlight(text, phrases):
    # HTML-escape the text and wrap each phrase (whitespace-insensitive) in <mark>.
    out = html.escape(re.sub(r"\s+", " ", text))
    for phrase in sorted(set(phrases), key=len, reverse=True):
        words = [re.escape(html.escape(w)) for w in phrase.split()]
        if words:
            out = re.sub(r"\s+".join(words), lambda m: f"<mark>{m.group(0)}</mark>", out, flags=re.I)
    return out


@st.cache_data(max_entries=8, show_spinner=False)
def pdf_pages(path):
    # Plain text of every page (1-based list index + 1), from rag_engine's page-text cache.
    import unicodedata
    return [re.sub(r"\s+", " ", unicodedata.normalize("NFKC", t)).strip() for t in rag.read_pdf_pages(path)]


def page_text(path, page):
    pages = pdf_pages(str(path))
    n = int(page)
    return pages[n - 1] if 0 < n <= len(pages) else ""


STOP = set("""a an and are as at be by did do does for from has have how in is it its of on or that the
this to was were what when where which who why with about into than then there these those they their
much many long often give tell list explain describe say says document pdf""".split())


def has_term(term, words):
    # Exact word, or the same stem: "pay" matches "payments", "trained" matches "train".
    return term in words or (len(term) >= 3 and any(
        w.startswith(term) or (len(w) >= 4 and term.startswith(w)) for w in words))


def extractive_answer(index, question, limit=4):
    """Answer without a language model: the retrieved sentences that best match the question.

    A multi-part question ("..., and when ...?") is split so each part finds its own sentence."""
    vocab, idf = index.vectorizer.vocabulary_, index.vectorizer.idf_
    hits = index.retrieve(question)
    sentences, seen = [], set()
    for rank, (page, text) in enumerate(hits):
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"(])", re.sub(r"\s+", " ", text)):
            sentence = sentence.strip()
            key = sentence.lower()[:80]
            if 30 <= len(sentence) <= 600 and key not in seen:
                seen.add(key)
                sentences.append((rank, page, sentence, set(re.findall(r"[a-z0-9]+", sentence.lower()))))
    parts = [part for part in re.split(r"[?;]|,?\s+and\s+(?=(?:what|when|which|who|how|where|why)\b)|,\s+(?=(?:what|when|which|who|how|where|why)\b)",
                                       question, flags=re.I) if part.strip()]
    chosen = {}
    for part in parts or [question]:
        terms = {w for w in re.findall(r"[a-z0-9]+", part.lower()) if w not in STOP and len(w) > 1}
        if not terms:
            continue
        # A question word the document never uses gets the highest weight: if it is missing, the answer is too.
        weight = {t: float(idf[vocab[t]]) if t in vocab else 2 * float(idf.max()) for t in terms}
        total = sum(weight.values())
        scored = []
        for rank, page, sentence, words in sentences:
            matched = sum(weight[t] for t in terms if has_term(t, words))
            if matched / total >= 0.4:  # enough of this part's important words must appear
                scored.append((matched / total / (1 + 0.1 * rank), page, sentence))
        for score, page, sentence in sorted(scored, key=lambda item: -item[0])[:2]:
            chosen[sentence] = max(score, chosen.get(sentence, (0,))[0]), page
    best = sorted(((score, page, sentence) for sentence, (score, page) in chosen.items()), key=lambda i: -i[0])
    return best[:limit], hits


def stat(col, value, label):
    col.markdown(f"<div class='card stat'><div class='v'>{value}</div><div class='l'>{label}</div></div>",
                 unsafe_allow_html=True)


# ================================================================ rendering
def render_reply(msg, path, show_sources, key):
    if msg.get("error"):
        st.error(msg["content"])
        return
    if msg.get("no_answer"):
        badge = "<span class='pill badge-no'>⚠ Not found in this document</span>"
    elif msg.get("mode") == "extractive":
        badge = "<span class='pill violet'>🔎 Best-matching sentences (no AI model on this server)</span>"
    else:
        badge = "<span class='pill badge-ok'>✓ Grounded in the document</span>"
    pills = "".join(f"<span class='pill'>p. {p}</span>" for p in msg.get("pages", []))
    st.markdown(badge + pills, unsafe_allow_html=True)

    labels = ["Answer"] + (["Evidence"] if msg.get("evidence") else []) + \
             ([f"Sources ({len(msg['excerpts'])})"] if show_sources and msg.get("excerpts") else [])
    views = st.tabs(labels)
    with views[0]:
        st.markdown(msg.get("content") or rag.NO_ANSWER)
    phrases = evidence_phrases(msg)
    if msg.get("evidence"):
        with views[1]:
            for line in msg["evidence"].splitlines():
                if line.strip():
                    st.markdown(f"<div class='quote'>{html.escape(line.strip().lstrip('-•* '))}</div>",
                                unsafe_allow_html=True)
    if show_sources and msg.get("excerpts"):
        with views[-1]:
            for rank, (page, text) in enumerate(msg["excerpts"], start=1):
                cited = " · ✓ cited" if str(page) in msg.get("pages", []) else ""
                snippet = highlight(text[:700], phrases) + ("…" if len(text) > 700 else "")
                st.markdown(f"<div class='card excerpt'><b>#{rank} · Page {page}{cited}</b><br>{snippet}</div>",
                            unsafe_allow_html=True)

    left, right = st.columns([3, 1])
    with left:
        if msg.get("pages") and path:
            with st.popover("📖 Open cited pages"):
                tabs = st.tabs([f"Page {p}" for p in msg["pages"]])
                for tab, p in zip(tabs, msg["pages"]):
                    with tab:
                        text = page_text(path, p)
                        st.markdown(f"<div class='excerpt'>{highlight(text[:4000], phrases)}"
                                    f"{'…' if len(text) > 4000 else ''}</div>", unsafe_allow_html=True)
        if msg.get("meta"):
            st.markdown(f"<div class='meta'>{msg['meta']}</div>", unsafe_allow_html=True)
    with right:
        rating = st.feedback("thumbs", key=f"fb_{key}")
        if rating is not None:
            msg["feedback"] = "up" if rating == 1 else "down"


def as_markdown(messages, doc):
    out = [f"# DocLens session: {doc}", f"_Exported {datetime.now():%Y-%m-%d %H:%M}_", ""]
    for m in messages:
        if m["role"] == "user":
            out += [f"## Q: {m['content']}", ""]
        else:
            out += [m.get("content", ""), ""]
            if m.get("pages"):
                out += [f"**Cited pages:** {', '.join(m['pages'])}", ""]
            if m.get("evidence"):
                out += ["**Evidence:**", m["evidence"], ""]
            if m.get("feedback"):
                out += [f"_Rated: {m['feedback']}_", ""]
    return "\n".join(out)


def as_json(messages, doc):
    keep = ("role", "content", "pages", "evidence", "no_answer", "seconds", "model", "top_k", "feedback")
    return json.dumps({"document": doc, "exported": datetime.now().isoformat(timespec="seconds"),
                       "messages": [{k: m[k] for k in keep if k in m} for m in messages]},
                      indent=1, ensure_ascii=False)


# ================================================================ state
LLM_ONLINE = bool(ollama_models())
st.session_state.setdefault("chats", {})     # document path -> list of messages
st.session_state.setdefault("uploads", {})   # upload hash -> saved path

# ================================================================ sidebar
with st.sidebar:
    st.markdown("### 🔍 DocLens")
    st.caption("Ask questions about your PDFs. Every answer shows its proof.")

    st.markdown("<div class='step'>1 · Add documents</div>", unsafe_allow_html=True)
    for upload in st.file_uploader("Drop one or more PDFs", type=["pdf"], accept_multiple_files=True) or []:
        path = save_upload(upload)
        st.session_state.uploads[str(path)] = path
    library = list(st.session_state.uploads.values()) + sample_pdfs()

    st.markdown("<div class='step'>2 · Choose one</div>", unsafe_allow_html=True)
    pdf_path = None
    if library:
        uploaded = set(st.session_state.uploads)
        choices = {("📄 " if str(p) in uploaded else "🧪 ") + display_name(p): p for p in library}
        pdf_path = choices[st.selectbox("Active document", list(choices), label_visibility="collapsed",
                                        help="📄 = your upload · 🧪 = sample PDF")]
    else:
        st.caption("Upload a PDF above to begin.")

    st.markdown("<div class='step'>3 · Answer settings</div>", unsafe_allow_html=True)
    models = ollama_models()
    if models:
        rag.MODEL = st.selectbox("Model", models, index=models.index(rag.MODEL) if rag.MODEL in models else 0)
        st.caption(f"🟢 Ollama online · embeddings: {rag.EMBED_MODEL or 'off'}")
    else:
        st.info("☁️ **Cloud demo mode.** No AI model runs on this server, so DocLens shows the "
                "best-matching sentences with their pages. For full AI answers, open it in "
                "[GitHub Codespaces](https://codespaces.new/kiransharma2016/rag-in-action?quickstart=1) "
                "or run it locally with Ollama.")
    rag.TOP_K = st.slider("Excerpts per question", 2, 12, DEFAULT_TOP_K,
                          help="More excerpts give the model more context, but answers take longer.")
    show_sources = st.toggle("Show retrieved sources", value=True)

    st.divider()
    if pdf_path and st.button("🗑 Clear this conversation"):
        st.session_state.chats[str(pdf_path)] = []
        st.rerun()
    st.caption("Runs on free open-source models (Llama 3.2, nomic-embed-text) through Ollama. "
               "Your PDFs stay on the machine running DocLens.")

# ================================================================ header
st.markdown("""<div class="brand"><div class="logo">🔍</div><div>
<h1>DocLens</h1><p>Retrieval-augmented question answering over your PDFs: hybrid search,
quoted evidence and page citations, using free open-source models.</p>
</div></div>""", unsafe_allow_html=True)

index = None
status_slot = st.container()  # Fixed slot for indexing progress, so later elements keep their positions.
if pdf_path:
    with status_slot:
        try:
            index = load_index(pdf_path)
        except Exception as error:  # noqa: BLE001
            st.error(f"Could not open the PDF: {error}")
doc_key = str(pdf_path) if pdf_path else ""
messages = st.session_state.chats.setdefault(doc_key, [])

question = st.chat_input("Ask anything about this document…", disabled=index is None)
question = (question or st.session_state.pop("pending", None)) if index else None
if question:
    messages.append({"role": "user", "content": question})

tab_ask, tab_doc, tab_stats, tab_about = st.tabs(["💬 Ask", "📑 Document", "📊 Session", "ℹ️ How it works"])

# ================================================================ ask
with tab_ask:
    if not index:
        st.markdown("<div class='card empty'><div class='big'>📚</div><b>No document open yet</b><br>"
                    "Upload a PDF in the sidebar (or choose a 🧪 sample), wait a moment while it is indexed, "
                    "then type your question in the box at the bottom.</div>", unsafe_allow_html=True)
        cols = st.columns(3)
        for col, (icon, title, text) in zip(cols, [
            ("🔎", "Hybrid search", "Keyword and meaning-based search find the right passages, even in "
                                   "thousands of pages."),
            ("🧾", "Proof with every answer", "Quoted evidence and page numbers you can open and check."),
            ("🔒", "Private and free", "Open-source models run locally. No API keys, no per-question cost.")]):
            col.markdown(f"<div class='card feature'><div style='font-size:1.5rem'>{icon}</div>"
                         f"<h4>{title}</h4><p>{text}</p></div>", unsafe_allow_html=True)
        if ON_CPU_SERVER:
            st.warning("⏳ This demo server has no GPU: an answer can take 1–2 minutes. Ask one question at a time.")
    else:
        mode = index.search_mode() if LLM_ONLINE else "keyword search"
        st.markdown(f"<span class='pill'>📘 {html.escape(display_name(pdf_path))}</span>"
                    f"<span class='pill violet'>🧠 {html.escape(rag.MODEL if LLM_ONLINE else 'cloud demo: no LLM')}</span>"
                    f"<span class='pill'>🔎 {html.escape(mode)}</span>"
                    f"<span class='pill violet'>📄 {len({p for p, _ in index.chunks}):,} pages</span>",
                    unsafe_allow_html=True)
        if LLM_ONLINE and not index.ready.is_set():
            col, btn = st.columns([6, 1])
            col.progress(index.embedded / max(len(index.chunks), 1),
                         text="Preparing semantic search… keyword search already works")
            btn.button("↻", help="Refresh progress")
        doc_qs = [q for q in sample_questions() if q["doc"] == Path(pdf_path).name]
        if doc_qs and not messages:
            st.markdown("**Suggested questions**")
            cols = st.columns(2)
            for n, q in enumerate(doc_qs[:4]):
                if cols[n % 2].button(q["question"], key=f"q{q['id']}", icon="✨", width="stretch"):
                    st.session_state.pending = q["question"]
                    st.rerun()
        elif not messages:
            st.caption("Tip: ask about specific facts, numbers, dates or definitions, e.g. "
                       "“What does the document say about …?”")

    for n, msg in enumerate(messages):
        with st.chat_message(msg["role"], avatar="🙂" if msg["role"] == "user" else "🔍"):
            if msg["role"] == "assistant":
                render_reply(msg, pdf_path, show_sources, key=f"{hashlib.md5(doc_key.encode()).hexdigest()[:8]}_{n}")
            else:
                st.markdown(msg["content"])

    if question:
        with st.chat_message("assistant", avatar="🔍"):
            wait = " (about 1–2 minutes on this server)" if ON_CPU_SERVER else ""
            action = f"asking {rag.MODEL}{wait}" if LLM_ONLINE else "ranking sentences"
            with st.spinner(f"Searching {rag.TOP_K} excerpts and {action}…"):
                started = time.time()
                reply = {"role": "assistant", "model": rag.MODEL if LLM_ONLINE else "none (extractive)",
                         "top_k": rag.TOP_K}
                try:
                    if not LLM_ONLINE:
                        best, hits = extractive_answer(index, question)
                        pages = sorted({str(p) for _, p, _ in best}, key=int)
                        reply.update(
                            mode="extractive", excerpts=hits, pages=pages, no_answer=not best,
                            evidence="\n".join(f"{sentence} [PDF p. {p}]" for _, p, sentence in best),
                            content="\n".join(f"- {sentence.replace('$', chr(92) + '$')} *(p. {p})*"
                                              for _, p, sentence in best))
                    else:
                        text = index.answer(question)
                        answer, evidence, cited = split_answer(text)
                        reply.update(content=answer, evidence=evidence, pages=cited,
                                     no_answer=rag.is_no_answer(text) or not cited)
                        try:
                            reply["excerpts"] = index.retrieve(question)
                        except Exception:  # noqa: BLE001
                            pass
                except Exception as error:  # noqa: BLE001
                    reply.update(content=str(error), error=True)
                reply["seconds"] = round(time.time() - started, 1)
                reply["meta"] = (f"⏱ {reply['seconds']} s · {reply['model']} · top-{rag.TOP_K} · "
                                 f"{index.search_mode()}")
            messages.append(reply)
            render_reply(reply, pdf_path, show_sources,
                         key=f"{hashlib.md5(doc_key.encode()).hexdigest()[:8]}_{len(messages) - 1}")

# ================================================================ document
with tab_doc:
    if not index:
        st.info("Open a document to see its details.")
    else:
        texts = pdf_pages(str(pdf_path))
        pages = [n for n, t in enumerate(texts, start=1) if t]
        c1, c2, c3, c4 = st.columns(4)
        stat(c1, f"{len(pages):,}", "Pages with text")
        stat(c2, f"{len(index.chunks):,}", "Chunks")
        stat(c3, f"{sum(len(t.split()) for t in texts):,}", "Words")
        if not LLM_ONLINE and index.vectors is None:
            stat(c4, "Off", "Semantic index (cloud demo)")
        else:
            ready = 100 if index.vectors is not None else 100 * index.embedded // max(len(index.chunks), 1)
            stat(c4, f"{ready}%", "Semantic index")

        st.markdown("##### 🔦 Find in document")
        term = st.text_input("Find", placeholder="Type a word or phrase, e.g. dividend, attention, governance",
                             label_visibility="collapsed")
        if term.strip():
            pattern = re.compile(re.escape(term.strip()), re.I)
            counts = Counter()
            first = {}
            for p, text in enumerate(texts, start=1):
                found = pattern.findall(text)
                if found:
                    counts[p] = len(found)
                    first[p] = text
            if not counts:
                st.caption(f"“{term}” does not appear in this document.")
            else:
                st.caption(f"“{term}” appears {sum(counts.values())} times on {len(counts)} pages.")
                for p, n in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:12]:
                    text = re.sub(r"\s+", " ", first[p])
                    at = pattern.search(text).start()
                    snippet = text[max(0, at - 160): at + 200]
                    st.markdown(f"<div class='hit'><b>Page {p}</b> · {n}×<br>…{highlight(snippet, [term.strip()])}…"
                                f"</div>", unsafe_allow_html=True)

        st.markdown("##### 📄 Page preview")
        page = st.select_slider("Page", options=pages, value=pages[0]) if len(pages) > 1 else pages[0]
        text = page_text(pdf_path, page)
        st.markdown(f"<div class='card excerpt'>{html.escape(text[:3000])}{'…' if len(text) > 3000 else ''}</div>",
                    unsafe_allow_html=True)

# ================================================================ session
with tab_stats:
    answers = [m for m in messages if m["role"] == "assistant" and not m.get("error")]
    if not answers:
        st.info("Ask a question to see statistics for this conversation.")
    else:
        grounded = sum(not m.get("no_answer") for m in answers)
        times = [m["seconds"] for m in answers if "seconds" in m]
        rated = Counter(m.get("feedback") for m in answers if m.get("feedback"))
        c1, c2, c3, c4 = st.columns(4)
        stat(c1, len(answers), "Questions answered")
        stat(c2, f"{grounded}/{len(answers)}", "Grounded answers")
        stat(c3, f"{sum(times) / len(times):.1f} s" if times else "–", "Average answer time")
        stat(c4, f"👍 {rated['up']} · 👎 {rated['down']}", "Your ratings")
        cited = Counter(p for m in answers for p in m.get("pages", []))
        if len(answers) >= 2:
            import altair as alt
            left, right = st.columns(2)
            with left:
                st.markdown("##### Most-cited pages")
                data = [{"page": f"p. {p}", "citations": n} for p, n in cited.most_common(10)]
                st.altair_chart(alt.Chart(alt.Data(values=data)).mark_bar(color="#14b8a6", cornerRadius=4).encode(
                    x=alt.X("citations:Q", title="Citations", axis=alt.Axis(tickMinStep=1)),
                    y=alt.Y("page:N", sort="-x", title=None)).properties(height=220), width="stretch")
            with right:
                st.markdown("##### Answer time per question")
                data = [{"question": f"Q{n}", "seconds": t, "order": n} for n, t in enumerate(times, start=1)]
                st.altair_chart(alt.Chart(alt.Data(values=data)).mark_bar(color="#a78bfa", cornerRadius=4).encode(
                    x=alt.X("question:N", sort=alt.EncodingSortField("order"), title=None),
                    y=alt.Y("seconds:Q", title="Seconds")).properties(height=220), width="stretch")
        else:
            st.caption("Charts of cited pages and answer times appear after two or more questions.")
        doc = display_name(doc_key)
        e1, e2, _ = st.columns([1, 1, 2])
        e1.download_button("⬇ Markdown", as_markdown(messages, doc), mime="text/markdown",
                           file_name=f"doclens-{datetime.now():%Y%m%d-%H%M}.md", width="stretch")
        e2.download_button("⬇ JSON", as_json(messages, doc), mime="application/json",
                           file_name=f"doclens-{datetime.now():%Y%m%d-%H%M}.json", width="stretch")

# ================================================================ about
with tab_about:
    st.markdown("#### The pipeline")
    st.graphviz_chart("""
digraph G {
  rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fillcolor="#111a2e", color="#14b8a6", fontcolor="#e2e8f0",
        fontname="Helvetica", fontsize=11];
  edge [color="#64748b"];
  pdf [label="PDF"]; chunk [label="Extract and\\nchunk pages"];
  tfidf [label="Keyword index\\n(TF-IDF)"]; emb [label="Meaning index\\n(nomic-embed-text)"];
  q [label="Question", color="#a78bfa"]; rrf [label="Reciprocal\\nrank fusion"];
  llm [label="Local LLM\\n(Llama 3.2)"]; check [label="Citation\\ncheck"]; ans [label="Answer + evidence\\n+ pages", color="#a78bfa"];
  pdf -> chunk -> tfidf; chunk -> emb; q -> tfidf; q -> emb; tfidf -> rrf; emb -> rrf; rrf -> llm -> check -> ans;
}""")
    st.markdown("""
1. **Extract**: page text is read from the PDF and cached, then split into overlapping chunks that remember their page.
2. **Retrieve**: each question is matched two ways, by keywords (TF-IDF) and by meaning (`nomic-embed-text`
   embeddings). Reciprocal rank fusion merges both rankings, so a passage ranked high by either method rises.
3. **Answer**: the top excerpts go to a local open-source model (Llama 3.2 by default, through Ollama) with an
   evidence-first prompt: quote the supporting sentences, then answer from them, citing `[PDF p. N]`.
4. **Check**: citations must point at pages that were actually retrieved. If not, the model gets one chance to
   repair them; otherwise DocLens says it could not find the answer instead of guessing.

#### Why it matters
- **Private**: documents never leave the machine running the app.
- **No per-question cost**: free open-source models, no API keys or licences.
- **Checkable**: every answer shows quoted evidence and the page it came from, one click away.
- **Measured**: `rag-test/run_eval.py` scores the pipeline on 16 questions over 4 very different PDFs.
""")
