# Review Checklist

Prepared at the end of the automated build. Read this file before publishing
the repository.

## 1. What was completed

| Stage | Status | Notes |
|-------|--------|-------|
| 0. Skill `farm-structure-pipeline` | completed | Single skill, stage list, validation, logging and tone rules |
| 1. Scaffold | completed | Folders, `.gitignore`, `requirements.txt`, README, STATUS, PLAN, local git repository |
| 2. Data discovery | completed | `ef_m_farmleg` verified against the API; dimensions, legal-form values, standard-output classes and NUTS codes confirmed; `docs/DATA_SOURCES.md` written |
| 3. Download and clean | completed | Three raw JSON payloads, combined long CSV, cleaned table, quality summary, change log |
| 4. Features | completed | Eight features, log transforms, z-scores |
| 5. Clustering | completed | k-means and Ward, elbow and silhouette, assignments, profiles, charts |
| 6. Streamlit app and Power BI export | completed | Four-tab application, `powerbi_ready_v1.csv` |
| 7. Tests and reproducibility | completed | Ten tests, `python -m src.run_all` |
| 8. Documentation | completed | README, METHODOLOGY, DECISIONS, DATA_SOURCES, CHANGE_LOG, this file |

### What was not completed

* No interactive geographic map: cluster geography is shown as a
  principal-component scatter and a region table. A choropleth would require
  a NUTS boundary file (GeoJSON/TopoJSON), which was outside the request scope
  and is not part of the pipeline.
* No `.pbix` Power BI report: only the flat `outputs/powerbi_ready_v1.csv` is
  produced, as requested.
* No continuous-integration configuration; tests are run manually.
* No time-series clustering: the cluster solution is the 2020 cross-section
  only. Earlier and later rounds are present in the cleaned table but not
  clustered.
* No comparison against an alternative feature set (for example including
  labour intensity); the trade-off is documented instead.

## 2. Files created

| Path | Version | Content |
|------|---------|---------|
| `src/config.py` | 1.0 | Paths, dataset constants, query definitions |
| `src/eurostat_api.py` | 1.0 | SDMX-JSON client and decoder |
| `src/logging_utils.py` | 1.0 | Run log and change log helpers |
| `src/download.py` | 1.0 | Region discovery, three API queries, raw storage |
| `src/clean.py` | 1.0 | Flag handling, region filter, derived indicators, quality summary |
| `src/features.py` | 1.0 | Feature construction and standardisation |
| `src/clustering_algorithms.py` | 1.0 | k-means, Ward, adjusted Rand index, silhouette, PCA |
| `src/cluster.py` | 1.0 | Model selection, profiles, charts, assignments |
| `src/export.py` | 1.0 | Power BI export |
| `src/run_all.py` | 1.0 | Single entry point, STATUS writer, rate-limit handling |
| `app/app.py` | 1.0 | Streamlit application |
| `tests/test_pipeline.py` | 1.0 | Ten tests |
| `data/raw/ef_m_farmleg_main_indicators_2026-12-14.json` | raw | 5 493 observations |
| `data/raw/ef_m_farmleg_legal_form_2026-12-14.json` | raw | 2 845 observations |
| `data/raw/ef_m_farmleg_size_class_2026-12-14.json` | raw | 1 102 observations |
| `data/raw/farm_structure_raw_v1.csv` | v1 | 9 440 long-format rows |
| `data/raw/geo_labels_v1.json` | v1 | Geo code labels |
| `data/raw/access_log_v1.json` | v1 | URLs, timestamps, observation counts |
| `data/processed/farm_structure_clean_v1.csv` | v1 | 977 region-year rows, 24 columns |
| `data/processed/data_quality_summary_v1.csv` | v1 | Missing counts per indicator |
| `data/processed/features_v1.csv` | v1 | 239 regions x 8 features plus z-scores |
| `outputs/cluster_assignments_v1.csv` | v1 | k-means and Ward labels per region |
| `outputs/cluster_profiles_v1.csv` | v1 | Mean indicators per cluster |
| `outputs/cluster_metrics_v1.csv` | v1 | Inertia and silhouette for k = 2..10 |
| `outputs/cluster_metrics_summary_v1.json` | v1 | Chosen k, silhouette, ARI, feature statistics |
| `outputs/cluster_diagnostics_v1.png` | v1 | Elbow and silhouette chart |
| `outputs/cluster_pca_v1.png` | v1 | Two-component scatter with labels |
| `outputs/powerbi_ready_v1.csv` | v1 | 977 rows, 23 columns |
| `outputs/pipeline.log` | - | Stage log |
| `docs/DATA_SOURCES.md` | 1.0 | Source, dimensions, queries, region universe |
| `docs/METHODOLOGY.md` | 1.0 | Full method with computed numbers |
| `docs/DECISIONS_FOR_REVIEW.md` | 1.0 | Twelve decisions with alternatives |
| `docs/CHANGE_LOG.md` | 1.0 | Cleaning and transformation record |
| `README.md`, `STATUS.md`, `PLAN.md`, `requirements.txt`, `.gitignore` | 1.0 | Project scaffolding |

