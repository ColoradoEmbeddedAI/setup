# 1A Python notebooks

Installs: nothing, if you use Google Colab (section A). Local Jupyter with
PyTorch (CPU), NumPy, Matplotlib and SciPy, if you prefer to work offline
(section B).

The course notebooks are designed for Google Colab. Use Colab unless you
have a reason not to.

## A. Google Colab (recommended)

1. Sign in to <https://colab.research.google.com> with a Google account.

2. Open a notebook:
   - From GitHub: **File > Open notebook > GitHub**, paste the repo URL, and
     pick the notebook.
   - From your computer: **File > Upload notebook**.

3. If the notebook trains a model, turn on a GPU: **Runtime > Change runtime
   type > T4 GPU**. The free tier has daily limits.

4. Check it works. Run this in a new cell:

   ```python
   import torch, numpy
   print(torch.__version__, numpy.__version__, torch.cuda.is_available())
   ```

   Colab picks its own package versions. The notebooks work with them. If a
   notebook needs a specific version, its first cell installs it.

5. Save your work. Colab files disappear when the session ends unless you
   save them: **File > Save a copy in Drive**, or download the files you
   created (**Files** pane on the left).

## B. Local Jupyter (alternative)

Versions are in [pins.env](../pins.env) (`PIP_1A_TORCH`, `PIP_1A`).

### Ubuntu 24.04 or WSL2

1. Install Python's venv module:

   ```bash
   sudo apt update
   sudo apt install -y python3.12 python3.12-venv
   ```

2. Create the virtual environment:

   ```bash
   python3.12 -m venv ~/venvs/notebooks
   source ~/venvs/notebooks/bin/activate
   python -m pip install pip==26.3
   ```

3. Install CPU-only PyTorch, then the rest:

   ```bash
   pip install torch==2.15.0+cpu torchvision==0.29.2+cpu \
       --index-url https://download.pytorch.org/whl/cpu
   pip install jupyterlab==4.6.7 numpy==2.5.5 matplotlib==3.11.2 scipy==1.18.1
   ```

   The CPU index keeps the download small. The default PyPI build of
   PyTorch for Linux bundles CUDA and is several GB.

4. Start Jupyter:

   ```bash
   source ~/venvs/notebooks/bin/activate
   cd <folder with the notebooks>
   jupyter lab
   ```

   On WSL2, open the `http://localhost:8888/lab?token=...` link it prints in
   a Windows browser.

### macOS (Apple Silicon)

1. Install Python 3.12 with [Homebrew](https://brew.sh):

   ```bash
   brew install python@3.12
   ```

2. Create the virtual environment:

   ```bash
   python3.12 -m venv ~/venvs/notebooks
   source ~/venvs/notebooks/bin/activate
   python -m pip install pip==26.3
   ```

3. Install the packages. macOS PyTorch wheels have no `+cpu` label:

   ```bash
   pip install torch==2.15.0 torchvision==0.29.2
   pip install jupyterlab==4.6.7 numpy==2.5.5 matplotlib==3.11.2 scipy==1.18.1
   ```

4. Start Jupyter:

   ```bash
   source ~/venvs/notebooks/bin/activate
   cd <folder with the notebooks>
   jupyter lab
   ```

### Check it works

```bash
cd ~/setup
python3 check_setup.py --part 1A
```

Every line should say `PASS`.

## Notebooks that use ExecuTorch

A notebook that imports `executorch` needs the part 1C environment, not
this one. Run it in Colab (the notebook has a cell that installs ExecuTorch), or install
Jupyter into the 1C environment:

```bash
source ~/executorch/et-env/bin/activate
pip install jupyterlab==4.6.7
jupyter lab
```

## Troubleshooting

- **`ModuleNotFoundError` in a notebook, but the package is installed.**
  Jupyter runs a different Python. Start `jupyter lab` from the activated
  venv, and check in a cell: `import sys; print(sys.executable)` should
  print a path inside `~/venvs/notebooks`.
- **`jupyter lab` opens no browser on WSL2.** Copy the
  `http://localhost:8888/...` link from the terminal into a Windows
  browser.
- **`No matching distribution found for torch==2.15.0+cpu` on macOS.**
  Drop `+cpu` (step 3 for macOS).
- **Colab says the GPU is not available.** You have used up the free GPU
  time for the day. Run on the CPU (slower), or try later.
