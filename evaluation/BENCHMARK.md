# LectureLens baseline

Back up your two evaluation Python modules and any local dataset edits. Copy the files into the existing evaluation directory. Keep judge_prompts.py and the rest of the project. Run from the LectureLens root with your virtual environment active and Ollama running.

    python -m evaluation.evaluate_generation --check
    python -m evaluation.evaluate_generation --limit 2
    python -m evaluation.evaluate_generation

The last command continues the same run. Keep the same generator, judge and model versions. Use --run baseline2 after changes or to start over. Old generation_results.json is untouched. Only completed rows are checkpointed. A failed question is retried on restart. If the judge consistently fails, inspect its prompt and response before rerunning. Do not run two processes with the same run name.

See evaluation/runs/baseline/report.md and results.json. Inspect several generated answers against the stored context and reference before relying on the judge. This is one lecture and a small set of answerable questions. The generator and default judge share a model. The scores are estimates and do not test summary quality or corrective retrieval. The judge is configurable through LECTURELENS_JUDGE. No additional model is required.

## Previous retrieval run on 20 questions (user-reported, k = 3)

| Method | Precision | Recall | Hit rate | MRR |
|---|---:|---:|---:|---:|
| Dense | .3833 | .8000 | .85 | .7167 |
| Sparse | .4333 | .9000 | .95 | .8500 |
| Hybrid | .4500 | .9125 | .95 | .7917 |
| Reranked | .4500 | .9375 | 1.00 | .9667 |

The earlier 12-question corrective decision test used another lecture. Both methods made 12/12 correct answer-or-abstain decisions. It did not measure answer correctness or demonstrate a gain in decision accuracy.
