# EU Farm-Structure Explorer

Which EU regions have similar farms, and where do Hungary and France fit?

This project downloads public Eurostat Farm Structure Survey data at NUTS 2 level, cleans it, groups regions into clusters by farm structure, and shows the results in a Streamlit app. Hungary and France are the two countries I compare against the wider EU.

## The question

I measure farm structure with six variables: number of holdings, utilised agricultural area, standard output, family-farm share, large-farm share and livestock density. The project asks which groups of regions look alike on these measures, and which group the Hungarian and French regions land in.

## Results (2020 round)

- 240 NUTS 2 regions across all 27 member states. 239 went into the clustering, because region `CZ01` has no livestock units.
- Silhouette selection gives **k = 6**, with a silhouette score of 0.2985. K-means and Ward clustering agree moderately (adjusted Rand index 0.6206).

| Cluster | Regions | Farm size (ha) | Family share (%) | Large-farm share (%) |
|---------|---------|----------------|------------------|----------------------|
| 1 | 72 | 57.4 | 89.1 | 17.2 |
| 2 | 73 | 16.0 | 97.5 | 6.5 |
| 3 | 36 | 44.8 | 88.2 | 50.8 |
| 4 | 26 | 105.4 | 57.5 | 49.6 |
| 5 | 7 | 42.4 | 78.5 | 42.5 |
| 6 | 25 | 5.6 | 96.8 | 4.9 |

**Hungary** (unweighted mean of its 8 regions, not a national average): average farm size 20.23 ha, family-farm share 95.94%, large-farm share 4.74%. Budapest is alone in cluster 6. Pest, Közép-Dunántúl and Észak-Magyarország fall in cluster 1, and the other four regions fall in cluster 2.

**France** (unweighted mean of its 27 regions, including 5 overseas regions): average farm size 66.32 ha, family-farm share 63.01%, large-farm share 41.93%. Every metropolitan region except Corse is in cluster 4. Corse is in cluster 1, and the five overseas regions form cluster 6.

So Hungary's farms are small and mostly family-run, while France's are much bigger and more often large operations. A silhouette of 0.2985 means the clusters are only moderately separated, so I treat them as a rough grouping.

Charts: `outputs/cluster_diagnostics_v1.png` (elbow and silhouette) and `outputs/cluster_pca_v1.png` (principal component scatter).

## Data

- **Source:** Eurostat `ef_m_farmleg` (DOI 10.2908/EF_M_FARMLEG), Farm Structure Survey, NUTS 2 level, rounds 2010, 2013, 2016, 2020 and 2023.
- No API key is needed. Raw payloads are saved unchanged in `data/raw/`. Access details are in `data/raw/access_log_v1.json`, and the source is described in `docs/DATA_SOURCES.md`.

## Method

1. Download three filtered queries (totals, legal form, standard-output class) through the Eurostat SDMX 2.1 API and store the raw JSON.
2. Clean the data: parse values, keep Eurostat flags, drop country placeholders and superseded NUTS codes, pivot to one row per region and round, and derive ratios without imputation.
3. Build eight standardised features for the 2020 round: log-scaled size variables, bounded shares and livestock density, converted to z-scores.
4. Cluster with k-means (k-means++ start, ten restarts, seed 42) and Ward hierarchical clustering. Pick k by silhouette over k = 2 to 10.
5. Show the region table, a cluster scatter plot, cluster profiles and a Hungary vs France comparison in Streamlit. Export a flat file for Power BI.

Full detail is in `docs/METHODOLOGY.md`.

## How to run

```bash
pip install -r requirements.txt

# rebuild everything from the raw layer (re-uses data/raw if present)
python -m src.run_all

# run the tests
python -m pytest -q

# launch the app
streamlit run app/app.py
```

`python -m src.download` on its own refreshes the raw extract. It never overwrites an existing raw file for the same access date.

## Repository layout

```
app/app.py                 Streamlit application
src/config.py              paths, dataset constants, query definitions
src/eurostat_api.py        SDMX-JSON client and decoder
src/download.py            raw extract
src/clean.py               cleaning, region filter, derived indicators
src/features.py            feature matrix and standardisation
src/clustering_algorithms.py  k-means, Ward, adjusted Rand index, silhouette, PCA
src/cluster.py             model selection, profiles, charts, assignments
src/export.py              Power BI export
src/run_all.py             single entry point
data/raw/                  raw JSON payloads and combined long CSV (read-only)
data/processed/            cleaned table, quality summary, features
outputs/                   cluster outputs, charts, Power BI file, run log
docs/                      data sources, methodology, decisions, change log
tests/test_pipeline.py     ten schema and consistency tests
```

## Limitations

- Survey rounds happen every four years and coverage differs by round (240 regions in 2020, 164 in 2023). The clusters describe 2020 only.
- NUTS boundaries changed over time. I exclude superseded codes, so the cleaned file isn't a balanced panel.
- I never impute missing values. Regions with an incomplete feature vector are excluded and listed.
- Family farms and large farms are approximations based on the legal-form and standard-output classes that the table publishes.
- Hungary and France figures are unweighted means of regional values, not farm-weighted national averages.
- K-means and Ward are my own implementations, because the build machine blocked scikit-learn and scipy. I only validated them on synthetic data.
- Clustering is descriptive. It doesn't establish a statistical typology and says nothing about causes.

## Reproducibility

- One command rebuilds everything: `python -m src.run_all`. It re-uses raw payloads.
- Every cleaning step is logged in `docs/CHANGE_LOG.md` with row counts.
- Every decision that could change the results is in `docs/DECISIONS_FOR_REVIEW.md`, with the alternative.
- Tests: `python -m pytest -q` (10 tests).
- I checked the app in a headless browser, and all four tabs render without errors.

## License

MIT License, see `LICENSE`. Eurostat data stays under Eurostat's own reuse conditions.
