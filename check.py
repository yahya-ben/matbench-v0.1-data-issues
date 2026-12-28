"""Checks the numbers in README.md against the official files.

    python check.py            the datasets (8 downloads, 0.3 MB)
    python check.py --models   also the leaderboards and Automatminer's predictions (24 more, 50 MB)

Needs no packages. Tested with Python 3.10 and 3.14. Downloads are kept in ./downloads.

It cannot check our reading of the 1973 table and its sources, or why Automatminer's file looks the way it does.
"""
import csv
import gzip
import hashlib
import json
import math
import os
import re
import statistics
import struct
import sys
import urllib.request
from collections import defaultdict
from fractions import Fraction
from functools import reduce

HERE = os.path.dirname(os.path.abspath(__file__))

REALMAT = "https://raw.githubusercontent.com/Shef-AIRE/bandgap-benchmark/2ea6e2ffd7d386ea7a22ff2c6baec698b172ed45/data/fine_tune/"

# Datasets: addresses and SHA-256 values as given in matminer's dataset_metadata.json. The two RealMat-BaG files are fixed at the version of 21 September 2026.
FILES = {
    "expt_gap": ("https://ndownloader.figshare.com/files/13464434", "2d0980e3533c1ba6ad6e392a88f08cfcf2d311d4b7fe6eb0b0c8e876211dfda3"),
    "glass_ternary_landolt": ("https://ndownloader.figshare.com/files/13314428", "748efd0bd85da497ebcb894b2681bc7c16aed52295344432ca501216832aa260"),
    "matbench_expt_gap": ("https://ml.materialsproject.org/projects/matbench_expt_gap.json.gz", "783e7d1461eb83b00b2f2942da4b95fda5e58a0d1ae26b581c24cf8a82ca75b2"),
    "matbench_expt_is_metal": ("https://ml.materialsproject.org/projects/matbench_expt_is_metal.json.gz", "8f2a4f9bacdcbc5c2c73615629ee7986f09d39bed40ba7db52b61b2889730887"),
    "matbench_glass": ("https://ml.materialsproject.org/projects/matbench_glass.json.gz", "36beb654e2a463ee2a6572105bea0ca2961eee7c7b26a25377bff2c3b338e53a"),
    "expt_gap_kingsbury": ("https://ndownloader.figshare.com/files/28232598", "b36bf5bfe3782c2a2372422c64b8a86fd1d30709559a6dc0c30e4c8ac5ab3e96"),
    "realmat_train": (REALMAT + "train_data.json", "151d5e35539c10dd78636fe06dda3765a4dbf6776eb4bbe2d87539e2cca7a619"),
    "realmat_test": (REALMAT + "test_data.json", "fcae86e5a9c6e22ffba5e990bad84ab1584f00919ea8558e14c9ea93425b4056"),
    "matbench_log_gvrh": ("https://ml.materialsproject.org/projects/matbench_log_gvrh.json.gz", "098af941f4c663270f1fe21abf20ffad6fb85ecbfcba5786ceac03983ac29da7"),
    "matbench_log_kvrh": ("https://ml.materialsproject.org/projects/matbench_log_kvrh.json.gz", "44b113ddb7e23aa18731a62c74afa7e5aa654199e0db5f951c8248a00955c9cd"),
    "matbench_perovskites": ("https://ml.materialsproject.org/projects/matbench_perovskites.json.gz", "4641e2417f8ec8b50096d2230864468dfa08278dc9d257c327f65d0305278483"),
    "matbench_phonons": ("https://ml.materialsproject.org/projects/matbench_phonons.json.gz", "4db551f21ec5f577e6202725f10e34dfc509aa7df3a6bdaac497da7f6dbbb9b3"),
}

