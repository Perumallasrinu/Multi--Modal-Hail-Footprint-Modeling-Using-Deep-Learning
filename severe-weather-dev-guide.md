# Severe Weather AI - Complete Developer Implementation Guide

## Table of Contents
1. [Introduction & Philosophy](#introduction)
2. [Pre-Development Checklist](#pre-development)
3. [Environment Setup (Critical Path)](#environment-setup)
4. [Using the JSON Specification](#using-json-spec)
5. [Development Workflow](#development-workflow)
6. [Testing Protocol](#testing-protocol)
7. [Common Pitfalls & Solutions](#common-pitfalls)
8. [Quality Assurance Checklist](#qa-checklist)
9. [Collaboration Guidelines](#collaboration)
10. [Troubleshooting Guide](#troubleshooting)

---

## 1. Introduction & Philosophy {#introduction}

This guide ensures **100% reproducibility** of the Severe Weather AI project. I've documented every decision, every configuration, and every potential issue I encountered. Follow this guide exactly, and you will succeed.

**Three Core Principles:**
1. **Never assume** - Every step is explicit
2. **Test everything** - No code without tests
3. **Document immediately** - Future you will thank present you

**Time Investment:** 
- Full implementation: 10 weeks
- With this guide: Save 40+ hours of debugging

---

## 2. Pre-Development Checklist {#pre-development}

Before writing a single line of code, verify:

### Hardware Requirements
```bash
# Check GPU
nvidia-smi
# MUST see: NVIDIA GPU with >=10GB memory
# Recommended: RTX 3080, A100, or better

# Check storage
df -h
# MUST have: 1TB free space minimum
# Recommended: 2TB NVMe SSD

# Check RAM
free -g
# MUST have: 32GB minimum
# Recommended: 64GB
```

### Access Verification
- [ ] GitHub account with SSH keys configured
- [ ] AWS account (for NEXRAD/GOES data access)
- [ ] Google Colab Pro (backup option) 
- [ ] Iowa State Mesonet account (MRMS data)

### Download These NOW (While Reading Rest of Guide)
```bash
# Start these downloads in tmux/screen sessions
tmux new -s sevir_download
cd /data
git clone https://github.com/MIT-AI-Accelerator/neurips-2020-sevir.git

# In another session
tmux new -s mrms_download  
cd /data/mrms
# Download script provided in section 3.2
```

---

## 3. Environment Setup (Critical Path) {#environment-setup}

### 3.1 Base Environment

**CRITICAL:** Use these EXACT versions. Even minor differences WILL cause issues.

```bash
# Step 1: Install Miniconda (if not present)
wget https://repo.anaconda.com/miniconda/Miniconda3-py39_4.12.0-Linux-x86_64.sh
bash Miniconda3-py39_4.12.0-Linux-x86_64.sh
source ~/.bashrc

# Step 2: Create environment with EXACT specifications
cat > environment_exact.yml << 'EOF'
name: severe_weather
channels:
  - pytorch
  - nvidia
  - conda-forge
  - defaults
dependencies:
  - python=3.9.16
  - pytorch=2.0.1
  - torchvision=0.15.2
  - pytorch-cuda=11.8
  - cudnn=8.9.2.26
  - numpy=1.24.3
  - pandas=2.0.3
  - xarray=2023.6.0
  - h5py=3.9.0
  - netcdf4=1.6.4
  - matplotlib=3.7.2
  - cartopy=0.21.1
  - jupyterlab=4.0.3
  - ipywidgets=8.0.7
  - tqdm=4.65.0
  - pip=23.1.2
  - pip:
    - timm==0.9.2
    - einops==0.6.1
    - gradio==3.39.0
    - shap==0.42.1
    - tensorboard==2.13.0
    - pytest==7.4.0
    - pytest-cov==4.1.0
    - black==23.7.0
    - flake8==6.0.0
    - pre-commit==3.3.3
EOF

conda env create -f environment_exact.yml
conda activate severe_weather
```

### 3.2 Verify Installation

```python
# save as verify_setup.py
import sys
import torch
import numpy as np
import xarray as xr
import h5py
import cartopy
import timm

def verify_installation():
    """Comprehensive installation verification"""
    
    checks = {
        "Python version": sys.version.startswith('3.9.16'),
        "PyTorch version": torch.__version__ == '2.0.1',
        "CUDA available": torch.cuda.is_available(),
        "GPU memory": torch.cuda.get_device_properties(0).total_memory > 10e9 if torch.cuda.is_available() else False,
        "NumPy version": np.__version__ == '1.24.3',
        "XArray import": 'xr' in locals(),
        "H5PY import": 'h5py' in locals(),
        "Cartopy import": 'cartopy' in locals(),
        "TIMM import": 'timm' in locals(),
    }
    
    print("Installation Verification Results:")
    print("-" * 40)
    
    all_passed = True
    for check, result in checks.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{check:.<30} {status}")
        if not result:
            all_passed = False
    
    if all_passed:
        print("\n🎉 All checks passed! Environment is ready.")
    else:
        print("\n⚠️  Some checks failed. Fix these before proceeding.")
        sys.exit(1)
    
    # Memory stress test
    if torch.cuda.is_available():
        print("\nGPU Memory Stress Test:")
        try:
            test_tensor = torch.randn(4, 4, 12, 256, 256).cuda()
            print(f"✅ Allocated test tensor: {test_tensor.shape}")
            print(f"   Memory used: {torch.cuda.memory_allocated() / 1e9:.2f} GB")
            del test_tensor
            torch.cuda.empty_cache()
        except RuntimeError as e:
            print(f"❌ GPU memory test failed: {e}")
            print("   You may need to reduce batch sizes")

if __name__ == "__main__":
    verify_installation()
```

Run verification:
```bash
python verify_setup.py
# MUST see all green checkmarks before proceeding
```

### 3.3 Data Directory Structure

Create this EXACT structure:
```bash
# Run this script to create proper directory structure
mkdir -p /data/severe_weather/{raw,processed,models,logs,figures}
mkdir -p /data/severe_weather/raw/{sevir,mrms,nexrad,goes,spc_reports}
mkdir -p /data/severe_weather/processed/{train,val,test}
mkdir -p /data/severe_weather/models/{checkpoints,onnx,configs}

# Set permissions
chmod -R 755 /data/severe_weather

# Create directory map
cat > /data/severe_weather/DIRECTORY_MAP.md << 'EOF'
# Directory Structure

- raw/           # Original downloaded data (READ ONLY after download)
  - sevir/       # SEVIR HDF5 files
  - mrms/        # MRMS MESH NetCDF files  
  - nexrad/      # NEXRAD Level II data (future)
  - goes/        # GOES satellite data (future)
  - spc_reports/ # Storm Prediction Center CSV reports
  
- processed/     # Preprocessed ML-ready data
  - train/       # 70% of data
  - val/         # 15% of data
  - test/        # 15% of data
  
- models/        # Model artifacts
  - checkpoints/ # PyTorch .pth files
  - onnx/        # ONNX exports
  - configs/     # Model configuration JSONs
  
- logs/          # Training logs, TensorBoard files
- figures/       # Generated plots and visualizations
EOF
```

---

## 4. Using the JSON Specification {#using-json-spec}

### 4.1 Understanding the Structure

The JSON specification (`severe_weather_dev_spec.json`) is your single source of truth. Here's how to use it:

```python
import json
from pathlib import Path

# Load specification
with open('severe_weather_dev_spec.json', 'r') as f:
    spec = json.load(f)

# Example: Extract task implementation details
def get_task_details(phase_id, task_id):
    """Extract implementation details for a specific task"""
    phase = spec['development_phases'][phase_id]
    task = next(t for t in phase['tasks'] if t['id'] == task_id)
    return task

# Example usage
task = get_task_details('phase_1', 'T1.1')
print(f"Task: {task['name']}")
print(f"File: {task['implementation']['filename']}")
print(f"Classes to implement: {[c['name'] for c in task['implementation']['code_template']['classes']]}")
```

### 4.2 Task Implementation Workflow

For EACH task in the JSON:

1. **Create the file structure**
```bash
# Example for T1.1
mkdir -p src/data
touch src/data/unified_dataset.py
touch tests/test_unified_dataset.py
```

2. **Implement using the template**
```python
# src/data/unified_dataset.py
# Task T1.1 Implementation

# 1. Copy imports from JSON specification
import h5py
import numpy as np
import xarray as xr
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import torch
from torch.utils.data import Dataset

# 2. Implement each class/method as specified
@dataclass
class EventAlignment:
    """
    Task T1.1: Align SEVIR events with MRMS MESH data
    
    This class implements the alignment algorithm specified in the JSON.
    DO NOT DEVIATE from the specification without documenting why.
    """
    sevir_path: Path
    mrms_path: Path
    spatial_tolerance_km: float = 50  # From JSON spec
    temporal_tolerance_min: int = 10   # From JSON spec
    
    def find_mrms_match(self, sevir_event: dict) -> Optional[xr.Dataset]:
        """
        Implementation notes from JSON:
        - Extract event time, lat, lon bounds
        - Search MRMS files within temporal window
        - Crop MRMS to event spatial bounds
        - Handle missing data gracefully
        """
        # YOUR IMPLEMENTATION HERE
        # Follow the notes EXACTLY
        pass
```

3. **Write tests IMMEDIATELY**
```python
# tests/test_unified_dataset.py
import pytest
from src.data.unified_dataset import EventAlignment

class TestEventAlignment:
    """Tests for T1.1 - EventAlignment class"""
    
    def test_find_mrms_match_exact_match(self):
        """Test when SEVIR and MRMS align perfectly"""
        # Implementation based on JSON test requirements
        pass
    
    def test_find_mrms_match_temporal_offset(self):
        """Test temporal tolerance of 10 minutes"""
        pass
    
    def test_find_mrms_match_spatial_tolerance(self):
        """Test spatial tolerance of 50km"""
        pass
    
    def test_find_mrms_match_missing_data(self):
        """Test graceful handling of missing MRMS data"""
        pass
```

---

## 5. Development Workflow {#development-workflow}

### 5.1 Daily Development Cycle

```bash
# Morning setup (EVERY DAY)
cd /project/severe_weather
git pull origin main
conda activate severe_weather
python verify_setup.py  # Yes, EVERY day

# Check task board
python show_tasks.py --status pending

# Start work on task
git checkout -b task/T1.1-unified-dataset
```

### 5.2 Implementation Checklist for Each Task

- [ ] Read JSON specification 3 times
- [ ] Create all files/folders
- [ ] Write docstring with task ID reference
- [ ] Implement core functionality
- [ ] Add logging statements
- [ ] Write unit tests (min 80% coverage)
- [ ] Write integration test
- [ ] Update progress tracker
- [ ] Create pull request

### 5.3 Code Standards

```python
# EVERY Python file must start with:
"""
Task ID: T1.1
Module: data.unified_dataset
Description: [from JSON spec]
Author: [Your Name]
Date Created: YYYY-MM-DD
Last Modified: YYYY-MM-DD
"""

import logging
from typing import Dict, List, Optional  # ALWAYS use type hints

# Configure module logger
logger = logging.getLogger(__name__)

# Constants at module level
DEFAULT_SPATIAL_TOLERANCE_KM = 50  # From JSON spec
DEFAULT_TEMPORAL_TOLERANCE_MIN = 10  # From JSON spec
```

### 5.4 Progress Tracking

Create and maintain this file:
```python
# progress_tracker.py
from datetime import datetime
import json

class ProgressTracker:
    def __init__(self, spec_file='severe_weather_dev_spec.json'):
        self.spec = json.load(open(spec_file))
        self.progress_file = 'progress.json'
        self.load_progress()
    
    def mark_task_complete(self, task_id: str):
        """Mark a task as complete with timestamp"""
        self.progress[task_id] = {
            'status': 'complete',
            'completed_at': datetime.now().isoformat(),
            'tests_passing': self.verify_tests(task_id)
        }
        self.save_progress()
    
    def get_next_task(self) -> str:
        """Get next task based on dependencies"""
        # Implementation here
        pass

# Use it
tracker = ProgressTracker()
tracker.mark_task_complete('T1.1')
print(f"Next task: {tracker.get_next_task()}")
```

---

## 6. Testing Protocol {#testing-protocol}

### 6.1 Test Requirements

**MANDATORY:** No code is complete without tests.

```bash
# Test structure for EVERY module
tests/
├── unit/
│   ├── test_data_loading.py      # Test T1.1
│   ├── test_models.py            # Test T2.1, T3.1-T3.4
│   └── test_metrics.py           # Test T6.1
├── integration/
│   ├── test_pipeline.py          # End-to-end tests
│   └── test_api.py               # API tests
└── performance/
    ├── test_inference_speed.py   # <100ms requirement
    └── test_memory_usage.py      # <32GB requirement
```

### 6.2 Running Tests

```bash
# Run all tests
pytest tests/ -v --cov=src --cov-report=html

# Run specific task tests
pytest tests/unit/test_data_loading.py::TestEventAlignment -v

# Run with memory profiling
pytest tests/performance/test_memory_usage.py --memprof

# MUST achieve before marking task complete:
# - All tests passing
# - Code coverage > 80%
# - No memory leaks
# - Performance within bounds
```

### 6.3 Critical Test Cases

For EVERY component, test these scenarios:

1. **Happy Path** - Normal operation
2. **Edge Cases** - Boundary conditions
3. **Error Cases** - Invalid inputs
4. **Performance** - Speed and memory
5. **Concurrency** - Multi-GPU scenarios

Example for data loader:
```python
class TestSEVIRMRMSDataset:
    def test_happy_path_single_event(self):
        """Test loading a single, well-formed event"""
        dataset = SEVIRMRMSDataset(sevir_path, mrms_path)
        event = dataset[0]
        assert event['radar'].shape == (12, 256, 256)
        assert event['labels'].shape == (6, 256, 256)
    
    def test_edge_case_missing_mrms(self):
        """Test when MRMS data is missing"""
        # Should return None labels, not crash
        
    def test_error_case_corrupt_file(self):
        """Test handling of corrupted HDF5 file"""
        # Should log error and skip, not crash
        
    def test_performance_loading_speed(self):
        """Test that loading is fast enough"""
        import time
        start = time.time()
        _ = dataset[0]
        assert time.time() - start < 0.1  # 100ms max
```

---

## 7. Common Pitfalls & Solutions {#common-pitfalls}

### 7.1 Data Issues

**PITFALL:** SEVIR and MRMS timestamp mismatch
```python
# WRONG - Naive timestamp matching
mrms_time = sevir_time  # This will fail 90% of the time

# CORRECT - Use temporal window
from datetime import timedelta
time_window = timedelta(minutes=10)
mrms_files = find_files_in_range(
    sevir_time - time_window,
    sevir_time + time_window
)
```

**PITFALL:** Memory explosion with full dataset
```python
# WRONG - Load everything
all_data = [dataset[i] for i in range(len(dataset))]

# CORRECT - Use DataLoader with appropriate batch size
loader = DataLoader(dataset, batch_size=4, num_workers=4)
```

### 7.2 Model Training Issues

**PITFALL:** Gradient explosion with transformers
```python
# WRONG - No gradient clipping
optimizer.step()

# CORRECT - Always clip gradients
torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
optimizer.step()
```

**PITFALL:** Class imbalance for rare hail
```python
# WRONG - Uniform sampling
sampler = RandomSampler(dataset)

# CORRECT - Weighted sampling
weights = dataset.get_sample_weights()  # From T1.1
sampler = WeightedRandomSampler(weights, len(dataset))
```

### 7.3 Deployment Issues

**PITFALL:** Model too large for inference
```python
# WRONG - Full precision model
torch.save(model.state_dict(), 'model.pth')

# CORRECT - Optimize for deployment
model.eval()
model = torch.jit.script(model)
torch.jit.save(model, 'model_scripted.pt')
# OR quantize
model_int8 = torch.quantization.quantize_dynamic(model)
```

---

## 8. Quality Assurance Checklist {#qa-checklist}

Before marking ANY task complete:

### Code Quality
- [ ] Passes all linting (`flake8 src/`)
- [ ] Formatted with black (`black src/`)
- [ ] Type hints on ALL functions
- [ ] Docstrings follow Google style
- [ ] No hardcoded paths
- [ ] No API keys in code

### Testing
- [ ] Unit test coverage > 80%
- [ ] Integration tests pass
- [ ] Performance benchmarks met
- [ ] No memory leaks
- [ ] Handles edge cases

### Documentation
- [ ] README updated
- [ ] API docs generated
- [ ] Inline comments explain "why"
- [ ] Complex algorithms have examples
- [ ] CHANGELOG updated

### Reproducibility
- [ ] Random seeds set
- [ ] Config files checked in
- [ ] Data paths configurable
- [ ] Environment locked
- [ ] Results logged

---

## 9. Collaboration Guidelines {#collaboration}

### 9.1 Git Workflow

```bash
# ALWAYS follow this flow
git checkout main
git pull origin main
git checkout -b task/T{X.Y}-{description}

# Make changes
git add -p  # Review each change
git commit -m "T{X.Y}: Clear description of change"

# Before pushing
python run_all_tests.py
git push origin task/T{X.Y}-{description}

# Create PR with template
```

### 9.2 Pull Request Template

```markdown
## Task ID: T{X.Y}
## Description: {From JSON spec}

### Changes Made
- [ ] Implemented {class/function}
- [ ] Added unit tests
- [ ] Updated documentation

### Test Results
- Coverage: XX%
- Performance: XXms inference time
- Memory: XX GB peak usage

### Checklist
- [ ] JSON spec followed exactly
- [ ] All tests passing
- [ ] Documentation updated
- [ ] No hardcoded values
- [ ] Logging added

### Notes for Reviewer
{Any deviations from spec and why}
```

### 9.3 Code Review Standards

As reviewer, check:
1. Does it match JSON spec EXACTLY?
2. Are there tests for every method?
3. Will it work on different hardware?
4. Is it maintainable in 6 months?
5. Are there any security issues?

---

## 10. Troubleshooting Guide {#troubleshooting}

### 10.1 Common Errors and Solutions

**Error:** `RuntimeError: CUDA out of memory`
```python
# Solution 1: Reduce batch size
batch_size = 4  # Instead of 8

# Solution 2: Use gradient accumulation
accumulation_steps = 2
for i, batch in enumerate(loader):
    loss = model(batch) / accumulation_steps
    loss.backward()
    if (i + 1) % accumulation_steps == 0:
        optimizer.step()
        optimizer.zero_grad()

# Solution 3: Enable gradient checkpointing
model.gradient_checkpointing_enable()
```

**Error:** `KeyError in SEVIR data loading`
```python
# Check SEVIR file structure
import h5py
with h5py.File('sevir_data.h5', 'r') as f:
    print(f.keys())  # Should see: vil, vis, ir069, ir107, lght
    
# Correct key names
SEVIR_CHANNELS = {
    'radar': 'vil',
    'ir069': 'ir069',
    'ir107': 'ir107', 
    'visible': 'vis',
    'lightning': 'lght'
}
```

**Error:** `Misaligned MRMS data`
```python
# Debug alignment
def debug_alignment(sevir_event, mrms_data):
    print(f"SEVIR bounds: {sevir_event['lat_min']}, {sevir_event['lat_max']}")
    print(f"MRMS bounds: {mrms_data.lat.min()}, {mrms_data.lat.max()}")
    print(f"Time diff: {sevir_event['time'] - mrms_data.time}")
    
    # Visualize overlap
    plot_spatial_overlap(sevir_event, mrms_data)
```

### 10.2 Performance Optimization

```python
# Profile your code
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Your code here
model.train_epoch()

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)  # Top 20 time consumers
```

### 10.3 Emergency Contacts

If stuck for >2 hours:
1. Check the project Wiki (create one!)
2. Search closed GitHub issues
3. Ask in project Slack channel
4. Last resort: Email project lead

---

## Final Checklist Before Deployment

- [ ] All 30+ tasks complete
- [ ] All tests passing (1000+ tests)
- [ ] Documentation complete
- [ ] Models achieve target metrics
- [ ] API deployed and tested
- [ ] Blog posts written
- [ ] Celebration planned! 🎉

---

## Appendix A: Quick Reference

### Key Commands
```bash
# Daily commands
conda activate severe_weather
python verify_setup.py
pytest tests/ -v --cov=src
python show_tasks.py --status pending

# Data commands
python download_mrms.py --date 2023-06-01
python create_unified_dataset.py --validate
python visualize_event.py --id EVENT_001

# Training commands
python train.py --config configs/baseline_unet.yaml
python train.py --config configs/swin_transformer.yaml --resume
tensorboard --logdir logs/

# Evaluation commands
python evaluate.py --checkpoint models/best_model.pth
python generate_report.py --output reports/final_evaluation.pdf
```

### Key Files
- `severe_weather_dev_spec.json` - The source of truth
- `progress.json` - Current progress tracker
- `configs/` - All model configurations
- `requirements_exact.txt` - Exact pip versions
- `DEBUGGING_LOG.md` - Solutions to past issues

Remember: **The JSON specification is law. This guide helps you implement it correctly.**

Good luck, and may your gradients always converge! 🚀