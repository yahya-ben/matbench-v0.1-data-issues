# The lists

| File | Contents |
|---|---|
| `band-gaps-to-review.csv` | 24 band gaps: 20 with high confidence, 4 marked "likely". Page and entry point to the 1973 table. |
| `glass-conflicts.csv` | 66 alloys with contradicting reports, with every report in the source. AM is amorphous, CR crystalline, AC a mixture of both. |
| `gap-not-closest-to-mean.csv` | 26 compounds for which another value is closer to the mean. "or" means that two values are equally close. |
| `gap-cutoff.csv` | 35 compounds whose values span exactly 0.1 eV. The 21 removed ones have no Matbench ID. |

- **Matbench IDs start at 1:** `mb-glass-0001` is the first row of `matbench_glass`.
- **Row numbers in `source_rows` start at 0:** they count the rows of matminer's `glass_ternary_landolt`.
- **Spelling:** `gap-cutoff.csv` spells compounds as matminer's `expt_gap` does. Matbench may order the elements differently.
