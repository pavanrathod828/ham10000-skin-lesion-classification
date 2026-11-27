"""Write the parts of README.md that contain results, between its <!-- facts:NAME --> markers.

    python docs/readme/src/readme_parts.py            # update README.md
    python docs/readme/src/readme_parts.py --check    # change nothing; fail if README.md is out of date

Everything outside the markers is left alone, including the sections the team writes by hand. After writing, every
four-decimal score and every number with a thousands comma inside the markers is checked against facts.py. Standard
library only.
"""

from __future__ import annotations

import json
import re
import sys

from facts import ROOT, facts

F = facts()
N = lambda n: f"{n:,}"
README = ROOT / "README.md"


def picture(name: str, alt: str, themes=False, still="webp") -> str:
    """Reduced motion first. Its source must not mention the color scheme: GitHub rewrites media queries that do."""
    dark = f'\n  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/{name}-dark.webp">' if themes else ""
    return (f'<picture>\n  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/still/{name}{"-dark" if themes else ""}.{still}">{dark}\n'
            f'  <img src="docs/readme/{name}{"-light" if themes else ""}.webp" alt="{alt}" width="100%">\n</picture>')


def listing(pairs) -> str:
    *most, last = [f"{a} {b}" for a, b in pairs]
    return f"{', '.join(most)} and {last}"


fu, si, ba, sp = F["fusion"], F["single"], F["base"], F["split"]
hard = sorted(F["recall"], key=lambda c: float(F["recall"][c]))[:3]
low = {c: F["names"][c].lower() for c in F["classes"]}
cnn = next(r for r in F["change"] if r["name"] == "SimpleCNN")
change = {r["name"]: r for r in F["change"]}
most, least = max(F["count"], key=F["count"].get), min(F["count"], key=F["count"].get)
single = si["name"].replace(" (improved)", "")

