# StormFlow Notebooks - Student Package

**Weather Nowcasting with Deep Learning**
A hands-on lecture series using the SEVIR dataset for precipitation forecasting.

## 📦 Package Contents

This self-contained package includes everything you need to learn weather nowcasting:

```
stormflow-student-package/
├── README.md                  # This file - setup instructions
├── requirements.txt           # Python dependencies
├── notebooks/                 # Jupyter notebooks (00-07A + 08)
│   ├── 00_Quickstart_Smoke.ipynb
│   ├── 01_SEVIR_Catalog_Filter_and_Sync.ipynb
│   ├── 02_SEVIR_VIL_Read_and_Visualize.ipynb
│   ├── 03_MRMS_Browse_Download_Plot.ipynb
│   ├── 04_Fuse_SEVIR_and_MRMS.ipynb
│   ├── 05_Baseline_Nowcasting_VIL_PyTorch.ipynb
│   ├── 06_Multimodal_Nowcasting_SEVIR.ipynb
│   ├── 07_Synthetic_Radar_ABI_GLM_to_VIL.ipynb
│   ├── 07_A_Advanced_Synthetic_Radar.ipynb
│   ├── 08_Verification_Metrics.ipynb
│   └── modelinfo.md           # Model architecture reference
├── utils/                     # Helper utilities
│   └── utils.py               # Common functions for notebooks
└── data/                      # Data directory (initially empty)
    └── README.md              # Data download instructions
```

---

## 🚀 Quick Start Guide

### Prerequisites

- **Python 3.8+** installed on your machine
- **10-20 GB free disk space** (for SEVIR data)
- **Internet connection** (for downloading data)
- **Optional**: GPU with CUDA for faster training (CPU works too)

### Step 1: Install Python Dependencies

Open a terminal/command prompt in this folder and run:

```bash
pip install -r requirements.txt
```

**Alternative (using conda):**
```bash
conda create -n stormflow python=3.9
conda activate stormflow
pip install -r requirements.txt
```

### Step 2: Launch Jupyter Notebook

From this directory, run:

```bash
jupyter notebook
```

This will open your browser with the Jupyter interface.

### Step 3: Start with Notebook 00

Navigate to `notebooks/` and open **`00_Quickstart_Smoke.ipynb`** to test your setup.

---

## 📚 Lecture Series Overview

### **Notebooks 00-03: Data & Visualization**
- **00**: Quick setup test
- **01**: SEVIR catalog exploration and event filtering
- **02**: Reading and visualizing VIL (radar) data
- **03**: MRMS radar data download and processing

### **Notebooks 04-05: Baseline Models**
- **04**: ConvLSTM nowcasting model (spatiotemporal RNN)
- **05**: 3D CNN baseline with temporal convolutions

### **Notebooks 06-07A: Multimodal & Advanced Models**
- **06**: Multimodal nowcasting (VIL + IR069 + IR107 satellite)
- **07**: Synthetic radar generation (satellite → radar)
- **07_A**: Advanced U-Net with perceptual loss and high resolution

### **Notebook 08: Evaluation**
- **08**: Meteorological verification metrics (POD, CSI, BIAS)

### **Reference**
- **modelinfo.md**: Detailed model architecture comparisons

---

## 💾 Data Download

The notebooks will **automatically download** SEVIR data from AWS S3 when you run them.

**What gets downloaded:**
- **SEVIR_CATALOG.csv** (~10 MB) - Event metadata
- **VIL files** (~4-10 GB) - Radar precipitation data
- **IR069/IR107 files** (~5 GB) - Satellite imagery

**Dataset size options** (configurable in notebooks):
- **SMALL** (~10 GB): Jul-Dec 2019, good for tutorials
- **MEDIUM** (~20 GB): Full 2019, recommended for students
- **LARGE** (~50 GB): Full dataset, for research

**Download happens automatically in each notebook**, or you can pre-download using notebook 01.

---

## 🔧 Troubleshooting

### Problem: "ModuleNotFoundError: No module named 'torch'"
**Solution:** Install PyTorch:
```bash
pip install torch torchvision
```

### Problem: "ImportError: No module named 'utils'"
**Solution:** Make sure you're running notebooks from the `notebooks/` folder, and `utils/` exists in the parent directory.

### Problem: "OSError: Unable to open file (corrupted HDF5)"
**Solution:** Delete the corrupted file in `data/sevir/` and re-run the download cell in the notebook.

### Problem: Kernel crashes during training
**Solution:** Reduce batch size or image resolution (see notebook comments).

### Problem: "403 Forbidden" or "404 Not Found" when downloading SEVIR
**Solution:**
- Check your internet connection
- SEVIR uses AWS S3 anonymous access (no credentials needed)
- Try re-running the download cell

