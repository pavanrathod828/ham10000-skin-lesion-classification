# README media: sources

`scripts/render_readme_media.sh` rebuilds everything here. The notebook uses none of it.

**One look.** Near-black or white, 1 px hairlines, the system font, one accent: teal. Rose is reserved for melanoma, so the
leak in "split by lesion" is orange red. The shared styles are in `hyperframes/kit/`. Motion uses Emil Kowalski's two
curves, `cubic-bezier(.23, 1, .32, 1)` to arrive and `cubic-bezier(.77, 0, .175, 1)` to travel, with no bounce.

| Asset | Source | HyperFrames catalog blocks, adapted |
|---|---|---|
| `hero-*.webp` | `hyperframes/hero` | `per-word-rise` |
| `pipeline.webp` | `hyperframes/pipeline` | `svg-stroke-trace`, `yt-camera-move`, `count-up` |
| `chart-*.webp`, `still/chart-*.png` | `hyperframes/charts` | `data-chart` |
| `gradcam.webp` | `hyperframes/gradcam` | none |
| `social-preview.png` | `hyperframes/poster` | none: a still |
| `split_by_lesion`, `accuracy_trap`, `soft_voting` | `manim/scenes.py` | Manim Community |

**Numbers.** `facts.py` reads them from `results/*.csv` and the notebook's saved outputs, and stops if the two disagree.
`readme_parts.py` writes them into `README.md`, between the `<!-- facts:... -->` markers, and refuses any score it cannot
trace. To change text inside the markers, edit `readme_parts.py`. The probabilities in the soft-voting explainer and at the
end of the pipeline are made up, marked "example", and never printed as numbers: the notebook does not save any.

**Photos.** `lesions.py` finds the six images of `figures/gradcam.png` in the dataset, and every film uses only those six.
They are by Tschandl et al. 2018, CC BY-NC 4.0, cropped and resized. The dataset itself is never copied here.

## Third-party licenses

- **HyperFrames catalog blocks**, © HeyGen, Inc., Apache-2.0, modified: [LICENSE-HYPERFRAMES](hyperframes/LICENSE-HYPERFRAMES).
- **GSAP**, free under Webflow's [standard no-charge license](https://gsap.com/standard-license) (not open source). Installed by npm.
- **Manim Community** (MIT). Installed by pip.
- **ffmpeg-static** (GPL-3.0-or-later) and **ffprobe-static** (MIT). Installed by npm, render time only.
