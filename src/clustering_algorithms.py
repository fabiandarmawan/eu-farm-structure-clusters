"""Clustering algorithms implemented on top of NumPy.

The environment used to build this project blocks the compiled extensions of
``sklearn.cluster`` and ``scipy.cluster``, so k-means and Ward agglomerative
clustering are implemented here directly. The implementations follow the
standard textbook definitions and are deterministic given a seed:

* k-means with k-means++ initialisation, ten restarts, and Lloyd iterations;
* Ward agglomerative clustering by Lance-Williams distance updates on
  Euclidean centroids;
* adjusted Rand index for partition agreement.

They are intentionally small and explicit, which also keeps the pipeline
auditable.
"""

from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import numpy as np


def _sq_dists(matrix: np.ndarray, centroids: np.ndarray) -> np.ndarray:
    """Squared Euclidean distance from each row to each centroid."""
    diff = matrix[:, None, :] - centroids[None, :, :]
    return np.einsum("ijk,ijk->ij", diff, diff)


def kmeans_plusplus(matrix: np.ndarray, k: int,
                    rng: np.random.Generator) -> np.ndarray:
    n = matrix.shape[0]
    centres = [matrix[rng.integers(n)]]
    for _ in range(1, k):
        dists = _sq_dists(matrix, np.array(centres)).min(axis=1)
        total = dists.sum()
        if total <= 0:
            centres.append(matrix[rng.integers(n)])
            continue
        probabilities = dists / total
        centres.append(matrix[rng.choice(n, p=probabilities)])
    return np.array(centres)


def kmeans(matrix: np.ndarray, k: int, n_init: int = 10, max_iter: int = 300,
           tol: float = 1e-6, seed: int = 42) -> Dict[str, object]:
    """Run k-means; return labels, centroids, inertia and iteration count."""
    best: Dict[str, object] = {}
    rng = np.random.default_rng(seed)
    for _ in range(n_init):
        centroids = kmeans_plusplus(matrix, k, rng)
        labels = np.zeros(matrix.shape[0], dtype=int)
        for iteration in range(1, max_iter + 1):
            distances = _sq_dists(matrix, centroids)
            new_labels = distances.argmin(axis=1)
            new_centroids = np.array([
                matrix[new_labels == cluster].mean(axis=0)
                if np.any(new_labels == cluster)
                else matrix[rng.integers(matrix.shape[0])]
                for cluster in range(k)
            ])
            shift = np.sqrt(((new_centroids - centroids) ** 2).sum())
            labels, centroids = new_labels, new_centroids
            if shift < tol:
                break
        inertia = float(_sq_dists(matrix, centroids).min(axis=1).sum())
        previous = best.get("inertia")
        if previous is None or inertia < float(previous):
            best = {"labels": labels, "centroids": centroids,
                    "inertia": inertia, "iterations": iteration}
    return best


def ward(matrix: np.ndarray, k: int) -> np.ndarray:
    """Ward agglomerative clustering returning a label per row."""
    n = matrix.shape[0]
    centroids = matrix.copy()
    sizes = np.ones(n)
    members = [[i] for i in range(n)]
    active = list(range(n))

    while len(active) > k:
        points = centroids[active]
        diff = points[:, None, :] - points[None, :, :]
        sq = np.einsum("ijk,ijk->ij", diff, diff)
        weight = (2 * sizes[active][:, None] * sizes[active][None, :]
                  / (sizes[active][:, None] + sizes[active][None, :]))
        ward_distance = weight * sq
        np.fill_diagonal(ward_distance, np.inf)
        flat_index = int(np.argmin(ward_distance))
        first, second = np.unravel_index(flat_index, ward_distance.shape)
        index_a, index_b = active[first], active[second]

        total = sizes[index_a] + sizes[index_b]
        centroids[index_a] = ((sizes[index_a] * centroids[index_a]
                               + sizes[index_b] * centroids[index_b]) / total)
        sizes[index_a] = total
        members[index_a] = members[index_a] + members[index_b]
        # The cluster at position `first` absorbs the cluster at position
        # `second`; only the latter leaves the active list.
        active.pop(int(second))

    labels = np.zeros(n, dtype=int)
    for cluster, index in enumerate(active):
        labels[members[index]] = cluster
    return labels


def adjusted_rand_index(first: Sequence[int], second: Sequence[int]) -> float:
    """Adjusted Rand index between two label sequences."""
    a = np.asarray(first)
    b = np.asarray(second)
    n = len(a)
    _, a_inverse = np.unique(a, return_inverse=True)
    _, b_inverse = np.unique(b, return_inverse=True)
    contingency = np.zeros((a_inverse.max() + 1, b_inverse.max() + 1))
    np.add.at(contingency, (a_inverse, b_inverse), 1)
    comb = lambda x: x * (x - 1) / 2  # noqa: E731
    sum_cells = comb(contingency).sum()
    sum_rows = comb(contingency.sum(axis=1)).sum()
    sum_cols = comb(contingency.sum(axis=0)).sum()
    expected = sum_rows * sum_cols / comb(n)
    maximum = 0.5 * (sum_rows + sum_cols)
    if maximum == expected:
        return 1.0
    return float((sum_cells - expected) / (maximum - expected))


def silhouette(matrix: np.ndarray, labels: Sequence[int]) -> float:
    """Mean silhouette coefficient (Euclidean distance)."""
    labels_array = np.asarray(labels)
    unique = np.unique(labels_array)
    if len(unique) < 2:
        return 0.0
    distances = np.sqrt(_sq_dists(matrix, matrix))
    scores: List[float] = []
    for index in range(len(labels_array)):
        own = labels_array == labels_array[index]
        own_count = own.sum()
        if own_count <= 1:
            scores.append(0.0)
            continue
        a = distances[index][own].sum() / (own_count - 1)
        b = min(distances[index][labels_array == cluster].mean()
                for cluster in unique if cluster != labels_array[index])
        denominator = max(a, b)
        scores.append(0.0 if denominator == 0 else (b - a) / denominator)
    return float(np.mean(scores))


def pca_two_components(matrix: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Return scores and explained-variance ratios for two components."""
    centred = matrix - matrix.mean(axis=0)
    _, singular, vt = np.linalg.svd(centred, full_matrices=False)
    scores = centred @ vt[:2].T
    variance = singular ** 2 / (matrix.shape[0] - 1)
    ratio = variance / variance.sum()
    return scores, ratio[:2]