## 3. Test results (actual output)

Command: `python -m pytest -q`

```
..........                                                               [100%]
10 passed in 0.11s
```

Pipeline run (actual output, abridged):

```
[download] {'regions': 299, 'main_indicators': 5493, 'legal_form': 2845,
            'size_class': 1102, 'rows': 9440}
[clean]    {'rows': 977, 'input_rows': 1104, 'comparable_rows': 57,
            'matching_rows': 57, 'matching_share_pct': 100.0}
[features] {'regions_total': 240, 'regions_used': 239, 'excluded': ['CZ01']}
[cluster]  {'k': 6, 'silhouette': 0.2985, 'ari': 0.6206, 'n_regions': 239,
            'cluster_sizes': {1: 72, 2: 73, 3: 36, 4: 26, 5: 7, 6: 25}}
[export]   {'rows': 977, 'columns': 23}
Pipeline finished in 4.2 seconds.
```

Application check: launched with
`streamlit run app/app.py --server.headless=true --server.port=8601` and
opened in a headless browser; the four tabs (Region table, Cluster scatter,
Cluster profiles, Hungary vs France) rendered three Plotly figures and three
HTML tables with no exception.

## 4. Items the student must check before publishing

1. **Data accuracy.** Re-run `python -m src.run_all` on your machine and
   confirm the numbers above. Compare three regions against the Eurostat data
   browser (for example `HU11` Budapest 2020: 1 800 holdings, 10 690 ha,
   29 572 760 EUR standard output) to confirm that the API decoding is right.
2. **Decisions.** Read `docs/DECISIONS_FOR_REVIEW.md` in full. At minimum,
   accept or override D1 (2020 round), D2 (labour intensity excluded), D5 and
   D6 (definitions of family and large farms) and D8 (k = 6). Each records the
   alternative and its effect.
3. **UNVERIFIED items.** The following are marked UNVERIFIED and must be
   checked or removed before publication:
   - the claim that the French units returned by the table correspond to the
     current NUTS classification (the extract uses 22 continental units plus
     five overseas units; no legal NUTS regulation was consulted);
   - the interpretation of cluster 6 as "Mediterranean horticulture and
     overseas regions" (it is inferred from membership, not from a farm-type
     variable);
   - the generalisation "no Eurostat flags in this extract" applies only to
     the three queries saved on 2026-12-14;
   - the application was verified on a machine without working pandas; it was
     not tested on a machine where pandas is installed, so a reviewer should
     open it once in their own environment.
4. **Cluster interpretation.** Cluster numbers are arbitrary and depend on the
   seed and on k. Never present them as official categories. Check that each
   statement about a cluster matches `outputs/cluster_profiles_v1.csv`, and
   keep the silhouette value (0.2985) in the text so that readers know the
   separation is moderate.
