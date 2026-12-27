# FinBase Customer Support Assistant (RAG)

Answers questions from six FinBase policy PDFs, with citations.

## Architecture
```mermaid
flowchart LR
  P[6 PDFs] --> I[ingest.py: clean, section chunks, dedupe] --> E[bge-small embeddings] --> C[(ChromaDB, cosine)]
  U[Web UI] --> A[FastAPI] --> R[Rewrite follow-up] --> C --> G[Gemini, grounded prompt] --> U
```

## Run
    python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env        # add your key
    python ingest.py data chunks.jsonl
    python vector_store.py
    uvicorn app:app --reload    # http://127.0.0.1:8000  (API docs: /docs)

## Design choices
- PyMuPDF with table rows kept together with their column names.
- One chunk per section or FAQ entry; long sections split; repeated text removed per document.
- Citations come from chunk metadata, not from section numbers written inside FAQ text.
- fastembed (ONNX) instead of PyTorch, to use less memory when deployed.

## API
`POST /api/chat` with `{"question": "...", "history": [{"question": "...", "answer": "..."}]}`
returns `{"answer": "...", "sources": [{"id", "document", "page", "section", "text"}]}`

## Evaluation
`python evaluate.py` (20 questions, 4 unanswerable). Results: _paste your real output here_.

## Data issues found
- Loan FAQ cites Section 4.2 for foreclosure; the rule is in 6.2.
- Stamp duty is Rs 150-400 in one place and Rs 150-350 in another.
- Delay compensation starts after T+2 in one section and T+5 in another for some transaction types.
- Two malformed amounts (5,00,0 and 1,00,0).

## Limitations
Some tables split across pages extract imperfectly. English only. Chat history is kept in the browser.

## Live Demo
[FinBase Support Assistant](https://finbase-assistant-d5u3.onrender.com/)

## Evaluation Results

- Document Hit@5: 16/16
- Document MRR: 1.00
- Answer Keyword Check: 14/16
- Citation from Expected File: 12/16
- Correct Abstention: 4/4