# Python virtual environments

A virtual environment ("venv") is a folder with its own Python and its own
packages. The course uses several, because some tools need package
versions that conflict with others. For example, ExecuTorch v1.2.0 needs
PyTorch 2.11, and SCALE-Sim needs NumPy older than 2.4.

## The course's environments

| Part | Folder | For |
|---|---|---|
| 1A | `~/venvs/notebooks` | local Jupyter (not needed with Colab) |
| 1B | `~/renode_portable/renode-venv` | `renode-test` (Robot Framework) |
| 1C | `~/executorch/et-env` | ExecuTorch: exporting models, firmware builds, pyserial |
| 1D | `~/venvs/serial` | pyserial, only if you do not have part 1C |
| 2A | `~/venvs/torch-gpu` | training on a GPU |
| 3A | `~/venvs/scalesim` | SCALE-Sim |
| 3B | `~/venvs/torch-cpu` | PyTorch (CPU) training without ExecuTorch |

Each part's document creates its environment. The folder names matter:
course scripts and `check_setup.py` look for them there.

## Use an environment

Activate it in each new terminal:

```bash
source ~/executorch/et-env/bin/activate
```

The prompt now starts with `(et-env)`. `python` and `pip` now mean the
environment's. Check with:

```bash
which python      # a path inside the environment
```

To leave it:

```bash
deactivate
```

You can run a program from an environment without activating it:

```bash
~/venvs/scalesim/bin/python my_script.py
```

## Create one

Always with Python 3.12, the course's version:

```bash
python3.12 -m venv ~/venvs/<name>
source ~/venvs/<name>/bin/activate
python -m pip install pip==26.3
```

Install packages with exact versions (`==`). The versions are in
[pins.env](../pins.env).

On Ubuntu, if `python3.12 -m venv` fails with "ensurepip is not
available", install the venv module: `sudo apt install python3.12-venv`.

## Install from a project's requirements file

Some projects list their packages in `requirements.txt`. With the right
environment active:

```bash
pip install -r requirements.txt
```

## Rules that save trouble

- **Never `pip install` into the system Python.** Ubuntu 24.04 refuses
  (`externally-managed-environment`). Activate an environment first.
- **Do not change PyTorch in the ExecuTorch environment** (part 1C).
  ExecuTorch is built against its PyTorch version. A different one breaks
  exporting. Use part 2A or 3B for other PyTorch versions.
- **Do not upgrade NumPy in the SCALE-Sim environment** (part 3A).
- **One terminal, one environment.** If two terminals need two
  environments (for example training in 2A and exporting in 1C), activate
  one in each.
- **To start over, delete the folder** (`rm -rf ~/venvs/<name>`) and
  create it again. Nothing else on the system changes.

## Editors and notebooks

- **VS Code:** open the command palette, run **Python: Select
  Interpreter**, and choose the environment's `bin/python`.
- **Jupyter:** start `jupyter lab` from the activated environment. Inside
  a notebook, `import sys; print(sys.executable)` shows which Python runs
  it.

## Troubleshooting

- **`ModuleNotFoundError` for a package you installed.** A different
  Python runs the program. Run `which python` and `pip --version`: both
  should point into the same environment.
- **`pip install` says a version does not exist.** The environment may
  use a Python other than 3.12. Check `python --version`.
- **The prompt shows `(et-env)` but `python` is the system one.** Run
  `hash -r`, or open a new terminal and activate again.
