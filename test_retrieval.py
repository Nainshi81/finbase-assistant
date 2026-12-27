"""Does the right chunk come back? Run after building the index."""
from vector_store import search

# question, expected file, text the right chunk must contain
TESTS = [
    ("What is the minimum fixed deposit amount?", "sample_1.pdf", "₹1,000"),
    ("Can I trade bitcoin on FinBase?", "sample_1.pdf", "Cryptocurrency"),
    ("How long until a failed UPI payment is returned?", "sample_2.pdf", "T+2"),
    ("What is my UPI limit right after changing my PIN?", "sample_2.pdf", "₹5,000"),
    ("What cashback does the Neo card give?", "sample_3.pdf", "1.0%"),
    ("Is there a minimum balance in the savings account?", "sample_4.pdf", "zero"),
    ("What do I pay to close my loan after 18 months?", "sample_5.pdf", "3%"),
    ("Which documents are accepted for KYC?", "sample_6.pdf", "Voter ID"),
]

hits, rr = 0, 0.0
for question, source, needle in TESTS:
    results = search(question)
    rank = next((i for i, h in enumerate(results, 1)
                 if h["source"] == source and needle.lower() in h["text"].lower()), 0)
    hits += rank > 0
    rr += 1 / rank if rank else 0
    print(f"{'PASS' if rank else 'FAIL'} rank={rank} score={results[0]['score']:.4f} {question}")
print(f"Hit@4: {hits}/{len(TESTS)}  MRR: {rr / len(TESTS):.2f}")
