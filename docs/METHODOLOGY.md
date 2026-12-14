# Methodology

This document describes how the EU Farm-Structure Explorer turns public
Eurostat data into the region table, the cluster solution and the application.
It states what was computed, with which parameters, and which assumptions were
made. All numbers below were produced by `python -m src.run_all`; the
corresponding files are listed at the end of each section.

## 1. Data source

| Item | Value |
|------|-------|
| Dataset | Eurostat `ef_m_farmleg` - Farm indicators by legal status of the holding, utilised agricultural area, type and economic size of the farm and NUTS 2 region |
| DOI | 10.2908/EF_M_FARMLEG |
| Dissemination update | 2026-12-02 |
| Extract | Files dated 2026-12-14; timestamps in `data/raw/access_log_v1.json` |
| Survey rounds | 2010, 2013, 2016, 2020, 2023 |
| Geography | EU-27 NUTS 2 regions |
| Licence | Eurostat open data, free re-use with attribution |

The Eurostat dissemination API was queried through its SDMX 2.1 endpoint with
SDMX-JSON output; no API key is required. Three queries were stored:

1. `main_indicators` - holdings (`HLD`), utilised agricultural area (`HA`),
   annual working units (`AWU`), livestock units (`LSU`) and standard output
   (`EUR`), with every other dimension fixed at `TOTAL`;
2. `legal_form` - holdings by legal form (`PER_NTL`, `PER_LEG`, `HLD_GRP`,
   `UNIT_CML`);
3. `size_class` - holdings with a standard output of 100 000 EUR or more
   (`KE_GE100`).

The table disseminates five legal-form categories and six standard-output
classes; the values quoted above are the ones that exist in the data, which is
narrower than the full Eurostat code list. Each payload is written once to
`data/raw/ef_m_farmleg_<query>_<date>.json` and never rewritten.
`data/raw/farm_structure_raw_v1.csv` is the combined long extract
(9 440 observations, three queries) regenerated from those JSON files.

## 2. Region universe

The API returns 299 geographic codes for this table. Two groups are removed:

* country placeholders ending in `00` when the same country reports genuine
  NUTS 2 regions (for example `LT00` alongside `LT01` and `LT02`). Single
  region member states such as Estonia (`EE00`), Cyprus (`CY00`), Luxembourg
  (`LU00`), Latvia (`LV00`) and Malta (`MT00`) keep their code so that EU
  coverage stays complete;
* codes whose codelist label carries an obsolete version marker
  (`NUTS 2003`, `NUTS 2006`, `NUTS 2010`, `NUTS 2013`), for example the
  pre-2016 French regions `FR21`-`FR83` and `HU10`.

The result is 240 current NUTS 2 regions with 2020 data across all 27 member
states, including the five French overseas regions (`FRY1`-`FRY5`).

## 3. Cleaning rules

* Values are parsed as floating-point numbers. Eurostat status flags are
  stored in `flag_any` and counted in `n_flagged_observations`; no observation
  is removed because of a flag. In this extract no observation carried a flag.
* The long extract is pivoted to one row per region and survey year.
  Duplicate region-year keys are checked by the test suite.
* Derived indicators are computed only when the denominator exists and is
  non-zero; otherwise the cell stays empty and is never imputed:
  average farm size (UAA / holdings), standard output per farm and per
  hectare, family-farm share, large-farm share, annual working units per farm,
  livestock units per hectare.
* A consistency check compares total holdings with the sum of the four legal
  form categories. All 57 region-year rows that publish every component match
  the total within one percent.
* Row counts: 1 104 pivoted rows before the region filter, 977 after.
  Observations per round: 2010 = 188, 2013 = 187, 2016 = 198, 2020 = 240,
  2023 = 164.

Artefacts: `data/processed/farm_structure_clean_v1.csv`,
`data/processed/data_quality_summary_v1.csv`, `docs/CHANGE_LOG.md`.

