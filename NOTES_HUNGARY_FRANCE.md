# Notes on the Hungary and France figures

The Hungary and France numbers in the README and in the app's "Hungary vs France" tab are **unweighted means of NUTS 2 regional values** (2020 round): 8 Hungarian regions and 27 French regions (22 continental units plus 5 overseas units).

They are not national averages. A national average would weight each region by its number of farms or hectares. The unweighted mean gives Budapest and the small French overseas regions the same weight as large agricultural regions, so:

- Hungary's mean farm size (20.23 ha) is likely higher than the true national average.
- France's mean farm size (66.32 ha) is pulled down by the five overseas regions, which have very small holdings.
- France uses the pre-2016 regional breakdown that the Eurostat table publishes for 2020.

To get national figures, compute total UAA divided by total number of farms per country from `data/processed/farm_structure_clean_v1.csv`. This is listed as a to-do.

The large-farm share uses holdings with standard output of at least EUR 100,000 (`KE_GE100`), the highest class in this table.
