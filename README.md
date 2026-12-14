# EU Farm-Structure Explorer

A reproducible pipeline that downloads public Eurostat Farm Structure Survey
data at NUTS 2 level, cleans it, clusters regions by farm structure, and
presents the results in a Streamlit application. The comparison focus is
Hungary and France within the wider EU.

## Purpose

The project answers a descriptive question: which groups of EU regions share a
similar farm structure, and where do Hungarian and French regions sit relative
to those groups? Farm structure is measured with holdings, utilised
agricultural area, standard output, family-farm share, large-farm share and
livestock density.

## AI assistance

This is a student portfolio project. The code, documentation and analysis were
generated with AI assistance (the Hermes agent using models via OpenRouter, plus
an AI chat assistant for review). The author ran the app, reviewed the outputs
and decisions, and is responsible for the published content. Results are
descriptive and have not been independently validated; see Limitations.

## Data sources

* Eurostat `ef_m_farmleg` (DOI 10.2908/EF_M_FARMLEG), Farm Structure Survey,
  NUTS 2 level, rounds 2010, 2013, 2016, 2020, 2023. Access details are stored
  in `data/raw/access_log_v1.json`; the source is documented in
  `docs/DATA_SOURCES.md`.
* No API key is required. Raw payloads are kept unchanged in `data/raw/`.

## Method (short version)

1. Download three filtered queries (totals, legal form, standard-output class)
   through the Eurostat SDMX 2.1 API and store the raw JSON.
2. Clean: parse values, keep Eurostat flags, drop country placeholders and
   superseded NUTS codes, pivot to one row per region and round, derive ratios
   without imputation.
3. Build eight standardised features for the 2020 round: log-scaled size
   variables, bounded shares and livestock density; z-scores.
4. Cluster with k-means (k-means++ initialisation, ten restarts, seed 42) and
   Ward hierarchical clustering; select k by silhouette over k = 2..10.
5. Present the region table, a cluster scatter plot, cluster profiles and a
   Hungary-versus-France comparison in Streamlit; export a flat file for
   Power BI.

Full detail is in `docs/METHODOLOGY.md`.

## How to run

```bash
pip install -r requirements.txt

# rebuild everything from the raw layer (re-uses data/raw if present)
python -m src.run_all

# run the tests
python -m pytest -q

# launch the application
streamlit run app/app.py
```

`python -m src.download` alone refreshes the raw extract; it never overwrites
an existing raw file for the same access date.

## Results summary (2020 round)

* 240 NUTS 2 regions across all 27 member states; 239 enter the clustering
  (region `CZ01` lacks livestock units).
* Silhouette selection gives **k = 6** (silhouette 0.2985); agreement between
  k-means and Ward is an adjusted Rand index of 0.6206.
* Cluster profiles (mean farm size, family-farm share, large-farm share):

  | Cluster | Regions | Farm size (ha) | Family share (%) | Large-farm share (%) |
  |---------|---------|----------------|------------------|----------------------|
  | 1 | 72 | 57.4 | 89.1 | 17.2 |
  | 2 | 73 | 16.0 | 97.5 | 6.5 |
  | 3 | 36 | 44.8 | 88.2 | 50.8 |
  | 4 | 26 | 105.4 | 57.5 | 49.6 |
  | 5 | 7 | 42.4 | 78.5 | 42.5 |
  | 6 | 25 | 5.6 | 96.8 | 4.9 |

* Hungary (unweighted mean of its 8 regional values, not a national average;
  see `NOTES_HUNGARY_FRANCE.md`): farm size 20.23 ha, family-farm share
  95.94 percent, large-farm share 4.74 percent. Budapest is alone in cluster 6;
  Pest, Közép-Dunántúl and Észak-Magyarország fall in cluster 1; the remaining
  four regions in cluster 2.
* France (unweighted mean of its 27 regional values, including 5 overseas
  regions): farm size 66.32 ha, family-farm share 63.01 percent, large-farm
  share 41.93 percent. All metropolitan regions except Corse fall into
  cluster 4; Corse falls into cluster 1; the five overseas regions form
  cluster 6.

Charts: `outputs/cluster_diagnostics_v1.png` (elbow and silhouette) and
`outputs/cluster_pca_v1.png` (principal-component scatter).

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

* Survey rounds are four-yearly and coverage differs by round (240 regions in
  2020, 164 in 2023); the cluster solution describes 2020 only.
* NUTS boundaries changed over time; superseded codes are excluded, so the
  cleaned file does not form a balanced panel.
* Missing values are never imputed; regions with an incomplete feature vector
  are excluded and listed.
* Family farms and large farms are approximations based on the legal-form and
  standard-output classes that this table publishes.
* Country figures for Hungary and France are unweighted means of regional
  values, not farm-weighted national averages.
* k-means and Ward clustering are custom implementations (the build machine
  blocked scikit-learn and scipy); they were validated only on synthetic data.
* Clustering is descriptive. It does not establish a statistical typology and
  says nothing about causality; the silhouette value of 0.2985 indicates
  moderate separation only.

## Reproducibility

* Single command: `python -m src.run_all` (idempotent, re-uses raw payloads).
* Every cleaning step is recorded in `docs/CHANGE_LOG.md` with row counts.
* Every decision that could change results is listed in
  `docs/DECISIONS_FOR_REVIEW.md` with its alternative.
* Tests: `python -m pytest -q` (10 tests).
* The application was verified in a headless browser: all four tabs render
  without exceptions.

## License

MIT License; see `LICENSE`. Eurostat data remain subject to Eurostat's own
reuse conditions.
