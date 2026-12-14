# Project Plan

## Stage 1: Scaffold (COMPLETED)
- Create folder structure: data/raw, data/processed, src, app, docs, tests, outputs
- Create .gitignore, requirements.txt, README.md skeleton, STATUS.md, PLAN.md
- Initialize git repository

## Stage 2: Data Discovery
- Use Eurostat public API to discover Farm Structure Survey datasets
- Verify dataset codes, dimensions, and available years
- Candidate datasets: ef_m_farmleg, ef_mainfarm (verify actual codes)
- Select manageable indicator set: number of farms, utilised agricultural area, average farm size, share of family farms, share of large farms by standard output
- Document chosen datasets, years, units in docs/DATA_SOURCES.md with access date

## Stage 3: Download and Clean
- Write src/download.py to fetch data from Eurostat API
- Write src/clean.py to handle Eurostat flags (':', flagged values), standardize region codes and labels, check types
- Keep raw files in data/raw/ (read-only)
- Produce data/processed/farm_structure_clean_v1.csv
- Produce data-quality summary (row counts before/after, missing values per indicator)
- Record cleaning steps in docs/CHANGE_LOG.md

## Stage 4: Features
- Build region-level feature table (one row per NUTS 2 region)
- Apply sensible transformations (log for skewed size variables, standardization)
- Document each transformation

## Stage 5: Clustering
- Run k-means and hierarchical clustering
- Choose k using elbow method and silhouette score
- Report computed metrics
- Save assignments to outputs/cluster_assignments_v1.csv
- Save charts to outputs/
- Write cluster profiles using computed values
- Add specific section on Hungarian and French regions

## Stage 6: Streamlit App
- Write app/app.py with:
  - Region table
  - Cluster map or scatter plot
  - Cluster profile view
  - Hungary vs France comparison
- Ensure runs with `streamlit run app/app.py`
- Export outputs/powerbi_ready_v1.csv with clean column names

## Stage 7: Tests and Reproducibility
- Add basic tests: schema checks, no duplicate region-year rows, clusters cover all regions
- Run tests and report actual results
- Add single entry command: `python -m src.run_all`
- Confirm it reruns from raw data

## Stage 8: Documentation
- Complete README.md (purpose, data sources, method, how to run, results summary, limitations, reproducibility)
- Write docs/METHODOLOGY.md
- State limitations honestly: survey year differences, region boundary changes, clustering is descriptive not causal
- Write docs/REVIEW_CHECKLIST.md (final output)