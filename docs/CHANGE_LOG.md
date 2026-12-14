# Change Log

Chronological record of every cleaning and transformation step. Each entry states what changed, how many rows or cells were affected, and why the step was taken.

## Stage 3 - download and cleaning

2026-12-14 01:14:12

Raw extract: 9440 observations (legal_form=2845, main_indicators=5493, size_class=1102).

Pivoted to 1104 region-year rows, one row per NUTS 2 region and survey year.

Region filter: 977 rows kept, 3 rows dropped as country placeholders (codes ending in 00) and 124 rows dropped because the codelist label marks them as superseded NUTS versions (NUTS 2003, 2006, 2010 or 2013). The raw extract is unchanged.

Values were parsed as numeric; Eurostat status flags were kept in the columns flag_any and n_flagged_observations and were not used to remove values.

Derived indicators use zero-division protection; a ratio is left empty when the denominator is zero or missing.

Legal-form consistency: 57 of 57 comparable rows match the published total within 1 percent (100.0 percent).

Missing values per indicator:
- n_farms: 0 of 977 rows missing (0.0 percent)
- uaa_ha: 0 of 977 rows missing (0.0 percent)
- so_eur_total: 3 of 977 rows missing (0.31 percent)
- awu: 22 of 977 rows missing (2.25 percent)
- lsu: 2 of 977 rows missing (0.2 percent)
- n_natural_person_holdings: 0 of 977 rows missing (0.0 percent)
- n_legal_person_holdings: 4 of 977 rows missing (0.41 percent)
- n_group_holdings: 603 of 977 rows missing (61.72 percent)
- n_common_land_units: 826 of 977 rows missing (84.54 percent)
- n_large_farms_ge100k: 2 of 977 rows missing (0.2 percent)
- avg_farm_size_ha: 0 of 977 rows missing (0.0 percent)
- so_per_farm_eur: 3 of 977 rows missing (0.31 percent)
- so_per_ha_eur: 3 of 977 rows missing (0.31 percent)
- family_farm_share_pct: 0 of 977 rows missing (0.0 percent)
- large_farm_share_pct: 2 of 977 rows missing (0.2 percent)
- awu_per_farm: 22 of 977 rows missing (2.25 percent)
- lsu_per_ha: 2 of 977 rows missing (0.2 percent)


## Stage 4 - feature construction

2026-12-14 01:14:12

Selection: survey round 2020 (240 regions available).

Transformations applied:
- log10_n_farms: base-10 logarithm; applied to right-skewed size variables (source: n_farms)
- log10_uaa_ha: base-10 logarithm; applied to right-skewed size variables (source: uaa_ha)
- log10_so_eur: base-10 logarithm; applied to right-skewed size variables (source: so_eur_total)
- log10_avg_farm_size_ha: base-10 logarithm; applied to right-skewed size variables (source: avg_farm_size_ha)
- log10_so_per_ha_eur: base-10 logarithm; applied to right-skewed size variables (source: so_per_ha_eur)
- log1p_lsu_per_ha: log(1 + x); applied to the skewed livestock density ratio (source: lsu_per_ha)
- family_farm_share_pct: no transformation; share or ratio already on a bounded scale (source: family_farm_share_pct)
- large_farm_share_pct: no transformation; share or ratio already on a bounded scale (source: large_farm_share_pct)

Complete-case filter: 239 of 240 regions kept; 1 regions excluded because at least one feature is missing (no imputation).

Standardisation: z-scores computed with the sample standard deviation across the retained regions; means and standard deviations are stored in the cluster metrics output.


## Stage 5 - clustering

2026-12-14 01:14:16

Input: 239 regions, 8 standardised features, survey round 2020.

Model selection: k chosen by the highest mean silhouette score in k = 2..10; selected k = 6 (silhouette 0.2985).

Diagnostics:
- k=2: inertia 1430.0, silhouette 0.2490
- k=3: inertia 1152.4, silhouette 0.2407
- k=4: inertia 952.9, silhouette 0.2631
- k=5: inertia 785.2, silhouette 0.2824
- k=6: inertia 684.5, silhouette 0.2985
- k=7: inertia 618.5, silhouette 0.2841
- k=8: inertia 566.2, silhouette 0.2543
- k=9: inertia 523.2, silhouette 0.2470
- k=10: inertia 481.5, silhouette 0.2503

Agreement between k-means and Ward hierarchical clustering: Adjusted Rand Index 0.6206.

