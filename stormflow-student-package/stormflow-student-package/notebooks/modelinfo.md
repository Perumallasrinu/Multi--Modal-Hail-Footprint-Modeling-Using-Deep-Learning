# StormFlow Notebooks: Model Architecture & Dataset Summary

**Course**: Advanced Weather Nowcasting with Deep Learning
**Framework**: PyTorch
**Dataset**: SEVIR (Storm EVent ImageRy)
**Domain**: Meteorological radar and satellite imagery

---

## Table of Contents
1. [Dataset Overview](#dataset-overview)
2. [Notebook 04: Baseline VIL Nowcasting](#notebook-04-baseline-vil-nowcasting)
3. [Notebook 06: Multimodal Nowcasting](#notebook-06-multimodal-nowcasting)
4. [Notebook 07: Synthetic Radar Generation](#notebook-07-synthetic-radar-generation)
5. [Notebook 07_A: Advanced Synthetic Radar](#notebook-07_a-advanced-synthetic-radar)
6. [Key Learnings & Pedagogical Notes](#key-learnings--pedagogical-notes)

---

## Dataset Overview

### SEVIR Dataset
**Source**: MIT Lincoln Laboratory
**Paper**: https://arxiv.org/abs/2006.09462
**S3 Bucket**: `s3://sevir` (AWS Open Data)

### Modalities Available

| Modality | Type | Resolution | Temporal | Description |
|----------|------|------------|----------|-------------|
| **VIL** | Radar | 384×384 | 49 frames @ 5min | Vertically Integrated Liquid (precipitation intensity) |
| **IR069** | Satellite | 192×192 | 49 frames @ 5min | GOES-16 ABI Band 9 (mid-level water vapor, 6.9 μm) |
| **IR107** | Satellite | 192×192 | 49 frames @ 5min | GOES-16 ABI Band 13 (cloud top temperature, 10.7 μm) |
| **LGHT** | Lightning | 48×48 | 49 frames @ 5min | GOES-16 GLM flash density (note: different event IDs) |

### Dataset Files Used

We use three dataset size configurations:

#### SMALL (~10 GB)
- **STORMEVENTS Jul-Dec 2019**
- VIL: `SEVIR_VIL_STORMEVENTS_2019_0701_1231.h5` (3.64 GB)
- IR069: `SEVIR_IR069_STORMEVENTS_2019_0701_1231.h5` (2.11 GB)
- IR107: `SEVIR_IR107_STORMEVENTS_2019_0701_1231.h5` (2.18 GB)
- **Valid events**: ~42 multimodal events
- **Use case**: Tutorials, quick experiments

#### MEDIUM (~20 GB)
- **All STORMEVENTS 2019 (Jan-Dec)**
- 2 files per modality (0101-0630, 0701-1231)
- **Valid events**: ~100+ multimodal events
- **Use case**: Course projects, reproducible results

#### LARGE (~50 GB)
- **RANDOMEVENTS 2019 (full year)**
- 3 files per modality covering full year
- **Valid events**: ~500+ multimodal events
- **Use case**: Research-grade models, publications

### Data Characteristics

**Spatial Coverage**: Continental United States (CONUS)
**Temporal Resolution**: 5 minutes between frames
**Sequence Length**: 49 timesteps (4 hours of data)
**Value Ranges**:
- VIL: 0-255 (uint8), represents dBZ scaled
- IR channels: int16, temperature in Kelvin
- LGHT: Flash count per pixel

**Key Challenge**: Different spatial resolutions require careful handling (upsampling/downsampling)

---

## Notebook 04: Baseline VIL Nowcasting

### Task
**Predict future radar (VIL) frames from past radar frames**

### Model Architecture

```
Input: (B, 12, 384, 384)  → 12 past VIL frames
Output: (B, 1, 384, 384)  → 1 future VIL frame (5 minutes ahead)
```

#### 3D ConvLSTM Encoder-Decoder

**Architecture Type**: Recurrent Convolutional Network
**Parameters**: ~2.5M

**Structure**:
```python
Encoder:
  ConvLSTM Layer 1: (12, 384, 384) → (64 channels, 384, 384)
    - 3×3 convolutions
    - LSTM gates for temporal modeling

  MaxPool: (384, 384) → (192, 192)

  ConvLSTM Layer 2: (192, 192) → (128 channels, 192, 192)

  MaxPool: (192, 192) → (96, 96)

  ConvLSTM Layer 3: (96, 96) → (256 channels, 96, 96)

Decoder:
  ConvLSTM Layer 1: (96, 96) → (256 channels, 96, 96)

  Upsample: (96, 96) → (192, 192)

  ConvLSTM Layer 2: (192, 192) → (128 channels, 192, 192)

  Upsample: (192, 192) → (384, 384)

  ConvLSTM Layer 3: (384, 384) → (64 channels, 384, 384)

  Output Conv: (64 channels, 384, 384) → (1, 384, 384)
```

**Key Components**:
- **ConvLSTM cells**: Combine convolutions with LSTM gates to model spatiotemporal patterns
- **Encoder-decoder**: Compresses spatial-temporal information, then reconstructs
- **Skip connections**: Optional (not in baseline)

### Training Configuration

```python
Loss: MSE (Mean Squared Error)
Optimizer: Adam
Learning Rate: 1e-3
Batch Size: 4
Epochs: 3-5
Input Timesteps: 12 (60 minutes of history)
Output Timesteps: 1 (5 minutes into future)
```

### Pedagogical Purpose
- Introduces spatiotemporal sequence modeling
- Demonstrates radar nowcasting basics
- Shows importance of temporal context
- Benchmark for more complex models

---

## Notebook 06: Multimodal Nowcasting

### Task
**Predict future radar (VIL) using multiple input modalities: VIL + satellite IR**

### Model Architecture

```
Input: (B, 3, 12, 192, 192)  → 3 modalities × 12 timesteps
  - Channel 0: VIL (radar)
  - Channel 1: IR069 (satellite water vapor)
  - Channel 2: IR107 (satellite cloud top temp)

Output: (B, 1, 1, 192, 192)  → VIL prediction 5 min ahead
```

#### 3D CNN Multimodal Fusion

**Architecture Type**: 3D Convolutional Neural Network
**Parameters**: ~555K

**Structure**:
```python
Input: Stack modalities as channels (C=3, T=12, H=192, W=192)

Encoder:
  Conv3D-1: 3 → 32 channels
    - Kernel: 3×3×3 (spatial + temporal)
    - ReLU activation

  Conv3D-2: 32 → 64 channels

  Conv3D-3: 64 → 128 channels

Decoder:
  Conv3D-4: 128 → 64 channels

  Conv3D-5: 64 → 32 channels

  Output: 32 → 1 channel

  AdaptiveAvgPool3D: Temporal pooling to get 1 output frame
```

**Key Innovation**:
- **Multimodal fusion**: Combines complementary information
  - VIL shows precipitation directly
  - IR069 shows water vapor (convection indicator)
  - IR107 shows cloud top temp (storm intensity)

### Data Preprocessing

**Critical**: Different spatial resolutions require alignment

```python
# VIL: native 384×384
# IR channels: native 192×192

# Solution: Downsample all to 192×192
vil_resized = F.interpolate(vil, size=(192, 192), mode='bilinear')
```

### Training Configuration

```python
Loss: MSE
Optimizer: Adam
Learning Rate: 1e-3
Batch Size: 2  # Reduced for memory efficiency
Epochs: 3
Spatial Size: 192×192  # Downsampled for memory
```

### Memory Optimization

**Challenge**: 3 modalities × 12 frames × 384×384 = 169 MB per batch
**Solution**:
- Downsample to 192×192 (4× reduction)
- Reduce batch size to 2
- Total memory: ~21 MB per batch (8× reduction)

### Pedagogical Purpose
- Demonstrates sensor fusion
- Shows trade-off between resolution and memory
- Teaches multimodal deep learning
- Real-world application: Combines radar + satellite

---

## Notebook 07: Synthetic Radar Generation

### Task
**Generate synthetic radar (VIL) from satellite imagery (IR069 + IR107)**

**Application**: Radar gap-filling in regions with satellite but no radar coverage

### Model Architecture

```
Input: (B, 2, 192, 192)  → IR069 + IR107 (single timestep)
Output: (B, 1, 192, 192) → Synthetic VIL
```

#### U-Net for Image-to-Image Translation

**Architecture Type**: Encoder-Decoder CNN with Skip Connections
**Parameters**: ~1.1M

**Structure**:
```python
Encoder (Downsampling):
  Block 1: 2 → 32 channels @ 192×192
    - Conv2D 3×3, BN, ReLU
    - Conv2D 3×3, BN, ReLU
  MaxPool → 96×96

  Block 2: 32 → 64 channels @ 96×96
  MaxPool → 48×48

  Block 3: 64 → 128 channels @ 48×48
  MaxPool → 24×24

  Block 4: 128 → 256 channels @ 24×24
  MaxPool → 12×12

Bottleneck:
  Block: 256 → 512 channels @ 12×12

Decoder (Upsampling + Skip Connections):
  UpConv → 24×24
  Concat with Encoder Block 4
  Block: 512 → 256 channels @ 24×24

  UpConv → 48×48
  Concat with Encoder Block 3
  Block: 256 → 128 channels @ 48×48

  UpConv → 96×96
  Concat with Encoder Block 2
  Block: 128 → 64 channels @ 96×96

  UpConv → 192×192
  Concat with Encoder Block 1
  Block: 64 → 32 channels @ 192×192

  Output: 32 → 1 channel @ 192×192
  Sigmoid activation (output in [0, 1])
```

**Key Components**:
- **Skip connections**: Pass high-res encoder features to decoder
  - Preserves spatial details
  - Prevents information loss
  - Critical for sharp weather features

- **Symmetric architecture**: Equal depth encoder/decoder

### Training Configuration

```python
Loss: MSE
Optimizer: Adam
Learning Rate: 2e-4
Batch Size: 4
Epochs: 5
Task Type: Single-frame synthesis (not temporal)
```

### Why U-Net?

**Advantages**:
1. Skip connections preserve spatial details
2. Proven for image-to-image translation
3. Handles different input/output modalities
4. Works well with limited data

**Comparison to Basic CNN**:
- Basic CNN: Blurry outputs (loses high-freq info)
- U-Net: Sharp outputs (skip connections preserve details)

### Pedagogical Purpose
- Image-to-image translation fundamentals
- U-Net architecture deep dive
- Real-world gap-filling application
- Cross-modal synthesis (satellite → radar)

---

## Notebook 07_A: Advanced Synthetic Radar

### Task
**Same as Notebook 07, but with research-grade quality**

### Major Improvements

#### 1. Higher Resolution
```
Basic: 192×192 (36,864 pixels)
Advanced: 384×384 (147,456 pixels) → 4× more pixels
```

#### 2. Advanced U-Net Architecture

**Architecture Type**: Deep U-Net with Residual Blocks
**Parameters**: ~2.2M (4× more than basic)

**Structure**:
```python
Encoder (5 levels):
  Level 1: 2 → 32 channels @ 384×384
    - Residual Block (2 residual connections)
  MaxPool → 192×192

  Level 2: 32 → 64 channels @ 192×192
    - Residual Block
  MaxPool → 96×96

  Level 3: 64 → 128 channels @ 96×96
    - Residual Block
  MaxPool → 48×48

  Level 4: 128 → 256 channels @ 48×48
    - Residual Block
  MaxPool → 24×24

  Level 5: 256 → 512 channels @ 24×24
    - Residual Block
  MaxPool → 12×12

Bottleneck:
  512 → 1024 channels @ 12×12
    - 3 Residual Blocks (deeper)

Decoder (5 levels with skip connections):
  Mirror of encoder with concatenations
```

**Residual Block**:
```python
class ResidualBlock(nn.Module):
    def forward(self, x):
        residual = x
        out = Conv2D(x)
        out = BN(out)
        out = ReLU(out)
        out = Conv2D(out)
        out = BN(out)
        out = out + residual  # Skip connection
        return ReLU(out)
```

#### 3. Perceptual Loss (VGG-based)

**Problem**: MSE loss creates blurry outputs
- MSE penalizes pixel-wise differences
- Leads to averaging (safe but blurry)
- Misses high-frequency details

**Solution**: Perceptual loss using pre-trained VGG16

```python
class VGGPerceptualLoss:
    def __init__(self):
        # Extract VGG16 feature layers
        self.layers = [3, 8, 15, 22]  # relu1_2, relu2_2, relu3_3, relu4_3

    def forward(self, pred, target):
        # Convert to RGB (VGG expects 3 channels)
        pred_rgb = pred.repeat(1, 3, 1, 1)
        target_rgb = target.repeat(1, 3, 1, 1)

        # Normalize to ImageNet stats
        pred_normalized = normalize(pred_rgb)
        target_normalized = normalize(target_rgb)

        # Extract features at multiple layers
        loss = 0
        for layer in self.layers:
            pred_features = vgg16_layer[layer](pred_normalized)
            target_features = vgg16_layer[layer](target_normalized)
            loss += MSE(pred_features, target_features)

        return loss / len(self.layers)
```

**Combined Loss**:
```python
Total_Loss = 1.0 × MSE_Loss + 0.1 × Perceptual_Loss
```

**Why This Works**:
- MSE ensures overall accuracy
- Perceptual ensures realistic textures/edges
- VGG features capture semantic similarity
- Results in sharp, realistic synthetic radar

#### 4. Advanced Training

```python
Optimizer: Adam
Learning Rate: 1e-4 (lower for stability)
Scheduler: ReduceLROnPlateau
  - Reduces LR when validation plateaus
  - Factor: 0.5
  - Patience: 2 epochs

Loss Tracking:
  - Total loss
  - MSE component
  - Perceptual component

Checkpointing: Save best validation model
```

### Comparison Table

| Feature | Notebook 07 (Basic) | Notebook 07_A (Advanced) |
|---------|---------------------|-------------------------|
| **Resolution** | 192×192 | 384×384 |
| **Architecture** | Basic U-Net | U-Net + Residual Blocks |
| **Depth** | 4 levels | 5 levels |
| **Parameters** | ~1.1M | ~2.2M |
| **Loss Function** | MSE only | MSE + VGG Perceptual |
| **Batch Size** | 4 | 2 |
| **Training Time** | ~10 min | ~30 min |
| **Output Quality** | Smooth/blurry | Sharp/realistic |
| **Use Case** | Education | Research/Production |

### Pedagogical Purpose
- Advanced loss functions (perceptual)
- Residual connections for deep networks
- Research-grade model development
- Quality vs computational trade-offs

---

## Key Learnings & Pedagogical Notes

### 1. Architecture Evolution

**Progression**:
```
Baseline (04) → Multimodal (06) → Synthesis (07) → Advanced (07_A)
ConvLSTM     → 3D CNN          → U-Net         → Advanced U-Net + Perceptual Loss
```

**Key Insight**: Architecture choice depends on task
- **Temporal forecasting**: ConvLSTM/3D CNN (model sequences)
- **Image synthesis**: U-Net (preserve spatial details)
- **High quality**: Add perceptual loss, residual blocks

### 2. Common Patterns

**All models share**:
1. Encoder-decoder structure (compression → reconstruction)
2. Progressive downsampling/upsampling
3. Feature extraction at multiple scales
4. ReLU activations, batch normalization
5. MSE loss (pixel-level accuracy)

**Key differences**:
- Temporal modeling: LSTM gates vs 3D convolutions
- Skip connections: Present in U-Net, optional in ConvLSTM
- Loss functions: MSE vs MSE + Perceptual

### 3. Data Handling Lessons

**Multi-resolution challenge**:
```
VIL: 384×384
IR: 192×192
LGHT: 48×48
```

**Solutions**:
1. **Downsample all to common size** (notebook 06)
   - Pro: Simple, memory-efficient
   - Con: Loses VIL detail

2. **Upsample smaller modalities** (notebook 07_A)
   - Pro: Preserves VIL resolution
   - Con: More memory, interpolation artifacts

### 4. Memory vs Performance Trade-offs

**Example from Notebook 06**:
```
Original: 384×384 × 3 modalities × 12 frames × 4 batch = 676 MB
Optimized: 192×192 × 3 modalities × 12 frames × 2 batch = 84 MB
Reduction: 8× less memory
Trade-off: 4× less spatial resolution
```

**Teaching moment**: Real-world ML requires constraints
- Memory limits (GPU VRAM)
- Training time budgets
- Accuracy requirements

### 5. Loss Function Impact

**MSE alone** (notebooks 04, 06, 07):
- Pro: Simple, interpretable, fast
- Con: Blurry outputs (minimizes risk by averaging)

**MSE + Perceptual** (notebook 07_A):
- Pro: Sharp, realistic outputs
- Con: Slower (VGG forward pass), harder to tune

**Teaching moment**: Loss function is crucial
- Pixel loss ≠ perceptual quality
- Domain-specific losses matter
- Multiple objectives often needed

### 6. Evaluation Considerations

**Metrics used**:
- MSE/RMSE: Pixel-level accuracy
- Validation loss: Generalization check

**Metrics NOT used (but should be)**:
- POD (Probability of Detection)
- FAR (False Alarm Rate)
- CSI (Critical Success Index)
- See notebook 08 for meteorological metrics

**Teaching moment**: Metrics must match application
- MSE good for regression
- Meteorology needs domain metrics
- Computer vision needs perceptual metrics

---

## Dataset Access & Setup

### Download Instructions

**From notebooks**:
- Notebook 06/07: Run download cell with `DATASET_SIZE = "SMALL"`
- Modify to "MEDIUM" or "LARGE" for more data

**Manual download**:
```python
import boto3
from botocore import UNSIGNED
from botocore.config import Config

s3 = boto3.client('s3', config=Config(signature_version=UNSIGNED))
bucket = "sevir"

# Download VIL file
s3.download_file(
    bucket,
    "data/vil/2019/SEVIR_VIL_STORMEVENTS_2019_0701_1231.h5",
    "data/sevir/vil/2019/SEVIR_VIL_STORMEVENTS_2019_0701_1231.h5"
)
```

### Catalog Usage

**SEVIR_CATALOG.csv** contains metadata:
- `id`: Unique event identifier
- `file_name`: Path to HDF5 file
- `file_index`: Index within HDF5 file
- `img_type`: Modality (vil, ir069, etc.)
- `time_utc`: Timestamp
- `lat`, `lon`: Geographic location

**Loading data**:
```python
import h5py
import pandas as pd

# Load catalog
df = pd.read_csv("data/SEVIR_CATALOG.csv")

# Find event
event_id = "S123456"
row = df[df["id"] == event_id].iloc[0]

# Load from HDF5
with h5py.File(f"data/sevir/{row['file_name']}", "r") as h5:
    data = h5[row["img_type"]][row["file_index"]]  # Shape: (H, W, T)
```

---

## Recommended Teaching Sequence

1. **Start with Notebook 04** (Baseline)
   - Establishes problem: radar nowcasting
   - Introduces ConvLSTM architecture
   - Simple single-modality case

2. **Move to Notebook 06** (Multimodal)
   - Extends to multiple sensors
   - Teaches sensor fusion
   - Introduces resolution challenges

3. **Teach Notebook 07** (Synthesis)
   - New task: cross-modal synthesis
   - U-Net architecture
   - Skip connections importance

4. **Advanced: Notebook 07_A**
   - Research-grade techniques
   - Perceptual loss theory
   - Residual blocks
   - Quality vs efficiency

5. **Culminate with Notebook 08** (Metrics)
   - Domain-specific evaluation
   - Real-world model assessment

---

## References & Further Reading

**SEVIR Dataset**:
- Paper: https://arxiv.org/abs/2006.09462
- Website: https://sevir.mit.edu

**Architectures**:
- ConvLSTM: https://arxiv.org/abs/1506.04214
- U-Net: https://arxiv.org/abs/1505.04597
- Residual Networks: https://arxiv.org/abs/1512.03385

**Loss Functions**:
- Perceptual Loss: https://arxiv.org/abs/1603.08155

**Applications**:
- Weather Nowcasting: https://www.nature.com/articles/s41586-021-03854-z

---

## Questions for Students

1. **Why does U-Net use skip connections?** What would happen without them?

2. **Compare ConvLSTM vs 3D CNN** for temporal modeling. When would you use each?

3. **Memory trade-off**: You have 8GB GPU. Would you train at 384×384 with batch=1 or 192×192 with batch=4? Why?

4. **Loss function design**: Why does perceptual loss create sharper images than MSE?

5. **Real-world deployment**: Which model (basic vs advanced) would you deploy for operational weather forecasting? Consider latency, accuracy, and infrastructure.

6. **Data efficiency**: We use only 42 events for SMALL dataset. How could you improve model performance with limited data? (Hint: augmentation, transfer learning, physics-informed losses)

---

**Last Updated**: 2025-10-07
**Course**: StormFlow Notebooks
**Instructor Notes**: This document summarizes models for AI teaching purposes
