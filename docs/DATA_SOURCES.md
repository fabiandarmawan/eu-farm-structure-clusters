# Data Sources

## Eurostat Farm Structure Survey - dataset `ef_m_farmleg`

| Item | Value |
|------|-------|
| Title | Farm indicators by legal status of the holding, utilised agricultural area, type and economic size of the farm and NUTS 2 region |
| Code | `ef_m_farmleg` |
| DOI | 10.2908/EF_M_FARMLEG |
| Source institution | Eurostat |
| Access date | 2026-12-14 (timestamps in `data/raw/access_log_v1.json`) |
| Dissemination update | 2026-12-02 |
| Structure update | 2026-12-01 |
| Survey rounds | 2010, 2013, 2016, 2020, 2023 |
| Observations in table | 6 237 490 |
| Observations extracted | 9 440 (three filtered queries) |
| Metadata | https://ec.europa.eu/eurostat/cache/metadata/en/ef_sims.htm |
| Licence | Eurostat open data, re-use with attribution |

## API access

- Endpoint: `https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/ef_m_farmleg/<key>`
- Format: SDMX-JSON (`format=json`), no API key, public access
- Codelists: `.../sdmx/2.1/codelist/ESTAT/<DIMENSION>/<version>?format=json`
- Every request URL is stored in `data/raw/access_log_v1.json`

## Dimensions (verified against the data)

| Dimension | Values used | Notes |
|-----------|-------------|-------|
| `freq` | `A` | Annual |
| `statinfo` | `TOTAL` | Total, not a survey-specific breakdown |
| `leg_form` | `TOTAL`, `PER_NTL`, `PER_LEG`, `HLD_GRP`, `UNIT_CML` | Only these five categories exist in the table; `PER_PHY`, `ENT_*` and `FARM_*` are **not** disseminated here |
| `farmtype` | `TOTAL` | Farm-type breakdown not extracted |
| `so_eur` | `TOTAL`, `KE_GE0_LT2`, `KE2-7`, `KE8-24`, `KE25-99`, `KE_GE100` | Six standard-output classes; `KE_GE100` = 100 000 EUR or more |
| `uaarea` | `TOTAL` | Area-class breakdown not extracted |
| `unit` | `HLD`, `HA`, `AWU`, `LSU`, `EUR` | `HLD` = holding (count), `HA` = hectare, `AWU` = annual working unit, `LSU` = livestock unit, `EUR` = euro |
| `geo` | 299 codes returned; 240 current NUTS 2 regions retained | See below |
| `time` | 2010, 2013, 2016, 2020, 2023 | FSS rounds only |

## Queries stored in `data/raw/`

| Query | File | Observations | Content |
|-------|------|--------------|---------|
| `main_indicators` | `ef_m_farmleg_main_indicators_2026-12-14.json` | 5 493 | holdings, UAA, AWU, LSU, standard output per region and round |
| `legal_form` | `ef_m_farmleg_legal_form_2026-12-14.json` | 2 845 | holdings by legal form |
| `size_class` | `ef_m_farmleg_size_class_2026-12-14.json` | 1 102 | holdings with standard output >= 100 000 EUR |
| combined | `farm_structure_raw_v1.csv` | 9 440 rows | long format, one observation per row |
| codelist cache | `geo_labels_v1.json` | - | English labels for all geo codes |

## Indicators extracted and derived

Extracted: number of holdings, utilised agricultural area, standard output,
annual working units, livestock units, holdings by legal form, holdings with
standard output of at least 100 000 EUR.

Derived (computed in `src/clean.py`):

| Indicator | Formula | Unit |
|-----------|---------|------|
| Average farm size | UAA / holdings | ha per holding |
| Standard output per farm | standard output / holdings | EUR per holding |
| Standard output per hectare | standard output / UAA | EUR per ha |
| Family-farm share | `PER_NTL` / holdings | percent |
| Large-farm share | `KE_GE100` holdings / holdings | percent |
| Annual working units per farm | AWU / holdings | AWU per holding |
| Livestock units per hectare | LSU / UAA | LSU per ha |

## Region universe

The API returned 299 codes. The cleaning stage keeps 240 current NUTS 2
regions:

- country placeholders ending in `00` are dropped when the same country also
  reports genuine regions (e.g. `LT00` next to `LT01`/`LT02`); single-region
  member states keep their code (`EE00`, `CY00`, `LU00`, `LV00`, `MT00`);
- codes labelled `NUTS 2003/2006/2010/2013` in the codelist are dropped as
  superseded (for example `FR21`-`FR83`, `FRA1`-`FRA5`, `FR91`-`FR94`,
  `HU10`).

Hungary: `HU11`, `HU12`, `HU21`, `HU22`, `HU23`, `HU31`, `HU32`, `HU33`.

France: `FR10`, `FRB0`, `FRC1`, `FRC2`, `FRD1`, `FRD2`, `FRE1`, `FRE2`,
`FRF1`, `FRF2`, `FRF3`, `FRG0`, `FRH0`, `FRI1`, `FRI2`, `FRI3`, `FRJ1`,
`FRJ2`, `FRK1`, `FRK2`, `FRL0`, `FRM0`, plus `FRY1`-`FRY5`.

## Known limitations of the source

1. Rounds are four-yearly (2010, 2013, 2016, 2020, 2023) and not every country
   reports every round.
2. NUTS boundaries changed between rounds; obsolete codes are excluded, so
   time comparisons within the cleaned file only cover stable regions.
3. Some cells are suppressed for confidentiality and are absent from the API
   response (for example `AWU` for all Spanish regions in 2020).
4. Legal form and standard-output classes are coarser than the full Eurostat
   code lists; only the five and six values listed above exist.
5. The table publishes regional detail for France in 22 continental units plus
   five overseas units; aggregating to the 13 current metropolitan regions
   would require manual summation.