# Submissions with predictions for at least one of the three tasks, at a fixed commit (26 December 2026), and SHA-256 values of their results files
RESULTS = "https://raw.githubusercontent.com/materialsproject/matbench/102cff4f2765abf6222348b98e65f65957b6e77e/benchmarks/matbench_v0.1_{}/results.json.gz"
AMM, RF = "automatminer_expressv2020", "rf"
SUBMISSIONS = {
    "automatminer_expressv2020": "5183c48af21875f9cba5e8b46e153ef74d22ae0a012bfadfe1203173da2f7f76",
    "rf": "7e11700d423dce8a842d469fb6e63cb1f27662e7175abfd4551835669774ad00",
    "dummy": "2f3539f6308ebd8f43641850092db4e37127210f594e3170dd14254a2cf169e3",
    "darwin": "b04d14ce8a82c06a75f3e0919d2b01a63d19083aff6a375a25ed3b84c3b3f60e",
    "AlchemBERT": "c96b467e07f521e3e3d9f8f9f2c32f881dd58e2a523f87a630e2b3b67c9ed13a",
    "Ax_10_90_CrabNet_v1.2.7": "5e684f80f02e97200689bc54c335b3a76cc094832d4dec03625ea2c3858c27a0",
    "Ax_CrabNet_v1.2.1": "e4c75008511cf9c1847421e650e6311f6d8d8762e3311412700c56c1b1126334",
    "Ax_SAASBO_CrabNet_v1.2.7": "a73078c601a657e281e040dc10595c9c1d642bbcd6c983f5939ed8bc62cd54d1",
    "chem_gap_lgbm": "2ed5da1bdfcf84473574b025c604a0c85fbed6fb3a1bac3e2dd9e6afefefbf61",
    "codex_composition_hurdle": "58f30845637a43495cb12fbae8ff4782cf2a7ee7fe163ceec67bf76c8b44abf6",
    "composition_gbm": "7d004e6cf3f52cb779ae8aab7eb0f403a7a88e5c34a6f4337fdf58b18c4fdda3",
    "CrabNet": "8c7755fa8a50d67498305379cdbf98a1ff4d9074c92544983040bd2fed0233b3",
    "CrabNet_v1.2.1": "d0177e77d7639e230f5bdbecff6e05de356b411e77282bd21220699c6bf395fb",
    "gptchem": "487e330c4f54241a090b994ba27031f203390ba89fb5e39b8dad4b95b7b5d589",
    "modnet_v0.1.10": "d65ef617c20fc849ed5efbf60c98d5e0b247a9a03c08e43602e60a711f82a36b",
    "modnet_v0.1.12": "0f8f461168870e97017f9aae67f2fb10ae2afac0f1f646c1af2533725de3496b",
    "RudraNet": "6c74ad439a81997cc6f900c5ea80955238e86cf0d88da6448d29d60d80629181",
    "TabPFN_HYD_Universal_FT": "5a8d5883dc27cd2042a3b96dca217a517ff56a7ef8e8c237b92c4170ea9efbff",
    "TabPFN_MatSelect_HYD": "ac30477687911b9ff28955c24e53fa26802b6d49f837b9b4db5d8aeb20fcfc82",
    "XStack": "5588068ab0fc4195367c37a02829ba9d118ee7c7b13ca32f125cc69fcba7617a",
}

failures = 0


def expect(text, found, stated):
    """Print one statement and compare it with the number given in README.md."""
    global failures
    ok = found == stated
    failures += not ok
    print(f"  {'ok  ' if ok else 'FAIL'} {text}: {found}" + ("" if ok else f" (README says {stated})"))


def fetch(name, url, sha256):
    path = os.path.join(HERE, "downloads", name + (".json" if url.endswith(".json") else ".json.gz"))
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        request = urllib.request.Request(url, headers={"User-Agent": "matbench-note-check/1.0"})
        with urllib.request.urlopen(request) as answer:
            data = answer.read()
        with open(path, "wb") as f:
            f.write(data)
    with open(path, "rb") as f:
        data = f.read()
    if hashlib.sha256(data).hexdigest() != sha256:
        sys.exit(f"{path} is not the expected file. Delete it and try again.")
    return json.loads(gzip.decompress(data) if path.endswith(".gz") else data)


def submission(name, part="tasks"):
    return fetch(name, RESULTS.format(name), SUBMISSIONS[name])[part]


