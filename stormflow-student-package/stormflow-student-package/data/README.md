# Data Directory

This folder will store SEVIR dataset files downloaded by the notebooks.

## Automatic Download

**You don't need to manually download anything!** Each notebook automatically downloads the required SEVIR data from AWS S3 when you run it.

## Expected Structure

After running the notebooks, this directory will look like:

```
data/
├── SEVIR_CATALOG.csv                    # Event metadata (~10 MB)
└── sevir/                               # SEVIR data files
    ├── vil/                             # Radar VIL data
    │   └── 2019/
    │       └── SEVIR_VIL_STORMEVENTS_2019_0701_1231.h5  (~4 GB)
    ├── ir069/                           # Satellite IR 6.9μm
    │   └── 2019/
    │       └── SEVIR_IR069_STORMEVENTS_2019_0701_1231.h5  (~2.4 GB)
    └── ir107/                           # Satellite IR 10.7μm
        └── 2019/
            └── SEVIR_IR107_STORMEVENTS_2019_0701_1231.h5  (~2.4 GB)
```

## Dataset Size Options

Notebooks 06 and 07 allow you to choose dataset size:

- **SMALL (~10 GB)**: Jul-Dec 2019, good for quick experiments
- **MEDIUM (~20 GB)**: Full 2019, recommended for course projects
- **LARGE (~50 GB)**: Complete dataset, for research

## Data Source

All data comes from the **SEVIR** (Storm EVent ImageRy) dataset:
- **AWS S3 Bucket**: `s3://sevir` (public access, no credentials needed)
- **Paper**: https://arxiv.org/abs/2006.09462
- **Website**: https://sevir.mit.edu

## Troubleshooting

**If downloads fail:**
1. Check internet connection
2. Verify you have 10-20 GB free disk space
3. Re-run the download cell in the notebook
4. If file is corrupted, delete it and re-download

**To re-download:**
Delete files in `data/sevir/` and re-run the notebook download cell.

**To save space:**
You can delete downloaded files after completing a notebook if needed. Each notebook will re-download what it needs.
