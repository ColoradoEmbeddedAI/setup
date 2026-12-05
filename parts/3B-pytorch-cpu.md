# 3B PyTorch (CPU)

Installs: CPU-only PyTorch 2.15.0 and NumPy 2.5.5 in their own Python 3.12
virtual environment. For training and fine-tuning small models on the CPU,
without ExecuTorch.

Versions are in [pins.env](../pins.env): `PIP_3B_TORCH`, `PIP_3B`.

| Item | Pinned version |
|---|---|
| Python | 3.12 |
| PyTorch | 2.15.0 (CPU) |
| NumPy | 2.5.5 |

This is a separate environment from part 1C, which has an older PyTorch
that ExecuTorch v1.2.0 needs. Do not install this PyTorch version into the
1C environment.

## Steps

### 1. Install Python 3.12

**Ubuntu 24.04 or WSL2**

```bash
sudo apt update
sudo apt install -y python3.12 python3.12-venv
```

**macOS**

```bash
brew install python@3.12
```

### 2. Create the environment

```bash
python3.12 -m venv ~/venvs/torch-cpu
source ~/venvs/torch-cpu/bin/activate
python -m pip install pip==26.3
```

### 3. Install PyTorch (CPU) and NumPy

**Ubuntu 24.04 or WSL2**

```bash
pip install torch==2.15.0+cpu --index-url https://download.pytorch.org/whl/cpu
pip install numpy==2.5.5
```

The CPU index matters: PyTorch from PyPI on Linux bundles CUDA and is
several GB.

**macOS**

```bash
pip install torch==2.15.0 numpy==2.5.5
```

macOS PyTorch wheels have no `+cpu` label.

Activate the environment in each new terminal where you use it:

```bash
source ~/venvs/torch-cpu/bin/activate
```

### 4. Check it works

1. Run the setup check:

   ```bash
   cd ~/setup
   python3 check_setup.py --part 3B
   ```

   Every line should say `PASS`.

2. Train a tiny model for a few steps:

   ```bash
   source ~/venvs/torch-cpu/bin/activate
   python - <<'EOF'
   import torch
   torch.manual_seed(0)
   x = torch.randn(256, 4); y = x.sum(dim=1, keepdim=True)
   model = torch.nn.Linear(4, 1)
   opt = torch.optim.SGD(model.parameters(), lr=0.1)
   for step in range(200):
       loss = torch.nn.functional.mse_loss(model(x), y)
       opt.zero_grad(); loss.backward(); opt.step()
   print(f"torch {torch.__version__}, threads {torch.get_num_threads()}, final loss {loss.item():.6f}")
   EOF
   ```

   The final loss should be close to 0.

## Training speed

PyTorch uses one thread per physical CPU core by default. For small models, fewer threads are
often faster, because the cores spend more time coordinating than
computing. Try 2 and 4:

```bash
python -c "import torch; torch.set_num_threads(2); print(torch.get_num_threads())"
```

Some course scripts take a `--threads` option for this. Otherwise, set
`OMP_NUM_THREADS=2` before the command.

## Troubleshooting

- **The download is several GB, or pip installs `nvidia-*` packages.**
  You installed from PyPI on Linux. Uninstall (`pip uninstall -y torch`)
  and redo step 3 with the `--index-url` line.
- **`No matching distribution found for torch==2.15.0+cpu` on macOS.**
  Drop `+cpu` (step 3 for macOS).
- **`No matching distribution found` on Linux.** The environment uses a
  Python other than 3.12, or the computer is not x86_64 or arm64. Check
  `python --version` inside the environment.
- **Training is slow and uses every core.** See "Training speed" above.
