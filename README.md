# RAG in Action: DocLens

**Ask questions about your PDFs and get answers with quoted evidence and page citations.**
DocLens is a small, complete retrieval-augmented generation (RAG) app. It runs on free open-source models, so there are no API keys and no per-question cost, and your documents stay on the machine that runs it.

## Three ways to use it

| You want to… | Go here | What you get |
|---|---|---|
| **Just see it** (nothing to install) | **[rag-in-action-doclens.streamlit.app](https://rag-in-action-doclens.streamlit.app)** | Free hosting. If it has not been used for a while, click **Yes, get this app back up** and wait a minute. Upload a PDF or pick a sample and ask. This free server has no AI model, so it shows the **best-matching sentences with their pages** (instant, retrieval only). |
| **Try the full AI answers** in your browser | [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/kiransharma2016/rag-in-action?quickstart=1) | Your own cloud computer with Ollama, Llama 3.2 and the full pipeline: written answers with quoted evidence and checked citations. Steps below. |
| **Play with the code** | `git clone https://github.com/kiransharma2016/rag-in-action.git` | Run it on your own computer (steps below), or edit it in a Codespace. |

![DocLens demo: pick a PDF, ask, check the sources and the cited page, search the document](docs/doclens-demo.gif)

*The demo above is the free Streamlit Cloud version (best-matching sentences). With Ollama (Codespaces or your own computer) DocLens writes a full answer:*

![DocLens answering a question with a page citation](docs/ask.jpg)

---

## What it does

| Feature | What you get |
|---|---|
| **Hybrid search** | Each question is matched by keywords (TF-IDF) *and* by meaning (`nomic-embed-text` embeddings); reciprocal rank fusion merges both rankings. |
| **Proof with every answer** | A ✓ *Grounded* badge, page pills, the quoted evidence, and the ranked source excerpts the model saw. |
| **Open cited pages** | One click opens the full text of each cited page with the evidence sentence highlighted. |
| **Honest "not found"** | If no retrieved page supports an answer, DocLens says so instead of guessing. |
| **Document library** | Upload several PDFs and switch between them; each document keeps its own conversation. |
| **Find in document** | Instant keyword search across every page, with counts and highlighted snippets (no AI needed). |
| **Session dashboard** | Questions answered, grounded rate, average answer time, most-cited pages, 👍/👎 ratings. |
| **Export** | Download the conversation as Markdown or JSON (answers, pages, evidence, timings, ratings). |
| **Tunable retrieval** | Pick the model and the number of excerpts per question from the sidebar. |
| **Measured** | `rag-test/run_eval.py` scores the pipeline on 16 checked questions over 4 very different PDFs. |

| Sources the model saw | Find in document | Session dashboard |
|---|---|---|
| ![Sources](docs/sources.jpg) | ![Find](docs/find.jpg) | ![Session](docs/session.jpg) |

---

## Try it in GitHub Codespaces (no installation)

A **Codespace** is a computer in the cloud that GitHub starts for you. It opens in your browser, and this repository already tells it what to install. A free GitHub account includes monthly free Codespaces hours.

1. **Sign in** to [github.com](https://github.com) (create a free account if you don't have one).
2. Click the **Open in GitHub Codespaces** badge above, or on this page click the green **Code** button → **Codespaces** tab → **Create codespace on main**.
3. **Wait 5–8 minutes the first time.** A browser editor (VS Code) opens and the setup installs Python packages, Ollama, the two open-source models and two sample PDFs. You can watch the progress in the terminal at the bottom.
4. If VS Code asks *"Do you trust the authors of the files in this folder?"*, click **Yes, I trust the authors**.
5. When setup finishes, open the **Ports** tab (next to *Terminal*). On the row for port **8501** (*DocLens web app*), click the **globe icon** (🌐 Open in Browser). DocLens opens in a new tab.
6. **If you see "502 Bad Gateway"** or nothing loads, the app is not running yet. In the terminal, type `bash .devcontainer/start.sh`, press Enter, wait for *"DocLens running on port 8501"*, then refresh the page.
7. *(Optional)* To share your running copy with someone, right-click port 8501 in the **Ports** tab → **Port Visibility** → **Public**, and send them the address.
8. **When you are done**, stop the Codespace so it does not use your free hours: go to [github.com/codespaces](https://github.com/codespaces), click **⋯** next to it, then **Stop codespace** (or **Delete**).

## Ask your first question, step by step

1. **Get a PDF.** Use one of your own (a report, a manual, a policy, a research paper), or download a sample:
   [Attention Is All You Need](https://arxiv.org/pdf/1706.03762v7) ·
   [Berkshire Hathaway 2024 letter](https://www.berkshirehathaway.com/letters/2024ltr.pdf) ·
   [NIST AI Risk Management Framework](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf).
   The PDF needs real text: scanned images need OCR first.
2. **Upload it.** In the left sidebar under **1 · Add documents**, click **Upload** (or drag the file onto the box). You can add several.
   *Shortcut:* in a Codespace the samples are already there. Pick one marked 🧪 under **2 · Choose one**.
3. **Wait for indexing.** A status box shows *Indexing…* then *Indexed … in N s*. Keyword search works immediately; semantic search finishes in the background (a progress bar shows it).
4. **Ask.** Type a question in the box at the bottom and press Enter, or click a ✨ suggested question. Specific questions work best: facts, numbers, dates, names, definitions.
5. **Wait for the answer.** A few seconds on a laptop with a GPU, up to 1–2 minutes on the free Codespace CPU.
6. **Check the proof.** Look for the ✓ *Grounded* badge and page pills. Open the **Evidence** and **Sources** tabs, or click **📖 Open cited pages** to read the page with the evidence highlighted.
7. **Keep going.** Ask follow-up questions, search words in the **📑 Document** tab, rate answers with 👍/👎, and export the session from the **📊 Session** tab.

**Tip:** if DocLens says *"I couldn't find the answer in the PDF"*, rephrase with words the document is likely to use, or raise **Excerpts per question** in the sidebar.

---

## Run it on your own computer

You need **Python 3.10+** and **[Ollama](https://ollama.com/download)**.

```bash
git clone https://github.com/kiransharma2016/rag-in-action.git
cd rag-in-action
pip install -r requirements.txt          # Windows: py -m pip install -r requirements.txt
ollama pull llama3.2
ollama pull nomic-embed-text
```

Then start it (Ollama must be running):

| System | Command |
|---|---|
| Windows | double-click `run_local.bat`, or `py -m streamlit run streamlit_app.py` |
| macOS / Linux | `./run_local.sh`, or `python3 -m streamlit run streamlit_app.py` |

Your browser opens at http://localhost:8501. Any chat model you have pulled in Ollama (for example `qwen2.5:3b`) appears in the **Model** list.

---

## How it works

![Pipeline](docs/pipeline.jpg)

1. **Extract**: page text is read with `pypdf` and cached, then split into 220-word chunks (40-word overlap) that remember their page.
2. **Retrieve**: TF-IDF (word and word-pair) scores and `nomic-embed-text` cosine scores are combined with reciprocal rank fusion (k = 60).
3. **Answer**: the top excerpts, each labelled `[PDF p. N]`, go to Llama 3.2 through Ollama with an evidence-first prompt: copy the supporting sentences, then answer from them.
4. **Check**: every citation must point at a retrieved page. A wrong or missing citation gets one repair attempt; if it still fails, the answer becomes *"I couldn't find the answer in the PDF."*

## Evaluation

`rag-test/` holds 16 checked questions over 4 PDFs: a research paper, a shareholder letter, a NIST standard and the 3,523-page Amazon EKS User Guide. The questions cover fact, multi-part, multi-hop, needle-in-a-haystack, conflicting-value and negative types.

```bash
python rag-test/run_eval.py     # put the PDFs in the repository folder first (see rag-test/README.md)
```

Result with `llama3.2` + `nomic-embed-text`: **15/16 (93.8%)**. The first version of the pipeline scored 9/16 (56%) on the same set. Details: `rag-test/README.md` and `rag-test/results/`.

## Project layout

| Path | What it is |
|---|---|
| `streamlit_app.py` | The DocLens web interface |
| `rag_engine.py` | Retrieval and answering: PDF reading, chunking, hybrid search, prompt, citation check (also contains a small desktop UI) |
| `rag-test/` | Question set, evaluation script and results |
| `.devcontainer/` | Codespaces setup: installs packages, Ollama, models and sample PDFs, then starts the app |
| `.streamlit/config.toml` | Dark theme |
| `run_local.bat`, `run_local.sh` | One-step local start |
| `docs/` | Screenshots |

## Limitations

- Answers come from one document at a time.
- Scanned PDFs need OCR first: DocLens reads the text layer only.
- Small local models can still misread tables. That is why the evidence and pages are always shown for checking.
- On a CPU-only machine an answer takes up to 1–2 minutes; a GPU makes it a few seconds.

---

*Prepared with the help of Claude Code.*
