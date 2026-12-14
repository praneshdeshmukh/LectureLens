"""Run from LectureLens with python -m evaluation.evaluate_corrective.
Single-lecture conceptual QA benchmark. Labels are provisional until reviewed.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
VIDEO = "eMlx5fFNoYc"
DEFAULTS = [
    ("What is self-attention?", True),
    ("What is masking?", True),
    ("What is multi-head attention?", True),
    ("What are query vectors?", True),
    ("What is the purpose of value vectors?", True),
    ("Why do we hide future words during training?", True),
    ("How does a model decide which words are important?", True),
    ("Why does the same word have different meanings in different sentences?", True),
    ("What is binary search?", False),
    ("How does K-means clustering work?", False),
    ("Explain the working of Dijkstra's algorithm.", False),
    ("What is database normalization?", False),
]


def load_questions():
    path = HERE / "corrective_dataset.json"
    if path.exists():
        rows = json.loads(path.read_text(encoding="utf-8-sig"))
    else:
        rows = [dict(question=q, answerable=a) for q, a in DEFAULTS]
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty list of questions.")
    for row in rows:
        if (not isinstance(row, dict) or type(row.get("answerable")) is not bool
                or not isinstance(row.get("question"), str) or not row["question"].strip()
                or row.get("video_id", VIDEO) != VIDEO):
            raise ValueError(f"Invalid row for {VIDEO}: {row}")
    return rows


def decide(question, chunks):
    """Mirror main.py's generation policy, with at most one retry."""
    from generation.context_builder import build_context
    from generation.prompt import build_prompt
    from generation.generator import generate_answer, regenerate_answer
    from generation.citations import validate_citations

    result = dict(chunk_ids=[int(c["chunk_id"]) for c in chunks],
                  answered=False, reason="no_evidence", attempts=[])
    if not chunks:
        return result

    prompt = build_prompt(question, build_context(chunks))
    for generate in (generate_answer, regenerate_answer):
        answer = generate(prompt).strip()
        result["attempts"].append(answer)
        valid, invalid = validate_citations(answer, chunks)
        if answer.lower().startswith("i could not find enough information"):
            result["reason"] = "model_refusal"
        elif not valid or invalid:
            result["reason"] = "citation_failure"
        else:
            result.update(answered=True, reason="accepted")
            break
    return result


def metrics(rows, method):
    positive = [r for r in rows if r["answerable"]]
    negative = [r for r in rows if not r["answerable"]]
    missed = sum(not r[method]["answered"] for r in positive)
    extra = sum(r[method]["answered"] for r in negative)
    return {
        "False refusal rate": (missed, len(positive)),
        "Out-of-scope answer rate": (extra, len(negative)),
        "Decision accuracy": (len(rows) - missed - extra, len(rows)),
    }


def main():
    from indexing.vector_store import load_index
    from retrieval.sparse_retriever import create_bm25_index
    from retrieval.hybrid_retriever import hybrid_search
    from retrieval.reranker import rerank_chunks
    from corrective.corrective_retriever import corrective_retrieval

    questions = load_questions()
    index, chunks = load_index(VIDEO)
    bm25 = create_bm25_index(chunks)
    rows = []
    output = HERE / "corrective_results.json"

    for i, item in enumerate(questions, 1):
        q = item["question"]
        print(f"\n[{i}/{len(questions)}] {q}", flush=True)
        candidates = hybrid_search(q, index, bm25, chunks, candidate_k=10, top_k=10)
        initial = rerank_chunks(q, candidates, top_k=3)
        baseline = decide(q, initial)
        final = corrective_retrieval(q, [c.copy() for c in initial], index, bm25, chunks)

        # Same ordered evidence means the same prompt. Reuse the exact answer
        # to avoid counting sampling variation as a retrieval improvement.
        unchanged = final == initial
        corrective = baseline if unchanged else decide(q, final)
        rows.append(dict(question=q, answerable=item["answerable"],
                         baseline=baseline, corrective=corrective, reused=unchanged))
        print("Baseline:", baseline["reason"], "| Corrective:", corrective["reason"])
        report = dict(video_id=VIDEO, total=len(questions), completed=i, rows=rows)
        output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    for method in ("baseline", "corrective"):
        print("\n" + method.upper())
        for name, (count, total) in metrics(rows, method).items():
            value = f"{count}/{total} ({count/total:.1%})" if total else "N/A"
            print(f"{name}: {value}")
    print("\nChanged decisions")
    changed = 0
    for row in rows:
        if row["baseline"]["answered"] != row["corrective"]["answered"]:
            changed += 1
            better = row["corrective"]["answered"] == row["answerable"]
            print("Improved" if better else "Regressed", "-", row["question"])
    if not changed:
        print("None")
    print("Review answers and source IDs in", output)


if __name__ == "__main__":
    main()