### Problem: Jupyter notebook won't start
**Solution:**
```bash
pip install --upgrade jupyter notebook
```

---

## 🎓 Learning Path

**Recommended order for students:**

1. **Start here**: `00_Quickstart_Smoke.ipynb` → Test your setup
2. **Data basics**: `01` → `02` → Understand SEVIR data structure
3. **First model**: `04_Fuse_SEVIR_and_MRMS.ipynb` → Train ConvLSTM
4. **Multimodal**: `06_Multimodal_Nowcasting_SEVIR.ipynb` → Use satellite data
5. **Advanced**: `07_A_Advanced_Synthetic_Radar.ipynb` → Perceptual loss
6. **Evaluation**: `08_Verification_Metrics.ipynb` → Assess model quality

**Skip if not interested:**
- Notebook 03: MRMS data (optional alternative to SEVIR)
- Notebook 05: Duplicate baseline (similar to 04)
- Notebook 07: Basic version (use 07_A instead)

---

## 📊 Expected Results

After completing the series, you'll have trained models with these performances:

| Model | Architecture | CSI@1mm | Training Time |
|-------|-------------|---------|---------------|
| Persistence | Baseline | 0.32 | 0 min |
| ConvLSTM (NB 04) | Spatiotemporal RNN | 0.41 | ~10 min |
| 3D-CNN (NB 06) | Multimodal fusion | 0.38 | ~15 min |
| Advanced U-Net (NB 07_A) | Perceptual loss | 0.43 | ~30 min |

**CSI@1mm** = Critical Success Index at 1mm/hr precipitation threshold (higher is better)

---

## 🔬 Technical Details

### SEVIR Dataset
- **Source**: MIT Lincoln Laboratory
- **Coverage**: 2017-2019 US storm events
- **Modalities**: VIL (radar), IR069, IR107, VIS (satellite), LGHT (lightning)
- **Resolution**: 384×384 km (varies by modality)
- **Temporal**: 49 frames @ 5-min intervals (~4 hours)

### Hardware Requirements
- **Minimum**: 8 GB RAM, CPU only, ~15 GB disk
- **Recommended**: 16 GB RAM, NVIDIA GPU with 6+ GB VRAM, ~30 GB disk
- **Optional**: 32 GB RAM, NVIDIA GPU with 12+ GB VRAM for full resolution

### Software Versions Tested
- Python 3.8, 3.9, 3.10
- PyTorch 2.0+
- CUDA 11.8+ (optional, for GPU)

---

## 📖 Additional Resources

### SEVIR Dataset Paper
[arxiv.org/abs/2006.09462](https://arxiv.org/abs/2006.09462)
*"SEVIR: A Storm Event Imagery Dataset for Deep Learning Applications in Radar and Satellite Meteorology"*

### Related Work
- **ConvLSTM**: [arxiv.org/abs/1506.04214](https://arxiv.org/abs/1506.04214)
- **U-Net**: [arxiv.org/abs/1505.04597](https://arxiv.org/abs/1505.04597)
- **Perceptual Loss**: [arxiv.org/abs/1603.08155](https://arxiv.org/abs/1603.08155)

### SEVIR Data Access
- **AWS S3 Bucket**: `s3://sevir` (public, no credentials needed)
- **Official site**: [sevir.mit.edu](https://sevir.mit.edu)

---

## 🤝 Support & Questions

**For technical issues:**
- Check the troubleshooting section above
- Review notebook comments and markdown cells
- Verify Python package versions match `requirements.txt`

**For conceptual questions:**
- Read `modelinfo.md` for model architecture details
- Review the notebook markdown explanations
- Check the SEVIR paper for dataset details

---

## 📝 License & Attribution

**Notebooks**: Educational use, please cite SEVIR paper if publishing results.

**SEVIR Dataset**: Licensed under CC BY-NC-SA 4.0 by MIT Lincoln Laboratory.

**Citation:**
```
@article{veillette2020sevir,
  title={SEVIR: A Storm Event Imagery Dataset for Deep Learning Applications in Radar and Satellite Meteorology},
  author={Veillette, Mark S and Samsi, Siddharth and Mattioli, Christopher J},
  journal={Advances in Neural Information Processing Systems},
  volume={33},
  year={2020}
}
```

---

## ✅ Getting Started Checklist

Before starting the notebooks, verify:

- [ ] Python 3.8+ installed (`python --version`)
- [ ] Installed dependencies (`pip install -r requirements.txt`)
- [ ] Jupyter notebook launches (`jupyter notebook`)
- [ ] Notebook 00 runs without errors
- [ ] At least 15 GB free disk space
- [ ] Internet connection active (for data download)

---

**Happy Learning!** 🌩️⚡🌧️

For questions or feedback about this package, contact your instructor.

*Last updated: October 2025*
