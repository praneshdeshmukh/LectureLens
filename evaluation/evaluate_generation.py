"""Run from the project root with python -m evaluation.evaluate_generation."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
METRICS = ("faithfulness", "relevance", "correctness", "citation_accuracy", "citation_coverage")


def validate(dataset):
    if not isinstance(dataset, list) or not dataset:
        raise ValueError("Provide a nonempty JSON list of benchmark questions.")
    seen = set()
    for i, row in enumerate(dataset, 1):
        for key in ("video_id", "question", "reference_answer"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"Row {i} needs {key}. Use dataset_with_answers.json.")
        key = row["video_id"], row["question"].strip()
        if not re.fullmatch(r"[\w-]{11}", key[0], re.ASCII) or key in seen:
            raise ValueError(f"Invalid ID or duplicate question for this video in row {i}.")
        seen.add(key)


def calculate_generation_averages(results):
    averages = {}
    for name in METRICS:
        values = [row[name] for row in results if row.get(name) is not None]
        averages[name] = mean(values) if values else None
    return averages


def save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    temp.replace(path)


def report(rows, total, judge, folder):
    averages = calculate_generation_averages(rows)
    lines = ["# LectureLens generation benchmark", "",
             f"Completed {len(rows)} of {total} questions across {len({r['video_id'] for r in rows})} evaluated videos.",
             f"Automated judge: {judge}. Hybrid top 10, reranked top 3, standard Q&A prompt.",
             "This run excludes routing, corrective retrieval, citation regeneration, summaries and visuals.",
             "", "| Metric | Mean | Scored | N/A |", "|---|---:|---:|---:|"]
    for name, value in averages.items():
        count = sum(row.get(name) is not None for row in rows)
        score = "N/A" if value is None else f"{value:.4f}"
        lines.append(f"| {name} | {score} | {count} | {len(rows)-count} |")
    lines += ["", "Each mean gives equal weight to scored questions. N/A values are excluded.",
              "Coverage counts claims with an in-range citation. Accuracy checks each distinct claim–source pair.",
              "These are model judgments. Inspect the answers and evidence before reporting them."]
    print("\n".join(lines))
    for i, row in enumerate(rows, 1):
        lines += ["", f"## {i}. {row['question']}", "", row["generated_answer"], "",
                  "Reference: " + row["reference_answer"], "",
                  "Chunks in source order: " + str(row["retrieved_chunks"]), "",
                  " · ".join(f"{name} {row[name]:.3f}" if row[name] is not None
                             else f"{name} N/A" for name in METRICS)]
    (folder / "report.md").write_text("\n".join(lines), encoding="utf-8")


def evaluate_generation(dataset, run="baseline", limit=None):
    validate(dataset)
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", run):
        raise ValueError("Use letters, numbers, underscores or hyphens for the run name.")
    from evaluation import generation_metrics as metrics
    from indexing.vector_store import load_index
    from retrieval.sparse_retriever import create_bm25_index
    from retrieval.hybrid_retriever import hybrid_search
    from retrieval.reranker import rerank_chunks
    from generation.context_builder import build_context
    from generation.prompt import build_prompt
    from generation.generator import generate_answer

    folder = HERE / "runs" / run
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "results.json"
    digest = hashlib.sha256(json.dumps(dataset, sort_keys=True).encode())
    digest.update(metrics.JUDGE_MODEL.encode())
    for subdir in ("evaluation", "generation", "retrieval", "indexing"):
        for file in sorted((HERE.parent / subdir).glob("*.py")):
            digest.update(file.read_bytes())
    for video in sorted({q["video_id"] for q in dataset}):
        for name in ("chunks.json", "index.faiss"):
            file = HERE.parent / "data" / video / name
            if file.exists():
                digest.update(file.read_bytes())
    signature = digest.hexdigest()
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
        "signature": signature, "judge": metrics.JUDGE_MODEL, "results": []}
    if state["signature"] != signature:
        raise ValueError("Inputs or code changed. Choose a new run, e.g. --run baseline2")
    rows = state["results"]
    current = None
    for i, row in enumerate(dataset[:limit], 1):
        if i <= len(rows):
            continue
        video, question = row["video_id"], row["question"]
        print(f"[{i}/{len(dataset)}] {question}", flush=True)
        if current != video:
            index, chunks = load_index(video)
            bm25 = create_bm25_index(chunks)
            current = video
        candidates = hybrid_search(question, index, bm25, chunks, candidate_k=10, top_k=10)
        sources = rerank_chunks(question, candidates, top_k=3)
        if not sources:
            raise ValueError(f"No retrieved chunks for question {i}. Check the index.")
        context = build_context(sources)
        answer = generate_answer(build_prompt(question, context)).strip()
        answer = re.sub(r"(\[Source \d+\])\(https?://[^)]+\)", r"\1", answer)
        clean = re.sub(r"\[Source \d+\]", "", answer).strip()
        if not clean:
            raise ValueError(f"Empty answer at question {i}.")
        record = dict(row, generated_answer=answer, retrieved_chunks=[s["chunk_id"] for s in sources],
                      context=context)
        record["faithfulness"] = metrics.calculate_faithfulness(clean, context)
        record["relevance"] = metrics.calculate_relevance(question, clean)
        record["correctness"] = metrics.calculate_correctness(question, clean, row["reference_answer"])
        record.update(metrics.calculate_citation_metrics(answer, sources))
        rows.append(record)
        save(path, state)
    report(rows, len(dataset), metrics.JUDGE_MODEL, folder)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=HERE / "dataset_with_answers.json")
    parser.add_argument("--run", default="baseline")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    dataset = json.loads(args.dataset.read_text(encoding="utf-8-sig"))
    validate(dataset)
    if args.check:
        print(f"Validated {len(dataset)} questions with references.")
    else:
        evaluate_generation(dataset, args.run, args.limit)
