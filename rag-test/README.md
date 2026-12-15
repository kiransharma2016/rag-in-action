# RAG test set: 4 PDFs, 16 questions

A small, checked question set for testing a retrieval-augmented generation (RAG) pipeline on four very different PDFs.

## The documents

All four are US government (NIST) publications, so they are public domain and free to reuse. They are not stored in this repository: the app and the Codespace download them from nvlpubs.nist.gov.

| File | What it is | Size | Why it's a good test |
|---|---|---|---|
| [`NIST.SP.800-207.pdf`](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf) | Zero Trust Architecture (SP 800-207, Aug 2020) | 59 pages | Technical prose; defined components and approaches spread over several sections |
| [`NIST.CSWP.29.pdf`](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf) | Cybersecurity Framework 2.0 (CSWP 29, Feb 2024) | 32 pages | Short framework; lists, figures and a glossary that repeat the same terms |
| [`NIST.AI.100-1.pdf`](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf) | AI Risk Management Framework 1.0 (AI 100-1, Jan 2023) | 48 pages | Structured standard; lists, figures, front matter; printed page ≠ PDF page |
| [`NIST.SP.800-53r5.pdf`](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf) | Security and Privacy Controls (SP 800-53 Rev. 5) | 492 pages | Large catalogue of near-identical control entries; finding the "needle" is hard |

To run the test, put the four PDFs in the repository root (`.devcontainer/setup.sh` shows the download commands).

## Files in this folder

| File | Use |
|---|---|
| `questions.md` | Human-readable: question, expected answer, source page, keywords that must be in the answer |
| `questions.json` | The same 16 questions in JSON for automated scoring (`id`, `doc`, `type`, `question`, `answer`, `must_contain`, `pages`) |
| `README.md` | This file |

## Question types

Each document has 4 questions, mixing these types:

| Type | What it tests |
|---|---|
| **fact** | Can retrieval find one chunk with one fact? |
| **multi-part** | Can the answer combine several facts from nearby text? |
| **multi-hop** | Does retrieval bring back chunks from two or more pages/sections? |
| **needle** | One small fact in a large document (SP 800-53 especially) |
| **negative** | Can the system say what the document does *not* do (Q1.4, Q2.3, Q3.3)? |

## How to run a test

1. Index the four PDFs with your pipeline (chunking, embeddings, vector store).
2. Send each `question` from `questions.json` to the pipeline.
3. Score each answer:
   - **Correct**: contains every term in `must_contain` (case-insensitive) and nothing contradicts `answer`.
   - **Partial**: some of the `must_contain` terms.
   - **Wrong / hallucinated**: states something not in the document.
4. Also score **retrieval**: did the retrieved chunks come from the pages listed in `pages`? This tells you whether a wrong answer was a retrieval miss or a generation miss.

Minimal scoring sketch (Python):

```python
import json
qs = json.load(open("questions.json", encoding="utf-8"))
def score(answer, q):
    hits = [t for t in q["must_contain"] if t.lower() in answer.lower()]
    return len(hits) / len(q["must_contain"])
# for q in qs: print(q["id"], score(my_rag(q["question"]), q))
```

## Things to watch for

- **Page numbers.** `pages` are PDF page numbers (what a viewer shows). SP 800-207 prints page = PDF page − 9; AI 100-1 and SP 800-53 also print different numbers.
- **Q2.1 (six Functions).** The names appear many times (glossary, figures, tables). A good answer lists all six and says Govern is at the center.
- **Q4.3 and Q4.4 (needles).** SP 800-53 has hundreds of controls written in the same pattern ("Control: … Discussion: …"). Retrieval must find the one control asked about.
- **Q1.3 (multi-hop).** The three approaches are in three subsections over pages 20–22.

## How the answers were checked

Text was extracted with `pypdf` (the same library the app uses), and every expected answer was matched to the exact sentence on the page listed. No answer comes from memory.

## Automated run (added)

`python rag-test\run_eval.py` runs all 16 questions through `rag_engine.py` and saves `results\results-<model>.json`. A question passes when the reply contains every `must_contain` term. Matching ignores case and treats "&" as "and". An optional `accept` field in `questions.json` lists equivalent phrasings that also pass, for example "does not set" for "not prescribe". Latest result (December 2026, NIST set): llama3.2 15/16 (93.8%); Q1.3 failed because retrieval returned the section introduction but not the three subsections that list the approaches. See the main `README.md`.
