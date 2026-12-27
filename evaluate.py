"""Evaluation: retrieval, answer, citation and abstention. Writes results.csv."""
import csv, time
from app import NOT_FOUND, answer

# question, expected file (None = unanswerable), text the answer must contain
TESTS = [
 ("What is the minimum fixed deposit amount?", "sample_1", "1,000"),
 ("What rate does a senior citizen get on a 1 year FD?", "sample_1", "8.00"),
 ("What is the penalty for breaking an FD early?", "sample_1", "1.00%"),
 ("Can I trade bitcoin on FinBase?", "sample_1", "not"),
 ("How long until a failed UPI payment is returned?", "sample_2", "T+2"),
 ("What is my UPI limit right after changing my PIN?", "sample_2", "5,000"),
 ("Can I cancel a completed UPI payment?", "sample_2", "irrevocable"),
 ("What cashback does the Neo card give?", "sample_3", "1"),
 ("Is there a minimum balance in the savings account?", "sample_4", "zero"),
 ("What interest do I earn on savings above 10 lakh?", "sample_4", "7.00"),
 ("What does a physical debit card cost?", "sample_4", "199"),
 ("What do I pay to close my loan after 18 months?", "sample_5", "3%"),
 ("What is the stamp duty on a personal loan?", "sample_5", "150"),
 ("Which documents are accepted for KYC?", "sample_6", "Voter"),
 ("What are the Video KYC timings?", "sample_6", "9:00"),
 ("I reported fraud after 5 days. What is my liability?", "sample_6", "5,000"),
 ("Does FinBase offer a 30-year home loan?", None, ""),
 ("What is today's gold price?", None, ""),
 ("Do you offer car insurance?", None, ""),
 ("Who is the CEO of FinBase?", None, ""),
]

rows = []
for question, source, needle in TESTS:
    r = answer(question)
    abstained = NOT_FOUND.lower() in r["answer"].lower()
    if source:
        rank = next((i for i, h in enumerate(r["retrieved"], 1) if h["source"].startswith(source)), 0)
        cited = any(s["document"].startswith(source) for s in r["sources"])
        correct = needle.lower().replace(" ", "") in r["answer"].lower().replace(" ", "") and not abstained
    else:
        rank, cited, correct = 0, None, abstained
    rows.append({"question": question, "answerable": bool(source), "rank": rank,
                 "cited": cited, "correct": correct, "answer": r["answer"]})
    print("PASS" if correct else "FAIL", question)
    time.sleep(13)                      # stay under free-tier rate limits

with open("results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
a = [x for x in rows if x["answerable"]]; u = [x for x in rows if not x["answerable"]]
print(f"Document hit@5: {sum(x['rank'] > 0 for x in a)}/{len(a)}")
print(f"Document MRR: {sum(1 / x['rank'] for x in a if x['rank']) / len(a):.2f}")
print(f"Answer keyword check: {sum(x['correct'] for x in a)}/{len(a)}")
print(f"Citation from expected file: {sum(x['cited'] for x in a)}/{len(a)}")
print(f"Correct abstention: {sum(x['correct'] for x in u)}/{len(u)}")