Cluster profiles (means of untransformed indicators):
- Cluster 1: 72 regions (AT:5,BG:5,CZ:7,DE:20,DK:2,EE:1,EL:1,ES:7,FI:4,FR:1,HU:3,IT:1,LT:1,LU:1,PL:1,SE:8,SK:4); mean farm size 57.3517 ha, family share 89.1244 percent, large-farm share 17.2394 percent
- Cluster 2: 73 regions (AT:3,BG:1,DE:1,EL:7,ES:7,HR:3,HU:4,IE:3,IT:15,LT:1,LV:1,PL:16,PT:3,RO:7,SI:1); mean farm size 16.0217 ha, family share 97.4607 percent, large-farm share 6.5051 percent
- Cluster 3: 36 regions (BE:9,DE:9,DK:3,ES:2,IT:1,NL:12); mean farm size 44.8013 ha, family share 88.2168 percent, large-farm share 50.8308 percent
- Cluster 4: 26 regions (DE:5,FR:21); mean farm size 105.3913 ha, family share 57.4519 percent, large-farm share 49.5862 percent
- Cluster 5: 7 regions (AT:1,BE:2,DE:3,FI:1); mean farm size 42.4259 ha, family share 78.5373 percent, large-farm share 42.4975 percent
- Cluster 6: 25 regions (CY:1,EL:5,ES:1,FR:5,HR:1,HU:1,IT:4,MT:1,PT:4,RO:1,SI:1); mean farm size 5.568 ha, family share 96.7625 percent, large-farm share 4.8855 percent

Hungarian regions: Budapest (HU11) = 6, Pest (HU12) = 1, Közép-Dunántúl (HU21) = 1, Nyugat-Dunántúl (HU22) = 2, Dél-Dunántúl (HU23) = 2, Észak-Magyarország (HU31) = 1, Észak-Alföld (HU32) = 2, Dél-Alföld (HU33) = 2

French regions: Ile de France (FR10) = 4, Centre — Val de Loire (FRB0) = 4, Bourgogne (FRC1) = 4, Franche-Comté (FRC2) = 4, Basse-Normandie (FRD1) = 4, Haute-Normandie (FRD2) = 4, Nord-Pas de Calais (FRE1) = 4, Picardie (FRE2) = 4, Alsace (FRF1) = 4, Champagne-Ardenne (FRF2) = 4, Lorraine (FRF3) = 4, Pays de la Loire (FRG0) = 4, Bretagne (FRH0) = 4, Aquitaine (FRI1) = 4, Limousin (FRI2) = 4, Poitou-Charentes (FRI3) = 4, Languedoc-Roussillon (FRJ1) = 4, Midi-Pyrénées (FRJ2) = 4, Auvergne (FRK1) = 4, Rhône-Alpes (FRK2) = 4, Provence-Alpes-Côte d’Azur (FRL0) = 4, Corse (FRM0) = 1, Guadeloupe (FRY1) = 6, Martinique (FRY2) = 6, Guyane (FRY3) = 6, La Réunion (FRY4) = 6, Mayotte (FRY5) = 6


## Stage 6 - Power BI export

2026-12-14 01:14:16

Wrote 977 rows and 23 columns to powerbi_ready_v1.csv. Column names carry their unit; boolean country flags IsHungary and IsFrance were added for slicers. Regions without a cluster assignment (outside the 2020 complete-case sample) keep an empty ClusterId.


## Stage 3 - download and cleaning

2026-12-14 01:17:08

Raw extract: 9440 observations (legal_form=2845, main_indicators=5493, size_class=1102).

Pivoted to 1104 region-year rows, one row per NUTS 2 region and survey year.

Region filter: 977 rows kept, 3 rows dropped as country placeholders (codes ending in 00) and 124 rows dropped because the codelist label marks them as superseded NUTS versions (NUTS 2003, 2006, 2010 or 2013). The raw extract is unchanged.

Values were parsed as numeric; Eurostat status flags were kept in the columns flag_any and n_flagged_observations and were not used to remove values.

Derived indicators use zero-division protection; a ratio is left empty when the denominator is zero or missing.

Legal-form consistency: 57 of 57 comparable rows match the published total within 1 percent (100.0 percent).

Missing values per indicator:
- n_farms: 0 of 977 rows missing (0.0 percent)
- uaa_ha: 0 of 977 rows missing (0.0 percent)
- so_eur_total: 3 of 977 rows missing (0.31 percent)
- awu: 22 of 977 rows missing (2.25 percent)
- lsu: 2 of 977 rows missing (0.2 percent)
- n_natural_person_holdings: 0 of 977 rows missing (0.0 percent)
- n_legal_person_holdings: 4 of 977 rows missing (0.41 percent)
- n_group_holdings: 603 of 977 rows missing (61.72 percent)
- n_common_land_units: 826 of 977 rows missing (84.54 percent)
- n_large_farms_ge100k: 2 of 977 rows missing (0.2 percent)
- avg_farm_size_ha: 0 of 977 rows missing (0.0 percent)
- so_per_farm_eur: 3 of 977 rows missing (0.31 percent)
- so_per_ha_eur: 3 of 977 rows missing (0.31 percent)
- family_farm_share_pct: 0 of 977 rows missing (0.0 percent)
- large_farm_share_pct: 2 of 977 rows missing (0.2 percent)
- awu_per_farm: 22 of 977 rows missing (2.25 percent)
- lsu_per_ha: 2 of 977 rows missing (0.2 percent)


## Stage 4 - feature construction

2026-12-14 01:17:08

Selection: survey round 2020 (240 regions available).

