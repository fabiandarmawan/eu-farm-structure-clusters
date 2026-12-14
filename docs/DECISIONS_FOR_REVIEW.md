# Decisions for Review

Every decision below changes or could change the analytical result. The
conservative option was applied; the alternative is listed so that the owner
of the project can review and, if preferred, change it deliberately.

## D1. Survey round used for clustering: 2020

- **Applied:** the 2020 round is the cross-section for features and clusters.
- **Reason:** it is the only round covering all 240 current NUTS 2 regions
  (239 pass the complete-case rule). The 2023 round covers 164 regions at the
  time of extraction.
- **Alternative:** use 2023 (most recent, but 76 regions missing) or pool all
  rounds into a panel with region fixed effects.
- **Effect if changed:** cluster membership and all profile means change.

## D2. Labour intensity excluded from the feature set

- **Applied:** `awu_per_farm` is not a clustering feature.
- **Reason:** annual working units are missing for all 21 Spanish regions,
  both Lithuanian regions and both Slovenian regions in 2020. Including the
  indicator would remove 25 of 240 regions from the clustering.
- **Alternative:** keep the feature and accept 214 clustered regions, or impute
  the Spanish values from a national average.
- **Effect if changed:** Spain, Lithuania and Slovenia disappear from the
  cluster solution; the remaining assignments may shift.

## D3. Complete-case handling instead of imputation

- **Applied:** region `CZ01` is excluded from clustering because livestock
  units are not published for 2020. No value is imputed anywhere.
- **Alternative:** mean or median imputation, or k-nearest-neighbour
  imputation.
- **Effect if changed:** one additional region enters the clustering; imputed
  values would propagate into the standardisation.

## D4. Region filter: placeholders and obsolete NUTS versions

- **Applied:** codes ending in `00` are dropped when the same country reports
  genuine NUTS 2 regions (e.g. `LT00`); single-region member states (EE, CY,
  LU, LV, MT) keep their code. Codes labelled `NUTS 2003/2006/2010/2013` are
  dropped.
- **Alternative:** keep every code returned by the API (299 codes), which
  double-counts countries such as Lithuania and mixes 2013 and 2021
  boundaries.
- **Effect if changed:** duplicated observations and obsolete regions enter the
  clustering and bias the centroids.

## D5. Definition of a family farm

- **Applied:** family farms are holdings held by natural persons (`PER_NTL`).
  The share is `PER_NTL / total holdings`.
- **Reason:** this is the only legal-form category in the table that clearly
  corresponds to a family holding; group holdings (`HLD_GRP`) and common land
  units (`UNIT_CML`) are excluded.
- **Alternative:** add group holdings, or use the legal-person complement
  (`1 - PER_LEG / TOTAL`).
- **Effect if changed:** family-farm shares rise slightly in countries with
  many group holdings.

## D6. Definition of a large farm

- **Applied:** large farms are holdings with a standard output of at least
  100 000 EUR (`KE_GE100`), the highest class published in this table.
- **Alternative:** a lower threshold is not available in this dataset; a
  different table (`ef_kvaarea` or `ef_lus_main`) would allow 50 000 EUR.
- **Effect if changed:** the large-farm share and its cluster separation move.

## D7. Transformations and standardisation

- **Applied:** log10 for holdings, UAA, standard output, average farm size and
  output per hectare; log(1 + x) for livestock density; z-scores with sample
  standard deviation.
- **Alternative:** no transformation, or min-max scaling.
- **Effect if changed:** without log transforms the three largest regions
  dominate the Euclidean distance and the silhouette optimum shifts.

## D8. Number of clusters

- **Applied:** k = 6, chosen by the highest mean silhouette score over
  k = 2..10 (0.2985).
- **Alternative:** the elbow is flat between k = 5 and k = 7; a reviewer may
  prefer k = 5 (silhouette 0.2824, more aggregated) or k = 7 (0.2841).
- **Effect if changed:** cluster profiles merge or split; Hungary keeps its
  Budapest-only cluster only at k >= 6.

## D9. Overseas French regions treated as regions

- **Applied:** `FRY1`-`FRY5` are kept as NUTS 2 regions and form cluster 6
  together with Budapest and Mediterranean horticulture regions.
- **Alternative:** restrict the analysis to metropolitan France and continental
  EU, excluding overseas regions.
- **Effect if changed:** cluster 6 shrinks; French averages change because the
  overseas regions have very small holdings.

## D10. Eurostat flags

- **Applied:** flagged values are kept and documented in `flag_any`; no value
  is dropped or replaced.
- **Reason:** the extract contained no flagged observation
  (`n_flagged_observations` = 0 in every row), so the rule has no effect on
  this run but protects future refreshes.
- **Alternative:** treat `c` (confidential) and `u` (low reliability) as
  missing.
- **Effect if changed:** none for the current extract; may remove values after
  a future update.

## D11. Region codes for France

- **Applied:** the French units are used exactly as the table publishes them
  for the 2020 round: 22 continental units (`FR10`, `FRB0`, `FRC1`, `FRC2`,
  `FRD1`, `FRD2`, `FRE1`, `FRE2`, `FRF1`, `FRF2`, `FRF3`, `FRG0`, `FRH0`,
  `FRI1`, `FRI2`, `FRI3`, `FRJ1`, `FRJ2`, `FRK1`, `FRK2`, `FRL0`, `FRM0`) plus
  the five overseas units (`FRY1`-`FRY5`). No unit is aggregated by hand.
- **Alternative:** aggregate to the 13 metropolitan regions of the current
  NUTS 2016 breakdown (`FRB`, `FRC`, ...), which requires summing components
  and re-deriving the ratios.
- **Effect if changed:** France would contribute 13 instead of 21 continental
  observations and the profile of cluster 4 would change.

## D12. Clustering implementation

- **Applied:** k-means and Ward are implemented in
  `src/clustering_algorithms.py` because the compiled extensions of
  `scikit-learn.cluster` and `scipy.cluster` are blocked by the execution
  policy of the build machine.
- **Validation:** both implementations recover a known three-group partition
  on synthetic data (adjusted Rand index 1.0).
- **Alternative:** run the notebook on a machine where scikit-learn works and
  compare labels; differences would indicate a defect in the local
  implementation.
