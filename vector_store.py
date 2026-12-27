"""Build the Chroma index from chunks.jsonl and search it.
Run:  python vector_store.py            (build)
      python vector_store.py "question" (search)
"""
import json, math, re, sys
from collections import Counter
import chromadb
from fastembed import TextEmbedding

MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
TOPIC = {"sample_1": "Fixed deposits and wealth", "sample_2": "UPI payments and refunds",
         "sample_3": "Credit cards", "sample_4": "Savings account",
         "sample_5": "Personal loans", "sample_6": "KYC and security"}

model = TextEmbedding(MODEL, cache_dir="models")

def embed(texts):
    return [v.tolist() for v in model.embed(texts, batch_size=8)]

client = chromadb.PersistentClient(path="vector_store")

def build(path="chunks.jsonl"):
    with open(path, encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    if "finbase" in [getattr(c, "name", c) for c in client.list_collections()]:
        client.delete_collection("finbase")   # rebuild, so nothing is indexed twice
    col = client.create_collection("finbase", metadata={"hnsw:space": "cosine"})
    texts = [f"{TOPIC[c['source'][:-4]]}\n{c['text']}" for c in chunks]
    col.add(
        ids=[f"chunk_{i:04d}" for i in range(len(chunks))],
        documents=[c["text"] for c in chunks],
        embeddings=embed(texts),
        metadatas=[{k: c[k] or "" for k in ("source", "page", "section", "type", "clause")}
                   for c in chunks],
    )
    print(col.count(), "chunks indexed")

STOP = set("a an the is are was do does i my me you your of to in on for and or what how when can with it".split())

def words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower().replace(",", "")) if w not in STOP]

def bm25(question, docs):
    """Keyword ranking: finds exact terms (U69, CIBIL, Neo) that embeddings can miss."""
    toks = [Counter(words(d)) for d in docs]
    avg = sum(sum(t.values()) for t in toks) / len(toks)
    scores = [0.0] * len(docs)
    for w in set(words(question)):
        n = sum(w in t for t in toks)
        idf = math.log(1 + (len(docs) - n + 0.5) / (n + 0.5))
        for i, t in enumerate(toks):
            scores[i] += idf * t[w] * 2.5 / (t[w] + 1.5 * (0.25 + 0.75 * sum(t.values()) / avg))
    return [i for i in sorted(range(len(docs)), key=lambda i: -scores[i]) if scores[i] > 0]

def search(question, k=4):
    """Hybrid search: merge vector and keyword rankings (reciprocal rank fusion)."""
    question = re.sub(r"\bFDs?\b", "fixed deposit (FD)", question, flags=re.I)
    col = client.get_collection("finbase")
    data = col.get(include=["documents", "metadatas"])
    ids, docs, metas = data["ids"], data["documents"], data["metadatas"]
    vector = col.query(query_embeddings=embed([QUERY_PREFIX + question]), n_results=20)["ids"][0]
    keyword = [ids[i] for i in bm25(question, [f"{TOPIC[m['source'][:-4]]} {d}"
                                               for d, m in zip(docs, metas)])[:20]]
    score = Counter()
    for ranking in (vector, keyword):
        for rank, cid in enumerate(ranking, 1):
            score[cid] += 1 / (60 + rank)
    at = {cid: i for i, cid in enumerate(ids)}
    return [{"text": docs[at[c]], "score": round(v, 4), **metas[at[c]]} for c, v in score.most_common(k)]

if __name__ == "__main__":
    if len(sys.argv) == 1:
        build()
    else:
        for hit in search(sys.argv[1]):
            print(f"{hit['score']:.4f} {hit['source']} p{hit['page']} {hit['section']}")
            print("   ", hit["text"][:150].replace("\n", " "))