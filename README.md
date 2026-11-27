<div align="center">

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/still/hero-dark.webp">
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.webp">
  <img src="docs/readme/hero-light.webp" alt="Skin Lesion Classification on HAM10000. Six classical models vs a CNN, evaluated honestly, split by lesion. Six dermoscopy photos give way to the seven classes: akiec, bcc, bkl, df, mel, nv and vasc." width="100%">
</picture>

<br><br>

<!-- facts:pitch -->
Six classical classifiers on frozen ResNet50 features against a small CNN, on 10,015 dermoscopic images, with no lesion in two sets.
<!-- /facts:pitch -->

[![Python 3.15](https://img.shields.io/badge/Python-3.15-52525b?style=flat-square&labelColor=27272a)](https://www.python.org)
[![PyTorch 2.15](https://img.shields.io/badge/PyTorch-2.15-52525b?style=flat-square&labelColor=27272a)](https://pytorch.org)
[![scikit-learn 1.10](https://img.shields.io/badge/scikit--learn-1.10-52525b?style=flat-square&labelColor=27272a)](https://scikit-learn.org)
[![Dataset: HAM10000](https://img.shields.io/badge/dataset-HAM10000-52525b?style=flat-square&labelColor=27272a)](https://www.kaggle.com/datasets/kmader/skin-cancer-mnist-ham10000)
[![Dataset license: CC BY-NC 4.0](https://img.shields.io/badge/dataset_license-CC_BY--NC_4.0-52525b?style=flat-square&labelColor=27272a)](https://creativecommons.org/licenses/by-nc/4.0/)

CECS 456 · CSULB · Fall 2026

[Report](FinalProject.pdf) &nbsp;·&nbsp; [Notebook](FinalProject.ipynb) &nbsp;·&nbsp; [Reproduce](#reproduce)

</div>

> [!WARNING]
> Academic benchmark only — not a diagnostic tool.

<!-- facts:headline -->
| | Macro-F1 | Balanced accuracy | ROC-AUC | Melanoma recall |
|---|---|---|---|---|
| **Weighted soft-vote fusion** | **0.5757** | **0.5577** | **0.9259** | **0.4528** |
| Best single model, SVM (RBF) | 0.5286 | 0.4837 | 0.8511 | 0.4277 |
| Always predicting nevus | 0.1146 | 0.1429 | 0.5000 | 0.0000 |

<sub>Held-out test set: 1,431 images of 1,067 lesions.</sub>
<!-- /facts:headline -->

## How it works

<!-- facts:how -->
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/still/pipeline.webp">
  <img src="docs/readme/pipeline.webp" alt="The pipeline. Images are first split by lesion into 7,153 for training, 1,431 for validation and 1,431 for testing. One branch resizes each image to 224 by 224, extracts 2,048 features with a frozen ResNet50, standardizes them, applies PCA and trains six classifiers: LR, SVM, DT, GNB, RF and LDA. The other resizes to 64 by 64 and trains SimpleCNN. LR, SVM, RF and the CNN feed a weighted soft vote that gives 7 class probabilities." width="100%">
</picture>

All six classifiers are compared; LR, SVM and RF join the CNN in the vote.

### Why split by lesion

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/still/split_by_lesion.webp">
  <img src="docs/readme/split_by_lesion.webp" alt="Three photos of one lesion. Split by image, two land in the training set and one in the test set, so the lesion is in both. Split by lesion, all three stay in the training set. HAM10000 has 10,015 images of 7,470 lesions, 1,956 of them photographed more than once." width="100%">
</picture>

Near-identical photos in both sets would make the test score look better than it is.

### The accuracy trap

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/still/accuracy_trap.webp">
  <img src="docs/readme/accuracy_trap.webp" alt="One dot for each of the 1,431 test images: 958 are nevi and 159 are melanomas. A model that always answers nevus gets accuracy 0.6695, macro-F1 0.1146 and melanoma recall 0.0000." width="100%">
</picture>

Always answering nevus looks accurate and finds no melanoma, so macro-F1 and balanced accuracy are the main metrics.

### Weighted soft voting

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/still/soft_voting.webp">
  <img src="docs/readme/soft_voting.webp" alt="Probability bars from four models shrink by their weights, LR 0.2530, SVM 0.2866, RF 0.2270 and CNN 0.2335, then stack into one fusion chart. The tallest bar, melanoma in this made-up example, is the prediction." width="100%">
</picture>

Each model's vote counts in proportion to its validation macro-F1. The weights are real; the probabilities are an example.
<!-- /facts:how -->

## Data pipeline and lesion-level split

HAM10000 contains 10,015 dermoscopic images representing 7,470 distinct lesions across seven diagnostic classes. The dataset is strongly imbalanced: melanocytic nevi (`nv`) make up 66.9% of images. Multiple photographs can show the same lesion, so splitting individual images could place near-identical views in both training and evaluation data and inflate performance. We therefore split on `lesion_id` with `StratifiedGroupKFold` (seed 42), keeping each lesion in exactly one set while preserving class proportions as closely as possible. One fold from a seven-fold split is held out for testing; one fold from a six-fold split of the remaining data is used for validation. Table 1 reports 7,153 training images from 5,336 lesions, 1,431 validation images from 1,067 lesions, and 1,431 test images from 1,067 lesions. Per-class image counts (train / validation / test) are: akiec 234 / 47 / 46; bcc 366 / 74 / 74; bkl 785 / 157 / 157; df 82 / 16 / 17; mel 795 / 159 / 159; nv 4,789 / 958 / 958; and vasc 102 / 20 / 20.

Each JPEG is decoded once and resized with bilinear interpolation to 64 × 64 for the CNN and 224 × 224 for ResNet50. Resized images are cached as `uint8` arrays in `.npz` files. The CNN inputs use ImageNet mean and standard-deviation normalization. The frozen, ImageNet-pretrained ResNet50 receives 224 × 224 images with standard ImageNet normalization and produces 2,048-dimensional feature vectors. Those embeddings are cached too; the cache key includes image size, normalization, weights, and the exact split, preventing reuse across different splits.

## CNN, Grad-CAM and fusion

SimpleCNN is a three-block network (Conv2d 3×3, ReLU, MaxPool, BatchNorm) trained from scratch on 64 × 64 images. The improved version uses an inverse-frequency weighted cross-entropy loss and random flips and rotations up to ±15°, and keeps the best epoch by validation macro-F1 (epoch 11 of 15). Weighting trades precision for recall: macro-F1 fell from 0.4823 to 0.4638, while balanced accuracy rose from 0.4326 to 0.5635 and melanoma recall from 0.3396 to 0.6981.

The fusion combines the improved LR, SVM (Platt-calibrated), RF and CNN by weighted soft voting (Algorithm 1). Each model's weight is its validation macro-F1, normalized to sum to 1, and the prediction is the argmax of the weighted class probabilities. The weights were nearly uniform (0.2270 to 0.2866). On the test set it is the best model overall: macro-F1 0.5757, balanced accuracy 0.5577, accuracy 0.7575, macro ROC-AUC 0.9259 and melanoma recall 0.4528, which is 0.0471 macro-F1 above the best single model (SVM, 0.5286).

Grad-CAM on the improved CNN (six test images) is mixed. In three the heat lies on the lesion; in the other three it lies on the surrounding skin, the image border and the dermatoscope's dark vignette. The network therefore uses outline, contrast and framing cues, a correct prediction does not prove it looked at the right region, and six examples support no general conclusions.

## Results

<!-- facts:results -->
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/still/chart-models-dark.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/chart-models-dark.webp">
  <img src="docs/readme/chart-models-light.webp" alt="Test macro-F1 of 15 model configurations, sorted: Weighted soft-vote fusion 0.5757, SVM (RBF) (improved) 0.5286, LDA (default) 0.5211, Logistic Regression (default) 0.4970, LDA (improved) 0.4907, SimpleCNN (baseline) 0.4823, SimpleCNN (improved) 0.4638, Logistic Regression (improved) 0.4560, SVM (RBF) (default) 0.4477, Random Forest (improved) 0.4193, Gaussian NB (default) 0.4044, Gaussian NB (improved) 0.4044, Decision Tree (default) 0.2716, Decision Tree (improved) 0.2638 and Random Forest (default) 0.1614. The majority-class baseline is at 0.1146." width="100%">
</picture>

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/still/chart-change-dark.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/chart-change-dark.webp">
  <img src="docs/readme/chart-change-light.webp" alt="Change from the default to the improved version of each model. Macro-F1: SimpleCNN -0.0186, Logistic Regression -0.0410, SVM (RBF) +0.0809, Decision Tree -0.0079, Gaussian NB +0.0000, Random Forest +0.2579 and LDA -0.0304. Melanoma recall: SimpleCNN +0.3585, Logistic Regression +0.1195, SVM (RBF) +0.1258, Decision Tree +0.0189, Gaussian NB +0.0000, Random Forest +0.3396 and LDA -0.0692." width="100%">
</picture>

Class weighting and tuning helped the random forest and the SVM most. For the CNN and logistic regression, macro-F1 fell while melanoma recall rose, from 0.3396 to 0.6981 for the CNN.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/still/chart-classes-dark.png">
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/chart-classes-dark.webp">
  <img src="docs/readme/chart-classes-light.webp" alt="Images per class: melanocytic nevi 6,705, melanoma 1,113, benign keratosis-like lesions 1,099, basal cell carcinoma 514, actinic keratoses 327, vascular lesions 142 and dermatofibroma 115. That is 58.3 melanocytic nevi for every dermatofibroma." width="100%">
</picture>

### Hardest classes

Averaged over every trained model, recall is lowest for dermatofibroma (`df`, 0.2078), actinic keratoses (`akiec`, 0.3130) and melanoma (`mel`, 0.3379). The first two are rare, with 82 and 234 training images, while melanoma has 795 but looks much like nevi and benign keratoses.

Every score is in [results/model_comparison.csv](results/model_comparison.csv). Static charts: models ([dark](docs/readme/still/chart-models-dark.png), [light](docs/readme/still/chart-models-light.png)) · changes ([dark](docs/readme/still/chart-change-dark.png), [light](docs/readme/still/chart-change-light.png)) · classes ([dark](docs/readme/still/chart-classes-dark.png), [light](docs/readme/still/chart-classes-light.png)).
<!-- /facts:results -->

## Where the CNN looks

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/still/gradcam.webp">
  <img src="docs/readme/gradcam.webp" alt="Six test images wipe one by one from the photo to its Grad-CAM heat map. In three of them, two nevi and a melanoma that were all classified correctly, most of the heat is on the skin, the image border or the dark vignette. In the other three it is on the lesion." width="100%">
</picture>

In 3 of 6 test images, most of the heat sits on the surrounding skin, the image border and the vignette, not the lesion. All three were classified correctly, so a right answer does not prove the model looked in the right place. Six images are too few for a general conclusion.

## Limitations and ethics

<!-- facts:limits -->
- **Skin tone.** The images come from two sites, in Austria and Australia, and most patients are light-skinned. Performance on darker skin is unknown and likely lower.
- **Missed melanomas.** The fusion finds only 0.4528 of melanomas. The improved CNN reaches 0.6981, but only by giving up recall on nevi.
- **No clinical validation.** One curated dataset and one fixed split, with no external validation, calibration study or clinical trial.
- **Privacy.** HAM10000 is de-identified, but real use of skin images with age, sex and body site would need consent and secure handling.
<!-- /facts:limits -->

## Reproduce

Recorded with Python 3.15, PyTorch 2.15 with torchvision 0.29 (Apple MPS GPU), scikit-learn 1.10, pandas 3.1 and seaborn 0.13.

```bash
git clone https://github.com/pavanrathod828/ham10000-skin-lesion-classification.git
cd ham10000-skin-lesion-classification
pip install torch torchvision scikit-learn pandas seaborn kagglehub jupyter
jupyter notebook FinalProject.ipynb
```

Run the notebook from top to bottom. It downloads the dataset through kagglehub (`kmader/skin-cancer-mnist-ham10000`) if it is not cached, and the first run also decodes the images and extracts the ResNet50 features. The seed is 42 throughout, and the run regenerates every file in [figures/](figures) and [results/](results).

## Team

| | Name | GitHub |
|---|---|---|
| <img src="https://github.com/shrey1110-dotcom.png?size=96" width="48" height="48" alt=""> | Shreyansh Sharma | [@shrey1110-dotcom](https://github.com/shrey1110-dotcom) |
| <img src="https://github.com/pavanrathod828.png?size=96" width="48" height="48" alt=""> | Pavan Rathod | [@pavanrathod828](https://github.com/pavanrathod828) |
| <img src="https://github.com/Mobbbin.png?size=96" width="48" height="48" alt=""> | Mobin Achakzad | [@Mobbbin](https://github.com/Mobbbin) |

## Credits

**Dataset and photos.** P. Tschandl, C. Rosendahl and H. Kittler, "The HAM10000 dataset, a large collection of multi-source dermatoscopic images of common pigmented skin lesions," *Scientific Data*, vol. 5, art. 180161, 2018, [doi:10.1038/sdata.2018.161](https://doi.org/10.1038/sdata.2018.161). Licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The dataset is not included here. The animations show six of its photos, cropped and resized, some with a heat map on top.

**Models.** ResNet50 by [He et al., 2016](https://arxiv.org/abs/1512.03385) · [scikit-learn](https://scikit-learn.org) · [PyTorch](https://pytorch.org)

**Animations.** Rendered by [one script](scripts/render_readme_media.sh) from [these sources](docs/readme/src): [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0) · [Manim Community](https://www.manim.community) (MIT) · [Emil Kowalski's skills](https://github.com/emilkowalski/skills) (MIT) · [GSAP](https://gsap.com) ([standard no-charge license](https://gsap.com/standard-license))

## AI use

Claude (Anthropic), through Claude Code, helped the team understand and debug the code, wrote most of the notebook revisions, drafted the report and built this README's animations; the team chose the project, reviewed and ran the code, checked every reported number and takes responsibility for the work (report, Appendix A).