def dataset(name):
    return fetch(name, *FILES[name])["data"]


def read_list(name):
    with open(os.path.join(HERE, "lists", name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def composition(formula):
    """'Al2(SO4)3' becomes {'Al': 2, 'S': 3, 'O': 12}, in exact fractions."""
    stack = [defaultdict(Fraction)]
    for element, bracket, number in re.findall(r"([A-Z][a-z]?|(\()|\))(\d*\.?\d*)", formula.replace(" ", "")):
        amount = Fraction(number) if number else Fraction(1)
        if bracket:
            stack.append(defaultdict(Fraction))
        elif element == ")":
            for e, n in stack.pop().items():
                stack[-1][e] += n * amount
        else:
            stack[-1][element] += amount
    return {e: n for e, n in stack[0].items() if n}


def compound(formula):
    """The same grouping as pymatgen's reduced_formula, which the original scripts use."""
    c = composition(formula)
    if all(n.denominator == 1 for n in c.values()):
        divisor = reduce(math.gcd, (n.numerator for n in c.values()))
        c = {e: n / divisor for e, n in c.items()}
    return frozenset(c.items())


def exact(value):
    return Fraction(repr(value))


def nearest_to_mean(values):
    """All listed values that share the smallest distance to the mean."""
    numbers = [exact(v) for v in values]
    mean = sum(numbers) / len(numbers)
    best = min(abs(n - mean) for n in numbers)
    return sorted({v for v in values if abs(exact(v) - mean) == best})


def number(matbench_id):
    """'mb-glass-0053' is row 52."""
    return int(matbench_id.rsplit("-", 1)[1]) - 1


# ---------------------------------------------------------------- the datasets

def check_glass():
    print("\nmatbench_glass: contradicting reports")
    source, bench = dataset("glass_ternary_landolt"), dataset("matbench_glass")
    reports = defaultdict(list)
    for formula, phase, method, is_glass in source:
        reports[compound(formula)].append((formula, phase, method, is_glass))
    conflicts, same, strict = {}, 0, 0
    for row, (formula, label) in enumerate(bench):
        yes = [r for r in reports[compound(formula)] if r[3] == 1]
        no = [r for r in reports[compound(formula)] if r[3] == 0]
        if yes and no:
            conflicts[row] = label
            same += any(a[0] == b[0] and a[2] == b[2] for a in yes for b in no)
            strict += any(a[0] == b[0] and a[2] == b[2] and b[1] == "CR" for a in yes for b in no)
    expect("alloys in the source", len(reports), 5680)
    expect("alloys in the benchmark", len(bench), 5680)
    expect("alloys with contradicting reports", len(conflicts), 66)
    expect("of these, labelled glass", sum(conflicts.values()), 66)
    expect("source rows disagree for the same formula and method", same, 45)
    expect("of these, glass against fully crystalline", strict, 25)
    expect("mb-glass-0188", bench[187], ["Al43FeCo6", True])
    expect("its source entries", [r[:3] for r in reports[compound("Al86Co12Fe2")]], [("Al86Co12Fe2", "AM", "meltspin"), ("Al86Co12Fe2", "CR", "meltspin")])
    expect("lists/glass-conflicts.csv names the same alloys", sorted(number(r["glass_id"]) for r in read_list("glass-conflicts.csv")) == sorted(conflicts), True)
    odd = [i for i, r in enumerate(source) if sum(composition(r[0]).values()) not in (1, 100, 101)]
    expect("source rows with impossible percentages (row numbers start at 0)", [(i, source[i][0]) for i in odd], [(6779, "Si1510Zr75")])
    expect("it is in the benchmark as mb-glass-4935", bench[4934][0], "Zr15Si302")


def check_gaps():
    print("\nmatbench_expt_gap: which value is kept, and which compounds stay")
    listed = defaultdict(list)
    for formula, gap in dataset("expt_gap"):
        listed[compound(formula.replace("G1128", ""))].append(gap)  # typo that the maintainers fixed in 2020
    bench = {compound(f): (row, gap) for row, (f, gap) in enumerate(dataset("matbench_expt_gap"))}
    expect("compounds in the source and in the benchmark", (len(listed), len(bench)), (4921, 4604))

    differing = {c: v for c, v in listed.items() if c in bench and len(set(v)) > 1}
    expect("kept compounds with differing values", len(differing), 134)
    expect("of these, the benchmark holds the lowest value", sum(bench[c][1] == min(v) for c, v in differing.items()), 134)
    broken = {bench[c][0] for c, v in differing.items() if bench[c][1] not in nearest_to_mean(v)}
    expect("of these, another value is closer to the mean", len(broken), 26)
    expect("of these, another value is equally close, and the lowest alone is closest", tuple(sum(bench[c][0] not in broken and (len(nearest_to_mean(v)) > 1) == tie for c, v in differing.items()) for tie in (True, False)), (106, 2))
    expect("average distance below the mean, in eV", round(float(mean(sum(map(exact, v)) / len(v) - min(map(exact, v)) for v in differing.values())), 3), 0.026)
    expect("lists/gap-not-closest-to-mean.csv names the same compounds", {number(r["expt_gap_id"]) for r in read_list("gap-not-closest-to-mean.csv")} == broken, True)

    spread = {c: max(map(exact, v)) - min(map(exact, v)) for c, v in listed.items()}
    limit = {c for c, s in spread.items() if s == Fraction(1, 10)}
    expect("compounds with a spread of exactly 0.1 eV", len(limit), 35)
    expect("of these, removed", sum(c not in bench for c in limit), 21)
    expect("spread below 0.1 eV but removed", sum(s < Fraction(1, 10) and c not in bench for c, s in spread.items()), 0)
    expect("spread above 0.1 eV but kept", sum(s > Fraction(1, 10) and c in bench for c, s in spread.items()), 0)
    expect("removed exactly where max - min > 0.1 in floating point", all((max(v) - min(v) > 0.1) == (c not in bench) for c, v in listed.items()), True)
    for formula, stated in (("CsI", (0.10000000000000053, False)), ("Cd3P2", (0.09999999999999998, True))):
        v = listed[compound(formula)]
        expect(f"{formula}: computed spread, and is it kept?", (max(v) - min(v), compound(formula) in bench), stated)
    expect("with the spread rounded to 6 decimals, exactly the spreads above 0.1 eV are found", all((round(max(v) - min(v), 6) > 0.1) == (spread[c] > Fraction(1, 10)) for c, v in listed.items()), True)
    expect("lists/gap-cutoff.csv names the same compounds", {compound(r["compound"]) for r in read_list("gap-cutoff.csv")} == limit, True)

    nonzero = [c for c, (_, gap) in bench.items() if gap > 0]
    expect("nonzero band gaps, and those with a single source row", (len(nonzero), sum(len(listed[c]) == 1 for c in nonzero)), (2154, 2016))
    znte = listed[compound("ZnTe")]
    expect("ZnTe: number of values, lowest, highest, and is it kept?", (len(znte), min(znte), max(znte), compound("ZnTe") in bench), (18, 2.1, 2.4, False))
    return listed, bench


def check_metals(listed):
    print("\nmatbench_expt_is_metal: contradicting reports")
    bench = dataset("matbench_expt_is_metal")
    both = [(f, label) for f, label in bench if 0 in listed[compound(f)] and max(listed[compound(f)]) > 0]
    expect("compounds that are both metal and nonmetal, with their label", both, [("CoPbO3", True)])
    expect("mb-expt-is-metal-0930, and its values in the source", (bench[929], sorted(listed[compound("CoPbO3")])), (["CoPbO3", True], [0.0, 0.28]))
    return bench


def check_flagged_entries(listed, gaps, metals):
    print("\nBand gaps to review: lists/band-gaps-to-review.csv")
    rows = read_list("band-gaps-to-review.csv")
    expect("entries with high confidence, and likely ones", tuple(sum(r["confidence"] == c for r in rows) for c in ("high", "likely")), (20, 4))
    expect("compound, number and value agree with matbench_expt_gap", all(gaps[compound(r["compound"])] == (number(r["expt_gap_id"]), float(r["listed_gap_eV"])) for r in rows), True)
    expect("entries with a single source row", sum(len(listed[compound(r["compound"])]) == 1 for r in rows), 24)
    problems = [r["problem"].split()[-1] for r in rows if r["confidence"] == "high"]
    expect("high confidence: misread names, estimates or calculations, wrong compositions", (problems.count("name"), problems.count("estimate") + problems.count("calculation"), problems.count("composition")), (7, 11, 2))
    expect("compound and number agree with matbench_expt_is_metal, labelled nonmetal", all(metals[number(r["is_metal_id"])] == [r["compound"], False] for r in rows), True)
    kingsbury = {compound(f): (gap, mp_id) for mp_id, gap, f in dataset("expt_gap_kingsbury")}
    expect("expt_gap_kingsbury: compounds with the same value as in the benchmark", sum(kingsbury[c][0] == gap for c, (_, gap) in gaps.items()), 4604)
    for part, stated in (("train", ["BeS", "GeI2", "K2S", "K2Te", "Na2Se"]), ("test", [])):
        realmat = fetch("realmat_" + part, *FILES["realmat_" + part])
        same = [r["compound"] for r in rows if realmat.get(kingsbury[compound(r["compound"])][1], {}).get("bg") == float(r["listed_gap_eV"])]
        expect(f"RealMat-BaG, {part}_data.json: entries with the same Materials Project ID and value", sorted(same), stated)
    return rows


# ---------------------------------------------------------------- the models

def predictions(task, size):
    """Predictions of every submission in dataset order, and the fold of each row. Stops if IDs are missing or repeated, or if the folds differ."""
    common, preds = None, {}
    for name in SUBMISSIONS:
        results = submission(name).get(task)
        if results:
            p, fold = [None] * size, [None] * size
            for k in range(5):
                for matbench_id, value in results["results"][f"fold_{k}"]["data"].items():
                    i = number(matbench_id)
                    if matbench_id != f"{task.replace('matbench', 'mb').replace('_', '-')}-{i + 1:0{len(str(size))}}" or fold[i] is not None:
                        sys.exit(f"{name}, {task}: unexpected ID {matbench_id}")
                    p[i], fold[i] = value, k
            if None in fold or fold != (common or fold):
                sys.exit(f"{name}, {task}: missing IDs or other folds")
            common, preds[name] = fold, p
    return common, preds


def independent(preds):
    """Leaves out the dummy, repeated submissions, Automatminer (section 5) and Darwin, which may have seen the answers (Matbench issue 395)."""
    kept = {}
    for name, p in preds.items():
        if name not in ("dummy", "darwin", AMM) and p not in kept.values():
            kept[name] = p
    return kept


def mean(values):
    values = list(values)
    return sum(values) / len(values)


def mae(pairs):
    return mean(abs(p - y) for p, y in pairs)


def balanced_accuracy(pairs):
    says_yes = [(p if isinstance(p, bool) else p >= 0.5, y) for p, y in pairs]
    return mean(mean(s == label for s, y in says_yes if y == label) for label in (True, False))


def ranks(values):
    order, result, i = sorted(range(len(values)), key=values.__getitem__), [0.0] * len(values), 0
    while i < len(order):
        j = i
        while j < len(order) and values[order[j]] == values[order[i]]:
            j += 1
        for k in order[i:j]:
            result[k] = (i + j - 1) / 2
        i = j
    return result


def roc_auc(pairs):
    r, positive = ranks([float(p) for p, _ in pairs]), [y for _, y in pairs]
    n = sum(positive)
    return (sum(a + 1 for a, y in zip(r, positive) if y) - n * (n + 1) / 2) / (n * (len(pairs) - n))


def leaderboard(fold, preds, labels, metric, skip=()):
    """The official score: the average over the five folds."""
    skip = set(skip)
    return {name: mean(metric([(p[i], labels[i]) for i in range(len(p)) if fold[i] == k and i not in skip]) for k in range(5)) for name, p in preds.items()}


def compare(text, before, after, submissions, largest, stated=()):
    """The largest change of a score, and the pairs of submissions that change places."""
    swapped = [tuple(sorted((a, b))) for a in before for b in before if before[a] < before[b] and after[a] > after[b]]
    change = round(max(abs(after[n] - before[n]) for n in before), 4)
    expect(f"{text}: submissions, largest change, pairs that swap", (len(before), change, swapped), (submissions, largest, list(stated)))


def check_leaderboards(listed, gaps, metals, flagged):
    print("\nLeaderboards with the stored predictions, without Automatminer (section 5)")
    high = [r for r in flagged if r["confidence"] == "high"]
    row = {r["compound"]: number(r["expt_gap_id"]) for r in high}
    y = [gap for _, gap in sorted(gaps.values())]
    fold, all_preds = predictions("matbench_expt_gap", len(y))
    expect("submissions with band gaps, and different ones among them", (len(all_preds), len({tuple(p) for p in all_preds.values()})), (19, 18))
    preds = {n: p for n, p in all_preds.items() if n != AMM}
    now, without = leaderboard(fold, preds, y, mae), leaderboard(fold, preds, y, mae, row.values())
    compare("band gaps without the 20 entries", now, without, 18, 0.0028, [("chem_gap_lgbm", "darwin")])
    expect("these two before and after, in eV", [tuple(round(x[n], 4) for n in ("darwin", "chem_gap_lgbm")) for x in (now, without)], [(0.2865, 0.287), (0.2848, 0.2845)])
    ranking = [sorted(x, key=x.get)[1:3] for x in (now, without)]
    expect("second and third place before and after", ranking, [["darwin", "chem_gap_lgbm"], ["chem_gap_lgbm", "darwin"]])
    kept = [leaderboard(fold, {n: preds[n] for n in ranking[0]}, y, mae, [i for i in row.values() if i != row[f]]) for f in row]
    expect("putting back this one entry reverses the swap", sorted(f for f, x in zip(row, kept) if x["darwin"] < x["chem_gap_lgbm"]), ["GaTc", "Sm2Sc3"])
    compare("the same without Darwin", *({n: v for n, v in x.items() if n != "darwin"} for x in (now, without)), 17, 0.0028)
    for pick, text in ((0, "lower"), (-1, "higher")):
        fixed = list(y)
        for r in read_list("gap-not-closest-to-mean.csv"):
            fixed[number(r["expt_gap_id"])] = float(r["closest_to_mean_eV"].split(" or ")[pick])
        compare(f"band gaps with the 26 values corrected, {text} one if two are equally close", now, leaderboard(fold, preds, fixed, mae), 18, 0.0001)
    ties = list(y)
    for c, (i, gap) in gaps.items():
        if len(set(listed[c])) > 1:
            ties[i] = nearest_to_mean(listed[c])[-1]
    compare("band gaps with the higher value in all 106 undecided cases as well", now, leaderboard(fold, preds, ties, mae), 18, 0.0005)
    names = [row[r["compound"]] for r in high if r["problem"] == "misread name"]
    judged = [p[i] < 0.1 for p in independent(preds).values() for i in names]
    expect("predictions below 0.1 eV for the seven names", (sum(judged), len(judged)), (95, 105))

    label = [m for _, m in metals]
    mfold, mpreds = predictions("matbench_expt_is_metal", len(label))
    skip = [number(r["is_metal_id"]) for r in high] + [i for i, (f, _) in enumerate(metals) if f == "CoPbO3"]
    glass = [g for _, g in dataset("matbench_glass")]
    gfold, gpreds = predictions("matbench_glass", len(glass))
    conflicts = [number(r["glass_id"]) for r in read_list("glass-conflicts.csv")]
    for text, f, p, lab, out, stated in (("metals without the 20 and CoPbO3", mfold, mpreds, label, skip, ((9, 0.0016), (5, 0.0012))), ("glass without the 66", gfold, gpreds, glass, conflicts, ((10, 0.002), (6, 0.003)))):
        p = {n: v for n, v in p.items() if n != AMM}
        compare(text + ", balanced accuracy", leaderboard(f, p, lab, balanced_accuracy), leaderboard(f, p, lab, balanced_accuracy, out), *stated[0])
        graded = {n: v for n, v in p.items() if any(0 < x < 1 for x in v)}
        compare(text + ", ROC AUC", leaderboard(f, graded, lab, roc_auc), leaderboard(f, graded, lab, roc_auc, out), *stated[1])
    return now, (fold, y, all_preds), (label, mpreds), (glass, gpreds)


def agreement(preds, name, others, groups):
    """Do the predictions of one submission rise and fall with the average of the others, among compounds with the same answer?
    Each group holds compounds with the same answer, and its average is subtracted first. 1 is full agreement, 0 is none.
    The second number: a random order within the groups stays this close to 0 in 95% of cases."""
    others = [p for n, p in others.items() if n != name]
    ab = aa = bb = variance = 0
    for rows in groups:
        a, b = [float(preds[name][i]) for i in rows], [mean(float(p[i]) for p in others) for i in rows]
        ma, mb = mean(a), mean(b)
        sa, sb = sum((x - ma) ** 2 for x in a), sum((x - mb) ** 2 for x in b)
        ab, aa, bb = ab + sum((x - ma) * (z - mb) for x, z in zip(a, b)), aa + sa, bb + sb
        variance += sa * sb / (len(rows) - 1)
    return ab / math.sqrt(aa * bb), 1.96 * math.sqrt(variance / (aa * bb))


def single_precision(x):
    """Is x a single-precision number, either written short (1.3501885) or in full (1.3501884937286377)?"""
    def cut(v):
        return struct.unpack("f", struct.pack("f", v))[0]
    short = next(v for v in (float(f"{x:.{digits}g}") for digits in range(6, 18)) if cut(v) == cut(x))
    return x in (short, cut(x))


def check_automatminer(now, gaps, metals, glass):
    print("\nAutomatminer, the rows. Agreement with the average of the other submissions, among compounds with the same answer")
    fold, y, preds = gaps
    expect("average error of Automatminer and of the random forest, in eV", (round(leaderboard(fold, {AMM: preds[AMM]}, y, mae)[AMM], 2), round(now[RF], 2)), (0.42, 0.45))

    def groups(answers, wanted):
        rows = defaultdict(list)
        for i, v in enumerate(answers):
            rows[v].append(i)
        return [r for v, r in rows.items() if len(r) > 1 and wanted(v, len(r))]

    tests = [("band gaps, answer shared by 2 to 5", y, preds, lambda v, n: n < 6), ("band gaps, answer shared by 6 or more", y, preds, lambda v, n: n > 5 and v > 0), ("band gaps, listed as zero", y, preds, lambda v, n: v == 0)]
    for kinds, (labels, p) in ((("metals", "nonmetals"), metals), (("glass", "not glass"), glass)):
        tests += [(kind, labels, p, lambda v, n, value=value: v == value) for kind, value in zip(kinds, (True, False))]
    for task in ("matbench_log_gvrh", "matbench_log_kvrh", "matbench_perovskites", "matbench_phonons"):
        answers = [r[-1] for r in dataset(task)]
        tests.append((task + ", all shared answers", answers, predictions(task, len(answers))[1], lambda v, n: True))
    stated = [(704, 0.2, 0.17, 0.54, 0.83), (1333, 0.01, 0.07, 0.55, 0.85), (2450, 0.0, 0.04, 0.51, 0.84), (2451, 0.0, 0.04, 0.63, 0.89), (2470, -0.02, 0.04, 0.61, 0.87), (4035, 0.0, 0.03, 0.52, 0.87), (1645, 0.03, 0.05, 0.43, 0.9),
              (10956, 0.82, 0.02, 0.72, 0.81), (10946, 0.83, 0.03, 0.72, 0.8), (18908, 0.62, 0.02, 0.2, 0.62), (753, 0.74, 0.29, 0.52, 0.71)]
    for (text, answers, p, wanted), numbers in zip(tests, stated):
        rows, others = groups(answers, wanted), independent(p)
        value, chance = agreement(p, AMM, others, rows)
        rest = sorted(agreement(p, n, others, rows)[0] for n in others)
        expect(f"{text}: compounds, Automatminer, chance, lowest and highest of the {len(rest)} others", (sum(map(len, rows)), round(value, 2) + 0.0, round(chance, 2), round(rest[0], 2), round(rest[-1], 2)), numbers)

    print("\nAutomatminer, the models named in the file")
    stored = submission(AMM)
    folds = {(task, k): stored[task]["results"][f"fold_{k}"] for task in stored for k in range(5)}
    named = {key: re.match(r"\((\w+)", f["parameters"]["best_pipeline"][-1])[1] for key, f in folds.items()}
    forests = [k for (task, k), name in named.items() if task == "matbench_expt_gap" and name in ("extratreesregressor", "randomforestregressor")]
    negative = [i for i, p in enumerate(preds[AMM]) if p < 0 and fold[i] in forests]
    expect("negative predictions in the band-gap folds with forests, lowest answer", (forests, len(negative), min(y)), ([2, 4], 59, 0.0))
    formulas = [f for f, _ in dataset("matbench_expt_gap")]
    expect("of these, compounds with a unique answer", [(formulas[i], y[i], round(preds[AMM][i], 2)) for i in negative if y.count(y[i]) == 1], [("MnF2", 9.9, -2.85), ("Ni2Te3O8", 3.84, -0.75)])

    share, size = {}, {}
    for key, f in folds.items():
        values = [p for p in f["data"].values() if isinstance(p, float) and p % 1]
        if values:
            share[key], size[key] = mean([single_precision(p) for p in values]), len(f["data"])
    expect("folds with only single-precision numbers, and the model each names", [(task, k, named[task, k]) for (task, k), s in share.items() if s == 1],
           [("matbench_log_gvrh", 0, "gradientboostingregressor"), ("matbench_log_gvrh", 4, "extratreesregressor"), ("matbench_perovskites", 0, "randomforestregressor"),
            ("matbench_perovskites", 3, "gradientboostingregressor"), ("matbench_phonons", 2, "extratreesregressor"), ("matbench_phonons", 4, "extratreesregressor")])
    expect("predictions in these folds", sum(size[key] for key, s in share.items() if s == 1), 12472)
    expect("largest share of such numbers in any other fold", round(max(s for s in share.values() if s < 1), 2), 0.3)
    expect("folds that name XGBoost, and their share of such numbers", [(*key, s) for key, s in share.items() if "xgb" in named[key]], [("matbench_mp_e_form", 4, 0)])
    xgboost = [f["parameters"]["best_pipeline"][-1] for key, f in folds.items() if "xgb" in named[key]]
    expect("min_child_weight of the XGBoost model", [int(re.search(r"min_child_weight=(\d+)", m)[1]) for m in xgboost], [14])
    settings = submission(AMM, "user_metadata")["learner_kwargs"]
    expect("search time in minutes and population size written into the file", (settings["max_time_mins"], settings["population_size"]), (1440, 200))
    expect("names under which the models are stored, in all 65 folds", (len(folds), {tuple(f["parameters"]) for f in folds.values()}), (65, {("best_pipeline", "features_reduced")}))


if __name__ == "__main__":
    check_glass()
    listed_gaps, gap_answers = check_gaps()
    metal_answers = check_metals(listed_gaps)
    flagged_entries = check_flagged_entries(listed_gaps, gap_answers, metal_answers)
    if "--models" in sys.argv:
        check_automatminer(*check_leaderboards(listed_gaps, gap_answers, metal_answers, flagged_entries))
    print("\nAll implemented checks passed." if not failures else f"\n{failures} check(s) failed.")
    sys.exit(bool(failures))
