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

Section coming from teammate

## CNN, Grad-CAM and fusion

Section coming from teammate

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
