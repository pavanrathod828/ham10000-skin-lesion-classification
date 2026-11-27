"""Every number the README and its animations show, read from results/*.csv and the notebook's saved outputs.

    python docs/readme/src/facts.py OUT_DIR      # writes facts.js (window.FACTS) and facts.json

No result is typed by hand: a value that cannot be found stops the script. Standard library only.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CLASSES = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]

# The one thing here that is not data: made-up probabilities for one made-up photo, because the notebook does not save
# any. The films use them only to show how the vote works, mark them "example" and never print them as numbers.
EXAMPLE = {"LR": [.03, .04, .18, .04, .44, .25, .02], "SVM": [.02, .02, .15, .01, .32, .47, .01],
           "RF": [.04, .05, .20, .03, .24, .42, .02], "CNN": [.03, .03, .14, .02, .61, .15, .02]}


def rows(name: str) -> list[dict[str, str]]:
    with (ROOT / "results" / f"{name}.csv").open() as f:
        return list(csv.DictReader(f))


def notebook_output() -> str:
    nb = json.loads((ROOT / "FinalProject.ipynb").read_text())
    return "\n".join("".join(o.get("text", []) or o.get("data", {}).get("text/plain", []))
                     for c in nb["cells"] for o in c.get("outputs", []))


def find(pattern: str, text: str) -> re.Match:
    m = re.search(pattern, text, re.M)
    assert m, f"not in the notebook outputs: {pattern}"
    return m


def facts() -> dict:
    out = notebook_output()
    eda = {r["Quantity"]: int(r["Value"]) for r in rows("eda_summary")}
    split = {r["dx"]: r for r in rows("split_class_counts")}
    compare = rows("model_comparison")
    by_model = {r["Model"]: r for r in compare}
    recall = {r[""]: r for r in rows("per_class_recall")}
    weights = rows("fusion_weights")
    fusion, base = by_model["Weighted soft-vote fusion"], by_model["Majority-class baseline"]
    single = next(r for r in compare if r["Model"] != fusion["Model"])

    # class counts: the split table, checked against the counts the notebook printed
    count = {c: sum(int(split[c][s]) for s in ("Train", "Validation", "Test")) for c in CLASSES}
    for c in CLASSES:
        assert int(find(rf"^{c}\s+(\d{{3,}})$", out)[1]) == count[c], c
    assert sum(count.values()) == eda["Images"]

    # hardest classes: mean recall over every trained model, checked against the notebook
    trained = [r for m, r in recall.items() if m != base["Model"]]
    mean = {c: sum(float(r[c]) for r in trained) / len(trained) for c in CLASSES}
    table = out.split("Mean recall per class across all non-baseline models:")[1]
    for c in CLASSES:
        assert abs(float(find(rf"^{c}\s+(0\.\d{{4}})$", table)[1]) - mean[c]) < 1.1e-4, c

    # recall has four decimals in the CSV; back to whole images, so a difference of two recalls is exact
    melanomas = int(split["mel"]["Test"])
    hits = lambda r: round(float(r) * melanomas)

    short = {"Logistic Regression": "LR", "SVM (RBF)": "SVM", "Random Forest": "RF", "SimpleCNN": "CNN"}
    members = [dict(name=short[r[""].removesuffix(" (improved)")], w=float(r["Fusion weight"])) for r in weights]
    assert abs(sum(m["w"] for m in members) - 1) < 1e-9
    fused = [sum(m["w"] * EXAMPLE[m["name"]][i] for m in members) for i in range(len(CLASSES))]
    example = dict(members=EXAMPLE, fused=fused, argmax=CLASSES[fused.index(max(fused))])

    return dict(
        classes=CLASSES,
        names={c: find(rf"^{c}: (.+)$", out)[1] for c in CLASSES},
        count=count,
        ratio=float(find(r"imbalance ratio nv/df: ([\d.]+)x", out)[1]),
        images=eda["Images"], lesions=eda["Unique lesion_id"], repeated=eda["Lesions with >1 image"],
        split={s: dict(images=int(split["Total images"][s]), lesions=int(split["Lesions"][s]),
                       **{c: int(split[c][s]) for c in CLASSES}) for s in ("Train", "Validation", "Test")},
        features=int(find(r"Train: \(\d+, (\d+)\)", out)[1]),
        resnet_px=int(find(r"resnet50_(\d+)px", out)[1]),
        cnn_px=int(find(r"px cache: \(\d+, (\d+), \d+, 3\)", out)[1]),
        models=[dict(name=r["Model"], f1=r["Macro F1"], improved="(improved)" in r["Model"] or r is fusion)
                for r in compare if r is not base],
        base=dict(acc=base["Accuracy"], f1=base["Macro F1"], mel=base["Melanoma recall"],
                  bal=base["Balanced accuracy"], auc=base["Macro ROC-AUC (OvR)"]),
        fusion=dict(f1=fusion["Macro F1"], bal=fusion["Balanced accuracy"], acc=fusion["Accuracy"],
                    auc=fusion["Macro ROC-AUC (OvR)"], mel=fusion["Melanoma recall"]),
        single=dict(name=single["Model"], f1=single["Macro F1"], bal=single["Balanced accuracy"],
                    auc=single["Macro ROC-AUC (OvR)"], mel=single["Melanoma recall"]),
        change=[dict(name=r["Model"], f1=[r["Default macro-F1"], r["Improved macro-F1"]], f1Change=float(r["Change in macro-F1"]),
                     mel=[r["Default mel recall"], r["Improved mel recall"]],
                     melChange=(hits(r["Improved mel recall"]) - hits(r["Default mel recall"])) / melanomas)
                for r in rows("default_vs_improved")],
        weights=members, example=example,
        recall={c: f"{v:.4f}" for c, v in mean.items()},
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    data = json.dumps(facts())
    (folder / "facts.json").write_text(data)
    (folder / "facts.js").write_text(f"window.FACTS = {data};\n")
