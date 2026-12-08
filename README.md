# AI Study & Knowledge Assistant

Skill Nexis, Generative AI & LLM Development, Week 4 (Assignment 4 and Major Project).

A Gradio app that answers questions from course notes, with document and page references.

## Features

- Loads three sample documents (DBMS, Operating Systems, Computer Networks) and your own PDFs
- Chat with follow-up questions, searching all documents or one
- Answers cite document name and page
- Document summary and five practice questions
- Declines when the documents do not contain the answer
- Rejects non-PDF, damaged, scanned, oversized (over 10 MB) and duplicate uploads
- 20-question evaluation with a misleading-instruction test

## Setup (Python 3.11 to 3.13)

```powershell
py -m pip install -r requirements.txt
$env:GEMINI_API_KEY="your-key"
```

On macOS or Linux use `python3` and `export GEMINI_API_KEY="your-key"`.

## Run

```powershell
py app.py          # open http://127.0.0.1:7860
py evaluate.py     # writes results/evaluation_report.md
```

The first run downloads the embedding model (about 23 MB). To use another Gemini model,
set `GEMINI_MODEL`.

## How it works

PDF text → 120-word chunks tagged with document and page → local `all-MiniLM-L6-v2`
embeddings → top 5 passages by cosine similarity → Gemini answers from those passages only →
references are built from the passages it cites.

- **Chat history:** earlier questions help resolve words like "it" but are never used as
  evidence. Changing the document scope clears the chat so sources do not mix.
- **Unsupported questions:** the assistant declines if similarity is very low, the model
  finds no answer, or the answer cites no retrieved passage.
- **Misleading instructions:** the prompts tell the model to treat document text as data.
  This lowers the risk but cannot guarantee it.

## Project files

| Path | Purpose |
|---|---|
| `app.py` | Gradio interface |
| `assistant.py` | Library, answering, summary, practice questions |
| `retrieval.py` | Text extraction, chunking, embeddings |
| `evaluate.py` | 20-question evaluation |
| `documents/` | Sample notes |
| `tests/` | Test set and misleading-instruction PDF |
| `results/` | Retrieval check and evaluation report |

## Demonstration

Add your video link here.

## Limitations

- Only text-based PDFs.
- Documents are kept in memory and reloaded each session.
- Summaries and practice questions use at most the first 60,000 characters.
- The sample documents are short, so the evaluation is a small test.