5. **Hungary and France statements.** The figures in README and METHODOLOGY
   come from the 2020 round. If you refresh the data, the 2023 round will
   change coverage and the numbers must be regenerated, not edited by hand.
6. **Licence and attribution.** Eurostat data are re-usable with attribution;
   keep the DOI (10.2908/EF_M_FARMLEG) and the access date in the repository.
7. **AI assistance disclosure.** Check whether your course, scholarship or
   employer requires you to declare AI assistance. If so, state which stages
   were produced with an AI agent, and be ready to explain the pipeline and
   the decisions line by line.
8. **Repository hygiene.** `data/raw/` and `data/processed/` are excluded by
   `.gitignore`; confirm whether you want to commit the extracted CSV files
   (size and licence permitting) so that a reader can inspect the exact data
   without re-downloading.
9. **Environment note.** On the build machine, the application-control policy
   blocked the compiled pandas extension; therefore every stage uses the
   standard library, NumPy or Plotly, and k-means and Ward are implemented in
   `src/clustering_algorithms.py`. If your machine has a working
   scikit-learn, run a cross-check with `KMeans` and
   `AgglomerativeClustering(linkage="ward")`; labels should agree closely at
   k = 6.

## 5. How to reproduce each step in Excel, KNIME or SPSS

The instructions below reproduce the pipeline outside Python. The data file
used is `data/raw/farm_structure_raw_v1.csv` (long format) and the cleaned
file `data/processed/farm_structure_clean_v1.csv` (wide format).

### 5.1 Excel

1. **Get the data.** Open the three URLs listed in
   `data/raw/access_log_v1.json` in a browser and save the JSON responses, or
   download the table from the Eurostat data browser as TSV. Alternatively use
   the prepared files in `data/raw/`.
2. **Long to wide.** Import `farm_structure_raw_v1.csv` with
   *Data > From Text/CSV*. Insert a PivotTable with `geo` and `time` on Rows,
   `unit` on Columns, `value` in Values (Sum). This reproduces the layout of
   `farm_structure_clean_v1.csv`.
3. **Region filter.** Paste the list of codes with an obsolete suffix
   (`(NUTS 2013)`, `(NUTS 2010)`) from `data/raw/geo_labels_v1.json` into a
   helper sheet, then use `VLOOKUP`/`XLOOKUP` to flag and delete those rows,
   plus the `00` placeholders (`LT00`, `LV00`, `CY00`, `LU00`, `MT00` are kept
   because those countries have no finer level).
4. **Derived indicators.** Add columns with formulas:
   `=E2/F2` for average farm size, `=G2/F2` for standard output per farm,
   `=G2/E2` for output per hectare, `=H2/F2` for family share (multiply by 100),
   `=I2/F2` for large-farm share, `=J2/F2` for AWU per farm, `=K2/E2` for LSU
   per hectare. Wrap each in `=IFERROR(...,"")` so that division by zero gives
   an empty cell, exactly as the pipeline does.
5. **Features.** Use `=LOG10(cell)` for holdings, UAA, standard output,
   average size and output per hectare, and `=LN(1+cell)` for livestock
   density. Standardise with `=STANDARDIZE(x, AVERAGE(range), STDEV.S(range))`,
   which reproduces the z-scores.
6. **Clustering.** Excel has no built-in k-means. Either (a) use the XLSTAT or
   Solver add-in, or (b) take the assignment file
   `outputs/cluster_assignments_v1.csv` and use Excel only for profiling:
   `AVERAGEIFS` per cluster on the wide table.
7. **Charts.** Insert a scatter chart of average farm size against output per
   hectare, set both axes to logarithmic scale, and colour by cluster using a
   helper column.

### 5.2 KNIME Analytics Platform