## 4. Feature construction

The cross-section uses the **2020** survey round: it is the only round that
covers all 240 current regions, and 239 of them pass the complete-case rule.
The 2023 round covers only 164 regions at the time of extraction, so it is
shown in the application for context but excluded from the cluster solution.

Eight indicators enter the clustering (`src/features.py`):

| Feature | Transformation | Reason |
|---------|----------------|--------|
| holdings | log10 | strongly right-skewed count |
| utilised agricultural area (ha) | log10 | strongly right-skewed size |
| standard output (EUR) | log10 | strongly right-skewed monetary total |
| average farm size (ha) | log10 | right-skewed ratio |
| standard output per hectare | log10 | right-skewed intensity |
| livestock units per hectare | log(1 + x) | skewed density, zeros allowed |
| family-farm share (percent) | identity | bounded share |
| large-farm share (percent) | identity | bounded share |

Labour intensity (annual working units per farm) is missing for all Spanish
regions, both Lithuanian regions and both Slovenian regions in 2020; adding it
would remove 25 regions from the clustering, so it is excluded. The trade-off
is recorded in `docs/DECISIONS_FOR_REVIEW.md`.

Features are z-scored with the sample mean and standard deviation of the 239
retained regions. Region `CZ01` is excluded because Eurostat does not publish
its livestock units for 2020; no value is imputed.

Artefact: `data/processed/features_v1.csv`.

## 5. Clustering

Two algorithms are applied to the 239 x 8 standardised matrix:

* k-means with k-means++ initialisation, ten restarts, at most 300 iterations,
  tolerance 1e-6, seeded at 42;
* Ward agglomerative clustering on Euclidean centroids.

The compiled extensions of `scikit-learn.cluster` and `scipy.cluster` are
blocked by the execution policy of the machine used to build the project, so
both algorithms are implemented in `src/clustering_algorithms.py` following
the standard definitions. They are validated on synthetic data with three
well-separated groups, where both recover the true partition (adjusted Rand
index 1.0) and agree with each other.

The number of clusters is chosen by the highest mean silhouette coefficient
over k = 2..10:

| k | Inertia | Silhouette |
|---|---------|------------|
| 2 | 1430.0 | 0.2490 |
| 3 | 1152.4 | 0.2407 |
| 4 | 952.9 | 0.2631 |
| 5 | 785.2 | 0.2824 |
| 6 | 684.5 | 0.2985 |
| 7 | 618.5 | 0.2841 |
| 8 | 566.2 | 0.2543 |
| 9 | 523.2 | 0.2470 |
| 10 | 481.5 | 0.2503 |

The selected solution is **k = 6** (silhouette 0.2985). Agreement between
k-means and Ward at k = 6 is an adjusted Rand index of 0.6206: the two methods
agree on most continental groups but place the French overseas regions and
Budapest differently.

Artefacts: `outputs/cluster_metrics_v1.csv`,
`outputs/cluster_diagnostics_v1.png`, `outputs/cluster_pca_v1.png`,
`outputs/cluster_assignments_v1.csv`, `outputs/cluster_profiles_v1.csv`,
`outputs/cluster_metrics_summary_v1.json`.

## 6. Cluster profiles (computed values)

| Cluster | Regions | Mean farm size (ha) | Output per ha (EUR) | Family share (percent) | Large-farm share (percent) | LSU per ha |
|---------|---------|---------------------|---------------------|------------------------|----------------------------|------------|
| 1 | 72 | 57.4 | 1 724 | 89.1 | 17.2 | 0.54 |
| 2 | 73 | 16.0 | 2 366 | 97.5 | 6.5 | 0.67 |
| 3 | 36 | 44.8 | 8 321 | 88.2 | 50.8 | 2.56 |
| 4 | 26 | 105.4 | 2 384 | 57.5 | 49.6 | 0.66 |
| 5 | 7 | 42.4 | 5 785 | 78.5 | 42.5 | 0.38 |
| 6 | 25 | 5.6 | 6 445 | 96.8 | 4.9 | 1.12 |

