# Skin Lesion Classification on HAM10000

**Team:** Shreyansh Sharma, Pavan Rathod, Mobin Achakzad (CECS 456, CSULB, Fall 2026)

## Summary

This project compares six classical classifiers trained on frozen ResNet50 features with a small CNN trained from scratch, for seven-class skin lesion classification on the 10,015 dermoscopic images of HAM10000. Many lesions were photographed more than once, so the data is split by lesion and no lesion appears in more than one of the training, validation and test sets. A weighted soft-voting fusion of logistic regression, SVM, random forest and the CNN gives the best macro-F1, 0.5757, compared with 0.5286 for the best single model, a tuned class-weighted SVM.

The full report is in [FinalProject.pdf](FinalProject.pdf), and the code is in [FinalProject.ipynb](FinalProject.ipynb).

## Results

Results on the held-out test set (1,431 images from 1,067 lesions):

| Model | Macro-F1 | Balanced accuracy | Accuracy | Melanoma recall |
|---|---|---|---|---|
| **Weighted soft-vote fusion** | **0.5757** | 0.5577 | 0.7575 | 0.4528 |
| SVM (RBF), improved (best single model) | 0.5286 | 0.4837 | 0.7617 | 0.4277 |
| Majority-class baseline | 0.1146 | 0.1429 | 0.6695 | 0.0000 |

About two thirds of the images are melanocytic nevi, so always predicting that class already reaches 0.6695 accuracy. Macro-F1 and balanced accuracy are therefore the primary metrics. All 16 configurations are in [results/model_comparison.csv](results/model_comparison.csv).

![Test macro-F1 of every model](figures/macro_f1_bar.png)

These models are an academic benchmark, not a diagnostic tool.

## Data pipeline and lesion-level split

HAM10000 contains 10,015 dermoscopic images representing 7,470 distinct lesions across seven diagnostic classes. The dataset is strongly imbalanced: melanocytic nevi (`nv`) make up 66.9% of images. Multiple photographs can show the same lesion, so splitting individual images could place near-identical views in both training and evaluation data and inflate performance. We therefore split on `lesion_id` with `StratifiedGroupKFold` (seed 42), keeping each lesion in exactly one set while preserving class proportions as closely as possible. One fold from a seven-fold split is held out for testing; one fold from a six-fold split of the remaining data is used for validation. Table 1 reports 7,153 training images from 5,336 lesions, 1,431 validation images from 1,067 lesions, and 1,431 test images from 1,067 lesions. Per-class image counts (train / validation / test) are: akiec 234 / 47 / 46; bcc 366 / 74 / 74; bkl 785 / 157 / 157; df 82 / 16 / 17; mel 795 / 159 / 159; nv 4,789 / 958 / 958; and vasc 102 / 20 / 20.

Each JPEG is decoded once and resized with bilinear interpolation to 64 × 64 for the CNN and 224 × 224 for ResNet50. Resized images are cached as `uint8` arrays in `.npz` files. The CNN inputs use ImageNet mean and standard-deviation normalization. The frozen, ImageNet-pretrained ResNet50 receives 224 × 224 images with standard ImageNet normalization and produces 2,048-dimensional feature vectors. Those embeddings are cached too; the cache key includes image size, normalization, weights, and the exact split, preventing reuse across different splits.

## CNN, Grad-CAM and fusion

SimpleCNN is a three-block network (Conv2d 3×3, ReLU, MaxPool, BatchNorm) trained from scratch on 64 × 64 images. The improved version uses an inverse-frequency weighted cross-entropy loss and random flips and rotations up to ±15°, and keeps the best epoch by validation macro-F1 (epoch 11 of 15). Weighting trades precision for recall: macro-F1 fell from 0.4823 to 0.4638, while balanced accuracy rose from 0.4326 to 0.5635 and melanoma recall from 0.3396 to 0.6981.

The fusion combines the improved LR, SVM (Platt-calibrated), RF and CNN by weighted soft voting (Algorithm 1). Each model's weight is its validation macro-F1, normalized to sum to 1, and the prediction is the argmax of the weighted class probabilities. The weights were nearly uniform (0.2270 to 0.2866). On the test set it is the best model overall: macro-F1 0.5757, balanced accuracy 0.5577, accuracy 0.7575, macro ROC-AUC 0.9259 and melanoma recall 0.4528, which is 0.0471 macro-F1 above the best single model (SVM, 0.5286).

Grad-CAM on the improved CNN (six test images) is mixed. In three the heat lies on the lesion; in the other three it lies on the surrounding skin, the image border and the dermatoscope's dark vignette. The network therefore uses outline, contrast and framing cues, a correct prediction does not prove it looked at the right region, and six examples support no general conclusions.

## How to reproduce

The recorded run used this environment (Appendix A of the report):

- Python 3.15
- PyTorch 2.15 with torchvision 0.29 (Apple MPS GPU)
- scikit-learn 1.10
- pandas 3.1
- seaborn 0.13
- kagglehub

1. Install the packages, plus Jupyter to run the notebook:

   ```bash
   pip install torch torchvision scikit-learn pandas seaborn kagglehub jupyter
   ```

2. Open `FinalProject.ipynb` and run it from top to bottom.

The notebook downloads the dataset (`kmader/skin-cancer-mnist-ham10000`) through kagglehub if it is not already cached. The first run also decodes the images and extracts the ResNet50 features, and stores both next to the dataset. With those caches in place, the recorded run took about 3 minutes on an Apple-silicon Mac.

The random seed is 42 throughout. The run regenerates every figure in `figures/` and every table in `results/`.

## Dataset

The dataset is HAM10000, licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). It is not included in this repository.

P. Tschandl, C. Rosendahl and H. Kittler, "The HAM10000 dataset, a large collection of multi-source dermatoscopic images of common pigmented skin lesions," *Scientific Data*, vol. 5, art. 180161, 2018.
