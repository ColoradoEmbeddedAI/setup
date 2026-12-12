# 2A GPU training

Installs: PyTorch that trains on your computer's GPU, in its own Python
3.12 virtual environment: CUDA for an NVIDIA GPU (Linux or WSL2), or MPS
for Apple Silicon.

Optional. Training also runs on the CPU (slower), or on Google Colab's free
GPU (part 1A). Use this part only if your computer has a suitable GPU: an
NVIDIA GPU on Ubuntu or WSL2, or an Apple Silicon Mac. Step 1 tells you
whether yours qualifies; if it doesn't, skip this part and train on the CPU
or on Colab. Nothing in the course requires a GPU.

Only training runs here. Exporting with ExecuTorch, simulation and Renode
stay in the part 1C environment. Do not install a CUDA PyTorch in the part
1C environment: ExecuTorch needs its CPU build.

Versions are in [pins.env](../pins.env): `PIP_2A*`, `TORCH_INDEX_2A*`.

| Item | Pinned version |
|---|---|
| PyTorch | 2.15.0 (CUDA 13.2 build, or the macOS build with MPS) |
| PyTorch, older NVIDIA drivers | 2.14.1 (CUDA 12.6 build) |
| NumPy | 2.5.5 |

Checkpoints saved on the GPU load the same way in the CPU environments, as
long as the scripts save CPU tensors, which the course's scripts do.

## Steps

### 1. Check your GPU

**NVIDIA (Ubuntu or WSL2)**

```bash
nvidia-smi
```

It should list your GPU and, at the top right, `CUDA Version: X.Y`. That
is the newest CUDA version your driver supports.

If `nvidia-smi` is not found, or says it couldn't communicate with the
driver:

- If the computer has an NVIDIA GPU, install or update the NVIDIA driver
  (Ubuntu: `sudo ubuntu-drivers install`, then reboot; WSL2: see below), and
  run `nvidia-smi` again.
- If it has no NVIDIA GPU, skip this part.

**AMD, Intel or other GPUs** are not supported by this part. PyTorch's
AMD (ROCm) builds work only on native Linux with specific GPUs, not on WSL2
or macOS, and the course doesn't test them. Train on the CPU or on Colab
instead.

On WSL2, install the NVIDIA driver on Windows, not inside Ubuntu. Recent
Windows drivers include WSL2 support. `nvidia-smi` must work inside
Ubuntu.

**Apple Silicon**

Every Apple Silicon Mac (M-series, or the A-series chip in recent MacBooks)
has an MPS GPU. To confirm, with any PyTorch environment active:
`python -c "import torch; print(torch.backends.mps.is_available())"` should
print `True`.

On a Mac the part 1C environment's PyTorch already includes MPS. A course
script that has a `--device` option can train on the GPU there with
`--device mps`, without this part.

### 2. NVIDIA: create the environment

```bash
sudo apt install -y python3.12 python3.12-venv
python3.12 -m venv ~/venvs/torch-gpu
source ~/venvs/torch-gpu/bin/activate
python -m pip install pip==26.3
```

If `nvidia-smi` shows CUDA 13.2 or newer:

```bash
pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cu132
pip install numpy==2.5.5
```

If it shows CUDA 12.6 up to 13.1:

```bash
pip install torch==2.14.1+cu126 --index-url https://download.pytorch.org/whl/cu126
pip install numpy==2.5.5
```

If it shows a CUDA version older than 12.6, update the NVIDIA driver
first.

### 3. Apple Silicon: create the environment

```bash
brew install python@3.12
python3.12 -m venv ~/venvs/torch-gpu
source ~/venvs/torch-gpu/bin/activate
python -m pip install pip==26.3
pip install torch==2.15.0 numpy==2.5.5
```

The standard macOS PyTorch includes the `mps` backend.

### 4. Check it works

```bash
cd ~/setup
python3 check_setup.py --part 2A
```

The `training device` line should say `cuda` or `mps`.

To use it: train in this environment, and do everything else (export,
evaluation with ExecuTorch, Renode) in the part 1C environment. Both can
work in the same project folder at the same time, in two terminals. A lab
that uses this part says how to split its training script between the two
environments.

## Troubleshooting

- **`training device: cpu`, but `nvidia-smi` works.** pip installed a CPU
  build. Check with
  `python -c "import torch; print(torch.__version__, torch.version.cuda)"`.
  If it prints `+cpu` or `None`, reinstall with the `--index-url` line from
  step 2.
- **`nvidia-smi` not found or fails on WSL2.** Update the NVIDIA driver on
  Windows, then run `wsl --shutdown` in PowerShell and open Ubuntu again.
- **`CUDA error: no kernel image is available for execution on the device`.**
  The PyTorch build does not support your (older) GPU. Try the CUDA 12.6
  build from step 2.
- **MPS is no faster than the CPU.** Small models can be limited by
  per-batch overhead. Time one epoch on each (most course scripts take
  `--device cpu` or `--device mps`) and use the faster one.
- **Out of GPU memory.** Close other programs that use the GPU, or lower
  the batch size.