Descriptive reading of the profiles (not a statistical typology):

* cluster 1 - medium-sized farms with a moderate large-farm share: Germany
  (20 regions), Sweden (8), Czechia (7), Austria (5), Bulgaria (5), Spain (7),
  plus three Hungarian regions;
* cluster 2 - many small family farms with a low large-farm share: Poland
  (16), Italy (15), Greece (7), Spain (7), Romania (7), four Hungarian
  regions;
* cluster 3 - high output per hectare with half of the holdings above
  100 000 EUR of standard output: Belgium (9), Netherlands (12), Denmark (3),
  Germany (9);
* cluster 4 - large farms with a comparatively low family-farm share:
  21 French metropolitan regions and five German regions;
* cluster 5 - small but capital-intensive farms: Austria, Belgium, Germany,
  Finland (7 regions in total);
* cluster 6 - very small holdings with high output per hectare: five French
  overseas regions, Budapest, Cyprus, Malta and Mediterranean horticulture
  regions.

## 7. Hungary and France in the 2020 cross-section

Hungary (8 regions): mean farm size 20.23 ha, family-farm share 95.94 percent,
large-farm share 4.74 percent, standard output per hectare 1 582.9 EUR.
Cluster membership: `HU12` Pest, `HU21` Közép-Dunántúl and `HU31`
Észak-Magyarország = cluster 1; `HU22` Nyugat-Dunántúl, `HU23` Dél-Dunántúl,
`HU32` Észak-Alföld and `HU33` Dél-Alföld = cluster 2; `HU11` Budapest =
cluster 6.

France (27 regions including overseas): mean farm size 66.32 ha, family-farm
share 63.01 percent, large-farm share 41.93 percent, standard output per
hectare 3 529.7 EUR. All 21 metropolitan regions except Corse fall into
cluster 4; Corse falls into cluster 1; the five overseas regions form
cluster 6.

The Hungarian regions are therefore split between the small-family-farm group
and the medium-farm group, whereas the French metropolitan regions form a
single large-farm group. This is a description of the 2020 structure, not a
causal statement.

## 8. Validation

* `python -m pytest -q` runs 10 tests; all pass.
* The tests check the schema, uniqueness of region-year keys, consistency of
  derived indicators, standardisation of z-scores, coverage of every clustered
  region, monotonicity of inertia over k, uniqueness of export columns and the
  presence of Hungary and France.
* Legal-form totals are cross-checked against the published total.
* The pipeline is idempotent: `python -m src.run_all` rebuilds every processed
  artefact from the raw layer and re-uses the stored raw payloads.
* The Streamlit application was launched and every tab was opened in a
  headless browser; no exception occurred.

## 9. Limitations

1. Farm Structure Survey rounds are not annual (2010, 2013, 2016, 2020,
   2023); cross-country comparison assumes the rounds are comparable, which is
   not guaranteed for every member state.
2. NUTS boundaries changed several times; obsolete codes are excluded, but
   regions merged or split between 2013 and 2021 cannot be compared over time
   without a correspondence table.
3. Coverage differs by round: 240 regions in 2020 versus 164 in 2023. The
   cluster solution describes 2020 only.
4. Eurostat suppresses some values for confidentiality; missing values stay
   empty and are never imputed.
5. Family farms are approximated by holdings held by natural persons
   (`PER_NTL`); group holdings and common land units are not counted.
6. Large farms are approximated by holdings with a standard output of at least
   100 000 EUR (`KE_GE100`); other thresholds change the shares.
7. Clustering is a descriptive grouping of standardised indicators. It is not
   a statistical typology, implies no causality, and a silhouette of 0.2985
   indicates moderate separation only.
8. The 2023 round is shown in the application for context but is not part of
   the cluster estimation.
