"""PDF text extraction, chunking and local embeddings."""
import os
from functools import lru_cache

import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download
from pypdf import PdfReader
from tokenizers import Tokenizer

EMBED_REPO = "Xenova/all-MiniLM-L6-v2"
CHUNK_WORDS, OVERLAP_WORDS = 120, 30


def extract_pages(pdf_path):
    """Return [(page_number, text)], with page numbers starting at 1."""
    pages = []
    for number, page in enumerate(PdfReader(pdf_path).pages, start=1):
        text = " ".join((page.extract_text() or "").split())
        if text:
            pages.append((number, text))
    if not pages:
        raise ValueError("No text found. Use a text-based PDF, not a scanned image.")
    return pages


def make_chunks(pages, size=CHUNK_WORDS, overlap=OVERLAP_WORDS):
    """Split each page into overlapping word windows. A chunk never crosses pages."""
    chunks = []
    for page, text in pages:
        words = text.split()
        for start in range(0, len(words), size - overlap):
            chunks.append({"page": page, "text": " ".join(words[start:start + size])})
            if start + size >= len(words):
                break
    return chunks


@lru_cache(maxsize=1)
def _embedder():
    local = os.getenv("EMBED_MODEL_DIR")

    def fetch(name):
        return os.path.join(local, name) if local else hf_hub_download(EMBED_REPO, name)

    tokenizer = Tokenizer.from_file(fetch("tokenizer.json"))
    tokenizer.enable_truncation(max_length=256)
    tokenizer.no_padding()
    session = ort.InferenceSession(fetch("onnx/model_quantized.onnx"),
                                   providers=["CPUExecutionProvider"])
    return tokenizer, session


def embed(texts):
    """Mean-pooled, L2-normalised sentence embeddings (one row per text)."""
    tokenizer, session = _embedder()
    wanted = {i.name for i in session.get_inputs()}
    vectors = []
    for text in texts:
        enc = tokenizer.encode(text)
        feed = {
            "input_ids": np.array([enc.ids], dtype=np.int64),
            "attention_mask": np.array([enc.attention_mask], dtype=np.int64),
            "token_type_ids": np.array([enc.type_ids], dtype=np.int64),
        }
        hidden = session.run(None, {k: v for k, v in feed.items() if k in wanted})[0][0]
        vector = hidden.mean(axis=0)
        vectors.append(vector / np.linalg.norm(vector))
    return np.array(vectors)
