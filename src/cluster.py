"""Stage 5: cluster NUTS 2 regions by farm structure.

Both k-means and agglomerative (Ward) clustering are applied to the
standardised feature matrix. The number of clusters is selected with the
silhouette score over k = 2..10; the elbow curve is stored alongside it.
Every reported number in this module is produced by the code that writes the
output files.
"""

from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from typing import Dict, List, Sequence, Tuple

import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from . import clustering_algorithms as algos
from . import config, features as features_module
from .logging_utils import change_log, log_event

FEATURES_CSV = config.PROCESSED_DIR / "features_v1.csv"
CLEAN_CSV = config.PROCESSED_DIR / "farm_structure_clean_v1.csv"
ASSIGNMENTS_CSV = config.OUTPUTS_DIR / "cluster_assignments_v1.csv"
METRICS_CSV = config.OUTPUTS_DIR / "cluster_metrics_v1.csv"
PROFILES_CSV = config.OUTPUTS_DIR / "cluster_profiles_v1.csv"
SUMMARY_JSON = config.OUTPUTS_DIR / "cluster_metrics_summary_v1.json"
RANDOM_STATE = 42
K_RANGE = range(2, 11)


def load_features() -> Tuple[List[Dict[str, str]], np.ndarray, List[str]]:
    with FEATURES_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        records = list(csv.DictReader(handle))
    feature_names = [f"z_{name}" for name in features_module.FEATURE_SPECS]
    matrix = np.array([[float(record[name]) for name in feature_names]
                       for record in records], dtype=float)
    return records, matrix, feature_names


def evaluate_k(matrix: np.ndarray) -> List[Dict[str, float]]:
    results = []
    for k in K_RANGE:
        model = algos.kmeans(matrix, k, n_init=10, seed=RANDOM_STATE)
        labels = np.asarray(model["labels"])
        score = algos.silhouette(matrix, labels)
        results.append({"k": k, "inertia": float(model["inertia"]),
                        "silhouette": float(score)})
    return results


def choose_k(results: Sequence[Dict[str, float]]) -> int:
    """Select k by the highest silhouette score (ties resolved to smaller k)."""
    best = max(results, key=lambda row: (row["silhouette"], -row["k"]))
    return int(best["k"])


def plot_diagnostics(results: Sequence[Dict[str, float]], chosen_k: int) -> None:
    ks = [row["k"] for row in results]
    inertia = [row["inertia"] for row in results]
    silhouette = [row["silhouette"] for row in results]

    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2))
    left.plot(ks, inertia, marker="o", color="#1f4e79")
    left.axvline(chosen_k, linestyle="--", color="#c00000", linewidth=1)
    left.set_xlabel("Number of clusters (k)")
    left.set_ylabel("Within-cluster sum of squares")
    left.set_title("Elbow curve (k-means)")
    left.grid(alpha=0.3)

    right.plot(ks, silhouette, marker="o", color="#2e7d32")
    right.axvline(chosen_k, linestyle="--", color="#c00000", linewidth=1)
    right.set_xlabel("Number of clusters (k)")
    right.set_ylabel("Mean silhouette score")
    right.set_title("Silhouette score by k")
    right.grid(alpha=0.3)

    figure.tight_layout()
    figure.savefig(config.OUTPUTS_DIR / "cluster_diagnostics_v1.png", dpi=160)
    plt.close(figure)


def plot_pca(matrix: np.ndarray, labels: np.ndarray, meta: List[Dict[str, str]]) -> None:
    coords, ratio = algos.pca_two_components(matrix)
    figure, axis = plt.subplots(figsize=(8.5, 6))
    palette = plt.get_cmap("tab10")
    for cluster in sorted(set(labels.tolist())):
        mask = labels == cluster
        axis.scatter(coords[mask, 0], coords[mask, 1], s=26,
                     color=palette(cluster % 10), label=f"Cluster {cluster}",
                     alpha=0.85, edgecolor="white", linewidth=0.4)
    for index, record in enumerate(meta):
        if record["country_code"] in ("HU", "FR"):
            axis.annotate(record["geo"], (coords[index, 0], coords[index, 1]),
                          fontsize=5.4, alpha=0.85,
                          xytext=(2, 2), textcoords="offset points")
    explained = np.asarray(ratio) * 100
    axis.set_xlabel(f"PC1 ({explained[0]:.1f} percent of variance)")
    axis.set_ylabel(f"PC2 ({explained[1]:.1f} percent of variance)")
    axis.set_title("NUTS 2 regions in principal-component space")
    axis.legend(loc="best", fontsize=8, frameon=True)
    axis.grid(alpha=0.25)
    figure.tight_layout()
    figure.savefig(config.OUTPUTS_DIR / "cluster_pca_v1.png", dpi=160)
    plt.close(figure)


def load_clean_year(year: str) -> Dict[str, Dict[str, str]]:
    with CLEAN_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["time"] == year]
    return {row["geo"]: row for row in rows}


def cluster_profile_table(meta: List[Dict[str, str]], labels: np.ndarray,
                          clean: Dict[str, Dict[str, str]]) -> List[Dict[str, object]]:
    profile_columns = ["n_farms", "uaa_ha", "so_eur_total", "avg_farm_size_ha",
                       "so_per_ha_eur", "family_farm_share_pct",
                       "large_farm_share_pct", "lsu_per_ha"]
    grouped: Dict[int, List[Dict[str, str]]] = defaultdict(list)
    for record, cluster in zip(meta, labels.tolist()):
        grouped[int(cluster)].append(clean.get(record["geo"], {}))

    rows = []
    for cluster in sorted(grouped):
        members = grouped[cluster]
        # Cluster identifiers are reported 1-based, matching the assignment file.
        row: Dict[str, object] = {"cluster": cluster + 1,
                                  "n_regions": len(members)}
        countries = Counter()
        for record, member in zip(meta, labels.tolist()):
            if member == cluster:
                countries[record["country_code"]] += 1
        row["countries"] = ",".join(f"{code}:{count}"
                                    for code, count in sorted(countries.items()))
        for column in profile_columns:
            values = [float(member[column]) for member in members
                      if member.get(column) not in (None, "")]
            row[f"mean_{column}"] = round(sum(values) / len(values), 4) if values else ""
        rows.append(row)
    return rows


