import json
from indexing.vector_store import load_index
from retrieval.dense_retriever import dense_search
from retrieval.sparse_retriever import create_bm25_index, sparse_search
from retrieval.hybrid_retriever import hybrid_search
from retrieval.reranker import rerank_chunks

from evaluation.metrics import (
    precision_at_k,
    recall_at_k,
    hit_at_k,
    reciprocal_rank_at_k
)

def load_dataset(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    return dataset


def evaluate_results(results, relevant, k=3):

    retrieved = []

    # Extract chunk IDs from results
    for chunk in results:
        chunk_id = chunk['chunk_id']
        retrieved.append(chunk_id)
    # Calculate precision
    precision = precision_at_k(retrieved, relevant, k)
    # Calculate recall
    recall = recall_at_k(retrieved, relevant, k)
    # Calculate hit
    hit = hit_at_k(retrieved, relevant, k)
    # Calculate reciprocal rank
    rr = reciprocal_rank_at_k(retrieved, relevant, k)
    # Return all four metrics in a dictionary
    return {
        "precision": precision,
        "recall": recall,
        "hit": hit,
        "rr": rr
    }

def run_evaluation(dataset, k=3):

    video_id = dataset[0]["video_id"]

    index, formatted_chunks = load_index(video_id)
    bm25 = create_bm25_index(formatted_chunks)

    evaluation_results = {
        "dense": [],
        "sparse": [],
        "hybrid": [],
        "reranked": []
    }
    for item in dataset:

        query = item["question"]
        relevant = item["relevant_chunks"]



        # Perform dense retrieval
        dense_results = dense_search(query, index, formatted_chunks, k=10)
        dense_metrics = evaluate_results(dense_results, relevant, k)

        # Perform sparse retrieval
        sparse_results = sparse_search(query, bm25, formatted_chunks, k=10)
        sparse_metrics = evaluate_results(sparse_results, relevant, k)

        # Perform hybrid retrieval
        hybrid_results = hybrid_search(
            query,
            index,
            bm25,
            formatted_chunks,
            candidate_k=10,
            top_k=10
        )

        hybrid_metrics = evaluate_results(hybrid_results, relevant, k)

        # Perform reranking
        reranked_results = rerank_chunks(query, hybrid_results, top_k=k)

        reranked_metrics = evaluate_results(reranked_results, relevant, k)
        
        # Evaluate each method
        # Append metrics to evaluation_results
        evaluation_results["dense"].append(dense_metrics)
        evaluation_results["sparse"].append(sparse_metrics)
        evaluation_results["hybrid"].append(hybrid_metrics)
        evaluation_results["reranked"].append(reranked_metrics)

    return evaluation_results

def calculate_average_metrics(metrics):

    total = len(metrics)

    if total == 0:
        raise ValueError("No evaluation results available.")

    # Calculate average precision
    avg_precision = sum(m["precision"] for m in metrics) / total

    # Calculate average recall
    valid_recalls = [m["recall"] for m in metrics if m["recall"] is not None]

    avg_recall = sum(valid_recalls) / len(valid_recalls) if valid_recalls else None

    # Calculate hit rate
    hit_rate = sum(m["hit"] for m in metrics) / total

    # Calculate mean reciprocal rank
    mrr = sum(m["rr"] for m in metrics) / total

    # Return averages in a dictionary
    return {
        "precision": avg_precision,
        "recall": avg_recall,
        "hit_rate": hit_rate,
        "mrr": mrr
    }

if __name__ == "__main__":

    dataset = load_dataset("evaluation/dataset.json")

    results = run_evaluation(dataset, k=3)

    print("\nLECTURELENS RETRIEVAL BENCHMARK")
    print("-" * 50)

    for method, metrics in results.items():

        averages = calculate_average_metrics(metrics)

        print("\nMethod:", method.upper())

        for metric, value in averages.items():
            print(metric, ":", round(value, 4) if value is not None else "N/A")