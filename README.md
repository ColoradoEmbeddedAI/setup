# Embedded AI course setup

Requires setup: nothing. This repo is setup v2.

Install instructions for the Embedded AI course tools: ARM GCC, CMake,
Renode, ExecuTorch, PyTorch, SCALE-Sim, and the STM32F4 Discovery board.
The in-person course and the online specialization use the same
instructions.

The setup is split into parts. Each sample repo says which parts it needs
in the first line of its README, for example:

> Requires setup 1B, 1C (1D) (setup v2)

A part in parentheses is needed only if you use the board. Each lab lists
the parts it needs in its README's "Before you start" section.

## Supported systems

| System | Notes |
|---|---|
| Ubuntu 24.04 | Native install |
| Ubuntu 24.04 on WSL2 (Windows 10 or 11) | Install with `wsl --install -d Ubuntu-24.04 --name Ubuntu-24.04-embedded-ai` in an administrator PowerShell, then restart. `--name` gives the course its own Ubuntu, separate from any you already have; if WSL rejects it, run `wsl --update` first. Open it with `wsl -d Ubuntu-24.04-embedded-ai`. Work inside the Ubuntu home directory (`~`), not under `/mnt/c`: builds there are much slower. |
| macOS 13 or newer, Apple Silicon (any M-series chip, or the A-series chip in recent MacBooks) | Intel Macs are not supported: PyTorch no longer ships Intel macOS builds, and Renode has no Intel macOS build of the pinned version. Intel Mac users can use Google Colab for part 1A and a Linux machine or VM for the rest. |

Other Linux versions may work but are not supported. Ubuntu 24.04's
Python 3.12 is the course's Python version.

The board (part 1D) is optional. Everything else runs on the Renode
simulator. USB passthrough to WSL2 matters only for the board.

## Parts

| Part | Title | Installs |
|---|---|---|
| [1A](parts/1A-python-notebooks.md) | Python notebooks | Google Colab, which the notebooks are designed for, or local Jupyter |
| [1B](parts/1B-arm-toolchain-and-renode.md) | ARM toolchain and Renode | ARM GCC, CMake, Ninja, Renode simulator and its test tools |
| [1C](parts/1C-executorch.md) | ExecuTorch | Python 3.12 virtual environment, pinned ExecuTorch build for the host and the Cortex-M4 |
| [1D](parts/1D-stm32f4-discovery-board.md) | STM32F4 Discovery board (if using board) | OpenOCD, flashing, WSL2 USB passthrough, serial terminal, pyserial |
| [2A](parts/2A-gpu-training.md) | GPU training | PyTorch with CUDA (NVIDIA) or MPS (Apple Silicon) |
| [3A](parts/3A-scale-sim.md) | SCALE-Sim | SCALE-Sim 3.0.0 and NumPy in a Python 3.12 virtual environment |
| [3B](parts/3B-pytorch-cpu.md) | PyTorch (CPU) | CPU-only PyTorch and NumPy in a Python 3.12 virtual environment |

Some parts build on others:

- 1C needs 1B.
- 1D needs 1B to build what you flash.

Install only the parts your repos list. You can add parts later.

## How to use this repo

1. Clone it at the version your course uses. Your course page or lab
   instructions name the version.

   ```bash
   cd ~
   git clone --branch v2 https://github.com/ColoradoEmbeddedAI/setup.git
   ```

2. Open the document for each part you need (the links in the table above)
   and follow its steps in order.

3. Check each part when you finish it:

   ```bash
   cd ~/setup
   python3 check_setup.py --part 1B
   ```

   It prints `PASS`, `WARN` or `FAIL` for each item. A `FAIL` line comes
   with the fix. A `WARN` means a version differs from the pin but is known
   to work.

   You can check several parts at once (`--part 1B 1C 1D`), and list them
   all with `--list`.

## Versions

Every tool version is pinned in [pins.env](pins.env). The part documents
and `check_setup.py` read the same values, and so do the graders. If a
document and `pins.env` ever disagree, `pins.env` is right.

[VERSIONS.md](VERSIONS.md) lists the course versions (`v1`, `v2`, ...). This
repo is tagged with the same version as the labs. Use the setup version
your labs name.

## How-tos

Things several labs use. Labs link to these.

- [Python virtual environments](howtos/python-venv.md)
- [Build only the ExecuTorch kernels a model needs](howtos/executorch-selective-build.md)
- [Run firmware and tests in Renode](howtos/renode.md)

## What is in this repo