def run() -> Dict[str, object]:
    meta, matrix, feature_names = load_features()
    diagnostics = evaluate_k(matrix)
    chosen_k = choose_k(diagnostics)

    kmeans_result = algos.kmeans(matrix, chosen_k, n_init=10, seed=RANDOM_STATE)
    labels_km = np.asarray(kmeans_result["labels"])
    centroids = np.asarray(kmeans_result["centroids"])
    labels_ward = algos.ward(matrix, chosen_k)
    agreement = algos.adjusted_rand_index(labels_km.tolist(), labels_ward.tolist())

    distances = np.sqrt(algos._sq_dists(matrix, centroids).min(axis=1))

    config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    with METRICS_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["k", "inertia", "silhouette"])
        writer.writeheader()
        for row in diagnostics:
            writer.writerow({key: round(value, 6) if isinstance(value, float) else value
                             for key, value in row.items()})

    with ASSIGNMENTS_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["geo", "region_name", "country_code", "country_name",
                         "time", "cluster_kmeans", "cluster_hierarchical",
                         "distance_to_centroid"])
        for record, km_label, ward_label, distance in zip(
                meta, labels_km.tolist(), labels_ward.tolist(), distances):
            writer.writerow([record["geo"], record["region_name"],
                             record["country_code"], record["country_name"],
                             record["time"], km_label + 1, ward_label + 1,
                             round(float(distance), 4)])

    clean = load_clean_year(meta[0]["time"])
    profiles = cluster_profile_table(meta, labels_km, clean)
    profile_columns = list(profiles[0].keys())
    with PROFILES_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=profile_columns)
        writer.writeheader()
        writer.writerows(profiles)

    plot_diagnostics(diagnostics, chosen_k)
    plot_pca(matrix, labels_km, meta)

    best = [row for row in diagnostics if row["k"] == chosen_k][0]
    summary = {
        "feature_year": meta[0]["time"],
        "n_regions": len(meta),
        "n_features": len(feature_names),
        "features": feature_names,
        "k_selected": chosen_k,
        "selection_rule": "highest mean silhouette score in k = 2..10",
        "silhouette_at_k": round(best["silhouette"], 6),
        "inertia_at_k": round(best["inertia"], 6),
        "adjusted_rand_kmeans_vs_ward": round(float(agreement), 6),
        "cluster_sizes": dict(sorted(Counter((labels_km + 1).tolist()).items())),
        "diagnostics": [
            {key: (round(value, 6) if isinstance(value, float) else value)
             for key, value in row.items()} for row in diagnostics
        ],
    }
    with SUMMARY_JSON.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=1, ensure_ascii=False)

    hu = [(record["geo"], record["region_name"], int(label) + 1)
          for record, label in zip(meta, labels_km.tolist())
          if record["country_code"] == "HU"]
    fr = [(record["geo"], record["region_name"], int(label) + 1)
          for record, label in zip(meta, labels_km.tolist())
          if record["country_code"] == "FR"]

    table = "\n".join(
        f"- k={row['k']}: inertia {row['inertia']:.1f}, silhouette "
        f"{row['silhouette']:.4f}"
        for row in diagnostics
    )
    profile_lines = "\n".join(
        f"- Cluster {row['cluster']}: {row['n_regions']} regions "
        f"({row['countries']}); mean farm size "
        f"{row['mean_avg_farm_size_ha']} ha, family share "
        f"{row['mean_family_farm_share_pct']} percent, large-farm share "
        f"{row['mean_large_farm_share_pct']} percent"
        for row in profiles
    )
    hu_lines = ", ".join(f"{name} ({code}) = {cluster}" for code, name, cluster in hu)
    fr_lines = ", ".join(f"{name} ({code}) = {cluster}" for code, name, cluster in fr)

    change_log(
        "Stage 5 - clustering",
        (
            f"Input: {len(meta)} regions, {len(feature_names)} standardised "
            f"features, survey round {meta[0]['time']}.\n\n"
            f"Model selection: k chosen by the highest mean silhouette score "
            f"in k = 2..10; selected k = {chosen_k} (silhouette "
            f"{best['silhouette']:.4f}).\n\n"
            f"Diagnostics:\n{table}\n\n"
            f"Agreement between k-means and Ward hierarchical clustering: "
            f"Adjusted Rand Index {agreement:.4f}.\n\n"
            f"Cluster profiles (means of untransformed indicators):\n"
            f"{profile_lines}\n\n"
            f"Hungarian regions: {hu_lines}\n\n"
            f"French regions: {fr_lines}\n"
        ),
    )
    log_event("cluster.run",
              detail=(f"k={chosen_k}, silhouette={best['silhouette']:.4f}, "
                      f"ARI={agreement:.4f}, n={len(meta)}"))

    return {"k": chosen_k, "silhouette": best["silhouette"],
            "ari": agreement, "n_regions": len(meta),
            "cluster_sizes": summary["cluster_sizes"]}


if __name__ == "__main__":
    print(run())