1. **Read.** *CSV Reader* on `data/raw/farm_structure_raw_v1.csv` (or the wide
   file).
2. **Filter the round.** *Row Filter*: `time` = `2020`.
3. **Pivot.** *Pivot* node: group columns `geo`, `time`; pivot column `unit`;
   aggregation `Sum(value)`. This yields holdings, UAA, AWU, LSU and standard
   output per region.
4. **Join legal form and size class.** *Row Filter* the long file on
   `leg_form` = `PER_NTL` and on `so_eur` = `KE_GE100`, then *Joiner* on
   `geo` + `time` to attach family holdings and large holdings.
5. **Region filter.** *Row Filter* with a *Reference Row Filter* (exclude) fed
   by a table of obsolete codes, or a *Rule-based Row Filter* on the label
   suffix.
6. **Derived columns.** *Math Formula* nodes for the ratios (guard with
   `if(denominator == 0, missing, ...)`), then *Missing Value* set to "drop
   rows" to reproduce the complete-case rule.
7. **Transform.** *Math Formula* `log10(x)` and `ln(1+x)`; *Normalizer* with
   "Z-Score" on the eight features.
8. **Cluster.** *k-Means* node (k = 6, seed 42, 10 runs if offered). For model
   selection, wrap it in a *Parameter Optimization Loop* over k = 2..10 and
   compute the silhouette with the *Silhouette Coefficient* node (or an R
   Snippet calling `cluster::silhouette`).
9. **Hierarchical cross-check.** *Hierarchical Clustering* node with Ward
   linkage and squared Euclidean distance; cut the dendrogram at six clusters.
10. **Profiles and charts.** *GroupBy* with mean aggregation per cluster, then
    *Bar Chart* and *Scatter Plot* with logarithmic axes; *CSV Writer* for the
    assignment table.

### 5.3 SPSS

1. **Import.** *File > Open > Data* on `data/processed/farm_structure_clean_v1.csv`.
2. **Select the round.** *Data > Select Cases > If condition is satisfied*:
   `time = 2020`.
3. **Region filter.** *Data > Select Cases* with a condition excluding the
   obsolete codes, or delete those cases after inspecting
   `data/raw/geo_labels_v1.json`.
4. **Derived variables.** *Transform > Compute Variable*: for example
   `avg_size = uaa_ha / n_farms`; use *Transform > Compute Variable* with
   `IF (n_farms > 0)` to reproduce the zero-division protection.
5. **Transformations.** `LOG10()` for size variables and `LN(1 + lsu_per_ha)`
   for livestock density.
6. **Standardise.** *Analyze > Descriptive Statistics > Descriptives*, tick
   "Save standardized values as variables" for the eight features; this
   reproduces the z-scores.
7. **k-means.** *Analyze > Classify > K-Means Cluster*: eight standardised
   variables, number of clusters 6, method "Iterate and classify", maximum
   iterations 300, save cluster membership. For model selection, repeat for
   k = 2..10 and compare the within-cluster sum of squares printed in the
   iteration history (elbow). SPSS does not print a silhouette by default;
   compute it with *Analyze > Classify > Silhouette* if your version provides
   the procedure, or export the distances.
8. **Hierarchical cross-check.** *Analyze > Classify > Hierarchical Cluster*:
   Ward's method, squared Euclidean distance, save range of solutions 6.
9. **Profiles.** *Analyze > Compare Means > Means* with cluster membership as
   the independent variable, or *Analyze > Descriptive Statistics > Explore*.
   Cross-tabulate cluster by country to reproduce the country composition.
10. **Charts.** *Graphs > Chart Builder > Scatter/Dot*, set both axes to
    logarithmic scale, colour by cluster; export the chart at 160 dpi to match
    `outputs/cluster_pca_v1.png` in resolution.

Differences between tools are expected: initialisation, tie-breaking and
floating-point order change individual assignments. Compare cluster profiles
and silhouette values rather than expecting identical labels.