PARTS = {
    "pitch": f"Six classical classifiers on frozen ResNet50 features against a small CNN, on {N(F['images'])} dermoscopic images, with no lesion in two sets.",

    "headline": f"""| | Macro-F1 | Balanced accuracy | ROC-AUC | Melanoma recall |
|---|---|---|---|---|
| **Weighted soft-vote fusion** | **{fu['f1']}** | **{fu['bal']}** | **{fu['auc']}** | **{fu['mel']}** |
| Best single model, {single} | {si['f1']} | {si['bal']} | {si['auc']} | {si['mel']} |
| Always predicting nevus | {ba['f1']} | {ba['bal']} | {ba['auc']} | {ba['mel']} |

<sub>Held-out test set: {N(sp['Test']['images'])} images of {N(sp['Test']['lesions'])} lesions.</sub>""",

    "how": "\n\n".join([
        picture("pipeline", f"The pipeline. Images are first split by lesion into {N(sp['Train']['images'])} for training, {N(sp['Validation']['images'])} for validation and {N(sp['Test']['images'])} for testing. One branch resizes each image to {F['resnet_px']} by {F['resnet_px']}, extracts {N(F['features'])} features with a frozen ResNet50, standardizes them, applies PCA and trains six classifiers: LR, SVM, DT, GNB, RF and LDA. The other resizes to {F['cnn_px']} by {F['cnn_px']} and trains SimpleCNN. LR, SVM, RF and the CNN feed a weighted soft vote that gives {len(F['classes'])} class probabilities."),
        "All six classifiers are compared; LR, SVM and RF join the CNN in the vote.",
        "### Why split by lesion",
        picture("split_by_lesion", f"Three photos of one lesion. Split by image, two land in the training set and one in the test set, so the lesion is in both. Split by lesion, all three stay in the training set. HAM10000 has {N(F['images'])} images of {N(F['lesions'])} lesions, {N(F['repeated'])} of them photographed more than once."),
        "Near-identical photos in both sets would make the test score look better than it is.",
        "### The accuracy trap",
        picture("accuracy_trap", f"One dot for each of the {N(sp['Test']['images'])} test images: {sp['Test']['nv']} are nevi and {sp['Test']['mel']} are melanomas. A model that always answers nevus gets accuracy {ba['acc']}, macro-F1 {ba['f1']} and melanoma recall {ba['mel']}."),
        "Always answering nevus looks accurate and finds no melanoma, so macro-F1 and balanced accuracy are the main metrics.",
        "### Weighted soft voting",
        picture("soft_voting", f"Probability bars from four models shrink by their weights, {listing((m['name'], format(m['w'], '.4f')) for m in F['weights'])}, then stack into one fusion chart. The tallest bar, melanoma in this made-up example, is the prediction."),
        "Each model's vote counts in proportion to its validation macro-F1. The weights are real; the probabilities are an example.",
    ]),

    "results": "\n\n".join([
        picture("chart-models", f"Test macro-F1 of {len(F['models'])} model configurations, sorted: {listing((m['name'], m['f1']) for m in F['models'])}. The majority-class baseline is at {ba['f1']}.", True, "png"),
        picture("chart-change", "Change from the default to the improved version of each model. Macro-F1: " + listing((r["name"], f"{r['f1Change']:+.4f}") for r in F["change"]) + ". Melanoma recall: " + listing((r["name"], f"{r['melChange']:+.4f}") for r in F["change"]) + ".", True, "png"),
        f"Class weighting and tuning helped the random forest and the SVM most. For the CNN and logistic regression, macro-F1 fell while melanoma recall rose, from {cnn['mel'][0]} to {cnn['mel'][1]} for the CNN.",
        picture("chart-classes", f"Images per class: {listing((low[c], N(F['count'][c])) for c in sorted(F['count'], key=F['count'].get, reverse=True))}. That is {F['ratio']} {low[most]} for every {low[least]}.", True, "png"),
        "### Hardest classes",
        f"Averaged over every trained model, recall is lowest for {low[hard[0]]} (`{hard[0]}`, {F['recall'][hard[0]]}), {low[hard[1]]} (`{hard[1]}`, {F['recall'][hard[1]]}) and {low[hard[2]]} (`{hard[2]}`, {F['recall'][hard[2]]}). "
        f"The first two are rare, with {sp['Train'][hard[0]]} and {sp['Train'][hard[1]]} training images, while {low[hard[2]]} has {sp['Train'][hard[2]]} but looks much like nevi and benign keratoses.",
        "Every score is in [results/model_comparison.csv](results/model_comparison.csv). Static charts: "
        + " · ".join(f"{n} ([dark](docs/readme/still/chart-{c}-dark.png), [light](docs/readme/still/chart-{c}-light.png))" for n, c in (("models", "models"), ("changes", "change"), ("classes", "classes"))) + ".",
    ]),

    "limits": f"""- **Skin tone.** The images come from two sites, in Austria and Australia, and most patients are light-skinned. Performance on darker skin is unknown and likely lower.
- **Missed melanomas.** The fusion finds only {fu['mel']} of melanomas. The improved CNN reaches {cnn['mel'][1]}, but only by giving up recall on nevi.
- **No clinical validation.** One curated dataset and one fixed split, with no external validation, calibration study or clinical trial.
- **Privacy.** HAM10000 is de-identified, but real use of skin images with age, sex and body site would need consent and secure handling.""",
}


def allowed() -> set[str]:
    """Every number facts.py knows, in the forms the README uses."""
    seen: set[str] = set()

    def walk(v) -> None:
        if isinstance(v, dict):
            for k, x in v.items():
                if k != "example":                          # the made-up probabilities must never be printed
                    walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
        elif isinstance(v, (int, float)):
            seen.update((f"{v:,}", f"{abs(v):.4f}"))
        else:
            seen.add(str(v))

    walk(F)
    return seen


def main() -> None:
    old = new = README.read_text()
    for name, body in PARTS.items():
        pattern = rf"(<!-- facts:{name} -->\n).*?(\n<!-- /facts:{name} -->)"
        assert len(re.findall(pattern, new, re.S)) == 1, f"README.md needs one facts:{name} block"
        new = re.sub(pattern, lambda m: m[1] + body + m[2], new, flags=re.S)
    unknown = set(re.findall(r"(?<![\d.])(?:\d\.\d{4}|\d{1,3},\d{3})(?!\d)", "\n".join(PARTS.values()))) - allowed()
    assert not unknown, f"not in results/*.csv or the notebook: {sorted(unknown)}"
    if "--check" in sys.argv:
        sys.exit("README.md is out of date: run docs/readme/src/readme_parts.py" if new != old else 0)
    README.write_text(new)
    print("README.md:", "updated" if new != old else "already up to date")


if __name__ == "__main__":
    main()
