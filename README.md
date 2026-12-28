# Issues in three Matbench v0.1 datasets

`matbench_glass`, `matbench_expt_gap` and `matbench_expt_is_metal` do not fully match their descriptions. We also flag 20 band gaps for review, because the 1973 table behind them points to a misread name, a wrong composition or an estimate. **The leaderboards barely move.** The only change we found is that second and third place for band gaps swap, and one of these two submissions is [already under review](https://github.com/materialsproject/matbench/issues/395).

| | Issue | Affected |
|---|---|---|
| 1 | Alloys with contradicting reports were kept and labelled as glass | 66 of 5,680 alloys in `matbench_glass` |
| 2 | The lowest band gap was kept instead of the one closest to the mean | 26 compounds in `matbench_expt_gap` |
| 3 | Rounding removed compounds that sit exactly on the 0.1 eV limit | 21 compounds missing from `matbench_expt_gap` |
| 4 | Names that look misread, wrong compositions, and estimates instead of measurements | 20 band gaps to review in `matbench_expt_gap` |
| 5 | Automatminer's stored predictions may sit at the wrong compounds, cause unknown | All three tasks |

The affected compounds are in [lists](lists), with their Matbench IDs. `python check.py --models` recomputes the numbers in this note from the official files, without any packages. It cannot check how we read the 1973 table.

*Status: not peer reviewed. Most of the work was done by two AI models, see [Credits](#credits).*

## What to do

If you use the data:

- Report band-gap results with and without the 20 entries marked "high" in [this list](lists/band-gaps-to-review.csv).
- Treat the [66 alloys](lists/glass-conflicts.csv) as uncertain.
- Do not compare Automatminer with other models compound by compound in these three tasks until section 5 is explained.

If you maintain it, we suggest:

- **v0.1:** correct the descriptions and leave the data alone, so that scores stay comparable.
- **A next version:** change the lines shown below and review the 20 entries.
- **Automatminer:** compare the results file with the original predictions, IDs and folds, if they still exist. Otherwise add a warning next to it.

## 1. Contradicting glass reports

The [description](https://hackingmaterials.lbl.gov/matminer/dataset_summary.html#matbench-glass) says that "all reports agreed on the classification designation". The [script](https://github.com/materialsproject/matbench/blob/102cff4f2765abf6222348b98e65f65957b6e77e/scripts/mbv01/glass.py#L50-L56) checks this with `any` twice:

```python
any_gfa = any(per_comp_gfa)
all_gfa = any(per_comp_gfa)  # all(per_comp_gfa) would test for agreement
```

So the check never fires, and one glass report is enough for the label "glass". Example: Al86Co12Fe2 (`mb-glass-0188`) has two melt-spinning entries in the source, one glass and one crystalline.

In 45 of the 66 alloys, reports disagree for the same formula and method. In 25 of those, glass stands against fully crystalline. Both can be true, because the source does not list conditions such as the cooling rate.

"Glass if any report says so" can be a sensible rule, and [matminer's loader](https://github.com/hackingmaterials/matminer/blob/9b46b2d85e0bb276e1bbe5affdb7f3e7e2d6050a/src/matminer/datasets/convenience_loaders.py#L177-L178) for the same source follows it too. But then the description should say so.

Two smaller cases:

- `matbench_expt_is_metal` has the [same line](https://github.com/materialsproject/matbench/blob/102cff4f2765abf6222348b98e65f65957b6e77e/scripts/mbv01/expt_is_metal.py#L50-L56). It affects one compound: CoPbO3 (`mb-expt-is-metal-0930`) is listed with 0 and with 0.28 eV, and is labelled a metal.
- Zr15Si302 (`mb-glass-4935`) comes from the source entry `Si1510Zr75`, whose percentages add up to 1,585. It is probably Si15W10Zr75 with a lost W. We have not checked the original diagram.

## 2. The lowest value instead of the closest to the mean

For compounds with several values, the [description](https://hackingmaterials.lbl.gov/matminer/dataset_summary.html#matbench-expt-gap) promises "the closest experimental value to the mean experimental value". The [script](https://github.com/materialsproject/matbench/blob/102cff4f2765abf6222348b98e65f65957b6e77e/scripts/mbv01/expt_gap.py#L58-L62) takes the smallest difference without `abs()`, so the lowest value always wins:

```python
gap_diffs = per_comp_gaps - mean_gap  # (per_comp_gaps - mean_gap).abs() would give the distance
min_gap_diff = gap_diffs.min()
```

All 134 compounds with differing values hold their lowest one. In [26 of them](lists/gap-not-closest-to-mean.csv) another value is closer to the mean. In 106 another value is equally close, so a next version also needs a rule for ties. In the other 2 the lowest value is the closest.

The effect is small: the kept values are 0.026 eV below the mean on average.

## 3. The 0.1 eV limit

Compounds whose values span "more than a 0.1eV range" were removed. The [comparison](https://github.com/materialsproject/matbench/blob/102cff4f2765abf6222348b98e65f65957b6e77e/scripts/mbv01/expt_gap.py#L52-L53) uses floating-point numbers, so a spread of exactly 0.1 eV goes either way:

- CsI, 6.3 to 6.4 eV: computed as 0.10000000000000053 and removed.
- Cd3P2, 0.5 to 0.6 eV: computed as 0.09999999999999998 and kept.

Of [35 such compounds](lists/gap-cutoff.csv), 21 were removed. Exact decimal arithmetic would keep all 35. Rounding the spread to 6 decimals does the same for this dataset.

## 4. Band gaps to review

The band gaps come from a [2018 dataset](https://doi.org/10.1021/acs.jpclett.8b00124) that partly draws on a [table from 1973](https://srd.nist.gov/jpcrdreprint/1.3253115.pdf). We compared the two and flag 20 entries with high confidence.

**Seven names that look misread.** In some rows of the printed table the crossbar of the "e" is missing. In the dataset, Te became Tc, Se became Sc and Ge became Co. We do not know at which step this happened.

![Seven rows of the 1973 table in which the letter e looks like a c, each with its neighbours](figures/misread-names.png)

*Rows 115, 370, 483, 558, 878, 1162 and 1307 of the 1973 table, with their neighbours (Strehlow and Cook, J. Phys. Chem. Ref. Data 2, 163).*

| Matbench says | Gap (eV) | Probable compound | What the 1973 table shows |
|---|---:|---|---|
| ZnTc | 2.37 | ZnTe | Cites ["Optical Properties of Zinc Telluride"](https://doi.org/10.1103/PhysRev.156.825) |
| ScHg | 0.24 | HgSe | Cites a [paper](https://doi.org/10.1103/PhysRev.138.A829) whose abstract gives 0.24 eV for mercuric selenide |
| ScCd | 1.71 | CdSe | Cites a [paper](https://doi.org/10.1103/PhysRev.132.2450) on CdS and CdSe |
| Mg2Co | 0.66 | Mg2Ge | Cites ["Photoconductivity in Mg2Si and Mg2Ge"](https://doi.org/10.1016/0022-3697%2864%2990023-X) |
| GaTc | 1.42 | GaTe | Cites a book chapter that is probably the one on thin gallium telluride films |
| Sm2Sc3 | 2.3 | Sm2Se3 | The next row is Sm2Se3 with the same value |
| Sc2Fe | 0.77 | FeSe2 | Cites a paper on compounds of the FeS2 type. 0.77 is the middle of a printed range for an activation energy |

The models disagree with these answers too. 15 submissions made 105 predictions for the seven names, and 95 are below 0.1 eV. (Not counted: the dummy, one duplicate, Automatminer because of section 5, and Darwin because it [may have seen the answers](https://github.com/materialsproject/matbench/issues/395).)

**Eleven estimates or calculations.** The 1973 table flags matching values as estimated or calculated. Ten go back to [empirical formulas from 1960](https://doi.org/10.1016/0022-3697%2860%2990156-6): Na2S, Na2Se, K2S, K2Se, K2Te, Mg3P2, GeI2, Cd3Bi2, AlBi and GaBi. BeS comes from a [calculation from 1970](https://doi.org/10.1103/PhysRevB.2.1852). Such a value can be right, but it is not a measurement.

**Two wrong compositions.** According to remarks in the 1973 table, UO (1.5 eV) is U3O8, and MnSi (0.6 eV) is MnSi1.67 to MnSi1.73.

Four more entries are likely wrong but less certain: SiSb, ZrC, NiTe and TaN.

**Why the clean-up missed them:** it removes compounds whose values disagree, and each of these has only one row in the source. ZnTe has 18 rows between 2.1 and 2.4 eV and was removed. "ZnTc" has one and stayed. In all, 2,016 of the 2,154 nonzero band gaps in the benchmark (94%) rest on a single source row.

**Where else they are:**

- `matbench_expt_is_metal` has the same 20 compounds, all labelled nonmetal. We do not claim that these labels are wrong, because an estimated gap can still give the right label.
- `expt_gap_kingsbury` in matminer is a copy of the dataset and has the same 20 values.
- [RealMat-BaG](https://arxiv.org/abs/2604.25568), a benchmark from 2026 that builds on Matbench, has five of the estimates in its [training file](https://github.com/Shef-AIRE/bandgap-benchmark/blob/2ea6e2ffd7d386ea7a22ff2c6baec698b172ed45/data/fine_tune/train_data.json) (Na2Se, K2S, K2Te, GeI2 and BeS). We found none in its test file.

## 5. Automatminer's stored predictions

Several things in the stored [results file](https://github.com/materialsproject/matbench/tree/102cff4f2765abf6222348b98e65f65957b6e77e/benchmarks/matbench_v0.1_automatminer_expressv2020) look wrong. We do not know exactly what happened, and we could not restore an order.

**The compounds.** Models usually agree on which compounds stand out. So among compounds with the same answer, the predictions of different models rise and fall together. We compared each submission with the average of the others (1 is full agreement, 0 is none):

| Compounds with the same answer | Number | Automatminer | Random order (95%) | Other submissions |
|---|---:|---:|---:|---:|
| Band gap, answer shared by 2 to 5 | 704 | 0.20 | ±0.17 | 0.54 to 0.83 |
| Band gap, answer shared by 6 or more | 1,333 | 0.01 | ±0.07 | 0.55 to 0.85 |
| Band gap, listed as zero | 2,450 | 0.00 | ±0.04 | 0.51 to 0.84 |
| Metals | 2,451 | 0.00 | ±0.04 | 0.63 to 0.89 |
| Nonmetals | 2,470 | -0.02 | ±0.04 | 0.61 to 0.87 |
| Glass | 4,035 | 0.00 | ±0.03 | 0.52 to 0.87 |
| Not glass | 1,645 | 0.03 | ±0.05 | 0.43 to 0.90 |

Automatminer's average error is normal (0.42 eV, random forest 0.45 eV). So it looks as if predictions were exchanged among compounds with the same answer, which would not change the total error. In four other tasks with many equal answers (`matbench_log_gvrh`, `matbench_log_kvrh`, `matbench_perovskites` and `matbench_phonons`), Automatminer agrees with the others as expected (0.62 to 0.83). Those tasks give the models a crystal structure. The three affected ones give only a formula. So does `matbench_steels`, which has too few equal answers to test.

**The models.** The file also names the model behind each fold. Two things do not fit:

- Two band-gap folds name a forest, which averages training answers. No answer is negative, so a forest cannot predict a negative gap. Yet 59 predictions in these folds are negative. Two of them belong to compounds with a unique answer (MnF2 and Ni2Te3O8), so an exchange among equal answers cannot explain them.
- One fold in `matbench_mp_e_form` names XGBoost. The [description](https://github.com/materialsproject/matbench/blob/102cff4f2765abf6222348b98e65f65957b6e77e/benchmarks/matbench_v0.1_automatminer_expressv2020/info.json) says that all data came from Automatminer 1.0.3.20200727 with the "same config (express, default)". That configuration does not offer XGBoost, which was [switched off](https://github.com/hackingmaterials/automatminer/commit/15d10e36599d07eca2e7cf40d148501a839875e7) in November 2019. Undoing that change is not enough either, because the old options did not include the recorded `min_child_weight` of 14.

**The settings.** The [notebook](https://github.com/materialsproject/matbench/blob/102cff4f2765abf6222348b98e65f65957b6e77e/benchmarks/matbench_v0.1_automatminer_expressv2020/notebook.ipynb) next to the file runs the "express" preset, which [searches](https://github.com/hackingmaterials/automatminer/blob/v1.0.3.20200727/automatminer/presets.py#L74-L78) for 60 minutes with a population of 20. It then writes other settings into the file by hand: 1,440 minutes and a population of 200. Its text also speaks of 24 hours per task, so the original runs may have used these longer settings.

**The number format.** Six folds (two each in `matbench_log_gvrh`, `matbench_perovskites` and `matbench_phonons`) hold all their 12,472 predictions in the short form of single-precision numbers. The scikit-learn models named there normally return double precision. This may be harmless, because a conversion while saving the numbers would look the same.

**The cause is open.** A customized search, or a notebook that differs from the original run, could explain the settings and the XGBoost model. We found nothing that links them to the order of the compounds.

The file holds the same predictions and models as the first upload in April 2021. We cannot tell whether the stored scores are those of the original models.

## Effect on the leaderboards

We rescored the stored predictions (as of 26 December 2026) and did not retrain any model. Automatminer is left out because of section 5.

| Change | Submissions | Largest shift in a score | Places that change |
|---|---:|---:|---|
| Band gaps without the 20 entries | 18 | 0.0028 eV | Darwin and chem_gap_lgbm swap second and third place |
| Band gaps with the 26 values corrected | 18 | 0.0001 eV | None |
| Metals without the 20 entries and CoPbO3 | 9 | 0.0016 | None |
| Glass without the 66 alloys | 10 | 0.0020 | None |

Metals and glass are scored by balanced accuracy here. With ROC AUC, for the submissions that store probabilities, the largest shifts are 0.0012 and 0.0030, again without a change in places.

The swap says little about the two models. They are 0.0005 eV apart, and putting back GaTc or Sm2Sc3 alone reverses it. Darwin is also [under review](https://github.com/materialsproject/matbench/issues/395) because it may have been trained on test data. Without Darwin, no place changes.

The 21 removed compounds cannot be tested, because no predictions exist for them.

## Limits

- We only checked band gaps that we could trace to the 1973 table, which covers elements and two-element compounds. The rest is unchecked.
- We relied on the table, its remarks and its citations, and did not read every cited paper.
- Contradicting reports do not prove that an alloy cannot form a glass.
- We found no earlier report of these issues, but we may have missed one. Two related points were known: the zero band gaps [are not measurements](https://arxiv.org/abs/2311.13778), and the 2018 file [does not give a source per value](https://matsci.org/t/references-for-expt-gap-dataset/3516). An [earlier audit](https://github.com/maruyamakoju/reprolab/blob/master/reports/paper-003-matbench-audit.md) recomputed the stored scores from the stored predictions, which is a different test.

## Credits

This was a fun project, coordinated by a human, and mainly done by two amazing (AI) colleagues: Codex and Claude.

I chose the hunt, set the rules, tracked down papers and made the decisions. Claude (Opus 5.6) led the investigation and wrote the note. OpenAI Codex (GPT-6.3 Astra in the final review) checked the data and the code independently, found the rounding problem, identified the likely source behind GaTe, tested other explanations and corrected several overstatements.

None of this would have been possible without the Matbench team, who published their data, their scripts and every submission's predictions.

## Citation

If you use this note or the lists, please cite:

```bibtex
@misc{benmahane2026matbench,
  author = {Benmahane, Yahya},
  title  = {Issues in three {Matbench} v0.1 datasets},
  year   = {2026},
  url    = {https://github.com/yahya-ben/matbench-v0.1-data-issues},
  note   = {Version 1.0. Technical note, not peer reviewed}
}
```

If you use the datasets themselves, please also cite the [Matbench paper](https://doi.org/10.1038/s41524-020-00406-3).

## Licence

Text and lists: [CC BY 4.0](LICENSE), Yahya Benmahane. `check.py`: [MIT](LICENSE-MIT). The picture in `figures/` is an excerpt from the 1973 table by Strehlow and Cook, shown as evidence. It is not covered by these licences.
