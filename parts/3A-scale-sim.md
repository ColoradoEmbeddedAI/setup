# 3A SCALE-Sim

Installs: SCALE-Sim 3.0.0, a simulator for systolic-array accelerators,
with NumPy 2.3.5, in its own Python 3.12 virtual environment.

Versions are in [pins.env](../pins.env): `PIP_3A`.

| Item | Pinned version |
|---|---|
| Python | 3.12 |
| scalesim | 3.0.0 |
| NumPy | 2.3.5 |

SCALE-Sim 3.0.0 fails with NumPy 2.4 or newer ("only 0-dimensional arrays
can be converted to Python scalars"). Keep it in its own environment so no
other package upgrades NumPy.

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

### 2. Create the environment and install SCALE-Sim

```bash
python3.12 -m venv ~/venvs/scalesim
source ~/venvs/scalesim/bin/activate
python -m pip install pip==26.3
pip install scalesim==3.0.0 numpy==2.3.5
```

Activate it in each new terminal where you use SCALE-Sim:

```bash
source ~/venvs/scalesim/bin/activate
```

### 3. Check it works

1. Run the setup check:

   ```bash
   cd ~/setup
   python3 check_setup.py --part 3A
   ```

   Every line should say `PASS`.

2. Import SCALE-Sim:

   ```bash
   source ~/venvs/scalesim/bin/activate
   python -c "from scalesim.scale_sim import scalesim; print('ok')"
   ```

## Troubleshooting

- **`only 0-dimensional arrays can be converted to Python scalars`.**
  NumPy is 2.4 or newer. Run `pip install numpy==2.3.5` in this
  environment.
- **`No matching distribution found for numpy==2.3.5`.** The environment
  uses a Python other than 3.12 (NumPy 2.3.5 does not support 3.10, for
  example). Delete `~/venvs/scalesim` and redo step 2 with `python3.12`.
- **A project has its own `requirements.txt`.** It lists the same
  versions. Installing it into this environment is fine.