| Path | Contents |
|---|---|
| `parts/` | one document per setup part |
| `howtos/` | tasks several labs share |
| `files/` | files the parts copy or run (Cortex-M4 CMake toolchain file, ExecuTorch smoke test) |
| `pins.env` | every pinned version |
| `check_setup.py` | checks installed versions against `pins.env` (Python standard library only) |

## Removing the course tools

After the course, most of the setup comes off by deleting four folders in
your home directory. The rest is a few system-wide packages and settings,
which you can remove or keep.

### 1. Delete the course folders

| Folder | Part | What is in it |
|---|---|---|
| `~/setup` | all | this repo |
| `~/renode_portable` | 1B | Renode (on macOS, `Renode.app` is in this folder) and the `renode-venv` for `renode-test` |
| `~/executorch` | 1C | ExecuTorch's source, its builds (the shared ones and each lab's), the `et-env` environment with PyTorch, tosa-tools and CMSIS-NN. Several GB |
| `~/venvs` | 1A, 1D, 2A, 3A, 3B | one environment per part: `notebooks`, `serial`, `torch-gpu`, `scalesim`, `torch-cpu` |
| your lab and sample folders | | wherever you cloned or unzipped them; their `build/` folders are inside them |

```bash
rm -rf ~/setup ~/renode_portable ~/executorch ~/venvs
```

### 2. Clean up your home folder

- **Shell startup file.** Part 1B added a line that puts Renode on your
  `PATH`: in `~/.bashrc` on Ubuntu, in `~/.zshrc` on macOS. On macOS it
  also added one for the ARM toolchain. Delete those lines.
- **pip's download cache.** pip keeps a copy of every package it
  downloaded, including several PyTorch builds, which can take several GB:

  ```bash
  rm -rf ~/.cache/pip            # macOS: rm -rf ~/Library/Caches/pip
  ```

### 3. System-wide packages and settings (optional)

These are shared with the rest of your system, and other programs may use
some of them (Git, curl, Python, the compilers). Remove only what you know
you don't need.

**Ubuntu (native or WSL2)**

| What | Part | Remove with |
|---|---|---|
| ARM toolchain and debugger: `gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib gdb-multiarch` | 1B | `sudo apt remove` and the package names |
| Build tools: `build-essential git curl unzip cmake ninja-build xxd` | 1B | `sudo apt remove` and the package names |
| Python 3.12 and its venv module: `python3.12 python3.12-venv` | 1A, 1B, 2A, 3A, 3B | usually keep: Ubuntu 24.04 itself uses Python 3.12 |
| Python 3.12 headers: `python3.12-dev` | 1B | `sudo apt remove python3.12-dev` |
| Board tools: `openocd picocom usbutils` (openocd's udev rules go with it) | 1D | `sudo apt remove openocd picocom usbutils` |
| Your user in the `dialout` group (serial ports) | 1D | `sudo gpasswd -d $USER dialout` |

Then `sudo apt autoremove` removes the packages they pulled in.

**macOS**

| What | Part | Remove with |
|---|---|---|
| ARM toolchain in `/Applications/ArmGNUToolchain/13.2.Rel1` | 1B | `sudo rm -rf /Applications/ArmGNUToolchain` (or `brew uninstall --cask gcc-arm-embedded` if you used Homebrew's) |
| Homebrew packages: `cmake ninja python@3.12` | 1A, 1B, 2A, 3A, 3B | `brew uninstall` and the package names |
| Homebrew packages: `open-ocd picocom` | 1D | `brew uninstall open-ocd picocom` |
| A USB-serial adapter driver, if you installed one | 1D | the vendor's uninstaller |
| Homebrew itself, and the Xcode command-line tools | 1B | usually keep; other software relies on them |

**Windows (WSL2)**

| What | Part | Remove with |
|---|---|---|
| The Ubuntu-24.04-embedded-ai distribution | Supported systems | `wsl --unregister Ubuntu-24.04-embedded-ai` in PowerShell. This deletes the whole Ubuntu and everything in it, including steps 1 to 3 above |
| USB devices shared with WSL2 | 1D | `usbipd unbind --all` in an administrator PowerShell |
| usbipd-win | 1D | Settings, Apps, then uninstall "usbipd-win" |
| The NVIDIA driver | 2A | not course-specific; keep it unless you installed it only for the course |

Google Colab (part 1A) installs nothing on your computer.

## Getting help

Run `python3 check_setup.py --part <part>` and include its output when you
ask for help. It shows what is installed and what is not.

## License

MIT. See [LICENSE](LICENSE).