Transformations applied:
- log10_n_farms: base-10 logarithm; applied to right-skewed size variables (source: n_farms)
- log10_uaa_ha: base-10 logarithm; applied to right-skewed size variables (source: uaa_ha)
- log10_so_eur: base-10 logarithm; applied to right-skewed size variables (source: so_eur_total)
- log10_avg_farm_size_ha: base-10 logarithm; applied to right-skewed size variables (source: avg_farm_size_ha)
- log10_so_per_ha_eur: base-10 logarithm; applied to right-skewed size variables (source: so_per_ha_eur)
- log1p_lsu_per_ha: log(1 + x); applied to the skewed livestock density ratio (source: lsu_per_ha)
- family_farm_share_pct: no transformation; share or ratio already on a bounded scale (source: family_farm_share_pct)
- large_farm_share_pct: no transformation; share or ratio already on a bounded scale (source: large_farm_share_pct)

Complete-case filter: 239 of 240 regions kept; 1 regions excluded because at least one feature is missing (no imputation).

Standardisation: z-scores computed with the sample standard deviation across the retained regions; means and standard deviations are stored in the cluster metrics output.


## Stage 5 - clustering

2026-12-14 01:17:11

Input: 239 regions, 8 standardised features, survey round 2020.

Model selection: k chosen by the highest mean silhouette score in k = 2..10; selected k = 6 (silhouette 0.2985).

Diagnostics:
- k=2: inertia 1430.0, silhouette 0.2490
- k=3: inertia 1152.4, silhouette 0.2407
- k=4: inertia 952.9, silhouette 0.2631
- k=5: inertia 785.2, silhouette 0.2824
- k=6: inertia 684.5, silhouette 0.2985
- k=7: inertia 618.5, silhouette 0.2841
- k=8: inertia 566.2, silhouette 0.2543
- k=9: inertia 523.2, silhouette 0.2470
- k=10: inertia 481.5, silhouette 0.2503

Agreement between k-means and Ward hierarchical clustering: Adjusted Rand Index 0.6206.

Cluster profiles (means of untransformed indicators):
- Cluster 1: 72 regions (AT:5,BG:5,CZ:7,DE:20,DK:2,EE:1,EL:1,ES:7,FI:4,FR:1,HU:3,IT:1,LT:1,LU:1,PL:1,SE:8,SK:4); mean farm size 57.3517 ha, family share 89.1244 percent, large-farm share 17.2394 percent
- Cluster 2: 73 regions (AT:3,BG:1,DE:1,EL:7,ES:7,HR:3,HU:4,IE:3,IT:15,LT:1,LV:1,PL:16,PT:3,RO:7,SI:1); mean farm size 16.0217 ha, family share 97.4607 percent, large-farm share 6.5051 percent
- Cluster 3: 36 regions (BE:9,DE:9,DK:3,ES:2,IT:1,NL:12); mean farm size 44.8013 ha, family share 88.2168 percent, large-farm share 50.8308 percent
- Cluster 4: 26 regions (DE:5,FR:21); mean farm size 105.3913 ha, family share 57.4519 percent, large-farm share 49.5862 percent
- Cluster 5: 7 regions (AT:1,BE:2,DE:3,FI:1); mean farm size 42.4259 ha, family share 78.5373 percent, large-farm share 42.4975 percent
- Cluster 6: 25 regions (CY:1,EL:5,ES:1,FR:5,HR:1,HU:1,IT:4,MT:1,PT:4,RO:1,SI:1); mean farm size 5.568 ha, family share 96.7625 percent, large-farm share 4.8855 percent

Hungarian regions: Budapest (HU11) = 6, Pest (HU12) = 1, Közép-Dunántúl (HU21) = 1, Nyugat-Dunántúl (HU22) = 2, Dél-Dunántúl (HU23) = 2, Észak-Magyarország (HU31) = 1, Észak-Alföld (HU32) = 2, Dél-Alföld (HU33) = 2

French regions: Ile de France (FR10) = 4, Centre — Val de Loire (FRB0) = 4, Bourgogne (FRC1) = 4, Franche-Comté (FRC2) = 4, Basse-Normandie (FRD1) = 4, Haute-Normandie (FRD2) = 4, Nord-Pas de Calais (FRE1) = 4, Picardie (FRE2) = 4, Alsace (FRF1) = 4, Champagne-Ardenne (FRF2) = 4, Lorraine (FRF3) = 4, Pays de la Loire (FRG0) = 4, Bretagne (FRH0) = 4, Aquitaine (FRI1) = 4, Limousin (FRI2) = 4, Poitou-Charentes (FRI3) = 4, Languedoc-Roussillon (FRJ1) = 4, Midi-Pyrénées (FRJ2) = 4, Auvergne (FRK1) = 4, Rhône-Alpes (FRK2) = 4, Provence-Alpes-Côte d’Azur (FRL0) = 4, Corse (FRM0) = 1, Guadeloupe (FRY1) = 6, Martinique (FRY2) = 6, Guyane (FRY3) = 6, La Réunion (FRY4) = 6, Mayotte (FRY5) = 6


## Stage 6 - Power BI export

2026-12-14 01:17:11

Wrote 977 rows and 23 columns to powerbi_ready_v1.csv. Column names carry their unit; boolean country flags IsHungary and IsFrance were added for slicers. Regions without a cluster assignment (outside the 2020 complete-case sample) keep an empty ClusterId.

