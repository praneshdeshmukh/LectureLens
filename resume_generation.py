"""Run from the project root with python resume_generation.py."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent / "evaluation"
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
    failed = [str(i) for i, row in enumerate(rows, 1) if row.get("judge_errors")]
    lines.append("Judge errors requiring review (question numbers): " + (", ".join(failed) or "none"))
    for i, row in enumerate(rows, 1):
        lines += ["", f"## {i}. {row['question']}", "", row["generated_answer"], "",
                  "Reference: " + row["reference_answer"], "",
                  "Chunks in source order: " + str(row["retrieved_chunks"]), "",
                  " · ".join(f"{name} {row[name]:.3f}" if row[name] is not None
                             else f"{name} N/A" for name in METRICS)]
    (folder / "report.md").write_text("\n".join(lines), encoding="utf-8")


def retry_citations(metrics, answer, sources):
    # This single-process runner restores the original prompt even on errors.
    original = metrics.citation_extraction_prompt
    labels = sorted({int(n) for n in re.findall(r"\[Source (\d+)\]", answer)})

    def explicit(text):
        return (original(text) + "\nThe only source IDs appearing in this answer are "
                + json.dumps(labels) + ". Every ID must be accounted for. "
                'Return a JSON object with a "claims" list. Each item must have '
                'a nonempty "claim" string and a "sources" array of integers. '
                'Use the IDs immediately supporting each statement. No strings for IDs. '
                'Keep uncited statements with an empty array. Do not invent links.')

    metrics.citation_extraction_prompt = explicit
    try:
        return metrics.calculate_citation_metrics(answer, sources)
    finally:
        metrics.citation_extraction_prompt = original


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

    original = HERE / "runs" / run / "results.json"
    folder = HERE / "runs" / (run + "_recovered")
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
    source = path if path.exists() else original
    if not source.exists():
        raise FileNotFoundError(f"Expected your original checkpoint at {original}")
    state = json.loads(source.read_text(encoding="utf-8"))
    if state["signature"] != signature:
        raise ValueError("Checkpoint does not match. Restore the original code, dataset, judge and index.")
    rows = state["results"]
    if len(rows) > len(dataset) or any(
        any(saved.get(k) != v for k, v in item.items())
        for saved, item in zip(rows, dataset)
    ):
        raise ValueError("Question or reference mismatch. Original results unchanged.")
    print(f"Resuming with {len(rows)} completed questions from {source}")
    save(path, state)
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
        score_calls = [
            (("faithfulness",), metrics.calculate_faithfulness, (clean, context)),
            (("relevance",), metrics.calculate_relevance, (question, clean)),
            (("correctness",), metrics.calculate_correctness, (question, clean, row["reference_answer"])),
            (("citation_accuracy", "citation_coverage"), metrics.calculate_citation_metrics, (answer, sources)),
        ]
        for names, calculate, args in score_calls:
            try:
                try:
                    value = calculate(*args)
                except ValueError as error:
                    if len(names) != 2 or str(error) != "Invalid judge response after two attempts.":
                        raise
                    # Try a more specific extraction prompt. Keep all original checks.
                    print("Retrying citation evaluation with explicit source labels.")
                    value = retry_citations(metrics, answer, sources)
                if len(names) == 1:
                    record[names[0]] = value
                else:
                    record.update(value)
            except ValueError as error:
                if str(error) not in ("Invalid judge response after two attempts.",
                                      "Citation extraction disagrees with answer labels. Review this answer."):
                    raise
                for name in names:
                    record[name] = None
                record.setdefault("judge_errors", {})[", ".join(names)] = str(error)
                print("Judge error; marking N/A:", *names, flush=True)
        rows.append(record)
        save(path, state)
    report(rows, len(dataset), metrics.JUDGE_MODEL, folder)
    print("Report:", folder / "report.md")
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
