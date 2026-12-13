# 1B ARM toolchain and Renode

Installs: the ARM GCC cross-compiler for Cortex-M (`arm-none-eabi-gcc`),
CMake, Ninja, `xxd`, and the Renode simulator with its test tools (Robot
Framework in a Python 3.12 virtual environment).

With this part you can build firmware for the STM32F407 and run it in
Renode, without a board.

Versions are in [pins.env](../pins.env): `ARM_GCC_*`, `CMAKE_*`,
`NINJA_*`, `RENODE_*`, `PIP_1B`.

| Tool | Pinned version |
|---|---|
| ARM GCC | 13.2.1 (Arm GNU Toolchain 13.2.Rel1) |
| CMake | 3.28.3 (3.24 or newer works) |
| Ninja | 1.11.1 |
| Renode | 1.16.1 |
| Robot Framework | 6.1 |

## Steps

### 1. Install the build tools

**Ubuntu 24.04 or WSL2**

```bash
sudo apt update
sudo apt install -y build-essential git curl unzip cmake ninja-build xxd \
    python3.12 python3.12-venv python3.12-dev
```

`python3.12-dev` provides the Python headers that step 5 needs: one of
Renode's test packages (`psutil`) has no ready-made wheel for Python 3.12
and is compiled during `pip install`. `unzip` is for the course's
downloaded starter files.

**macOS**

Install the Xcode command line tools (they provide `git`, `make`, `clang`
and `xxd`), then [Homebrew](https://brew.sh), then the tools:

```bash
xcode-select --install
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install cmake ninja python@3.12
```

Homebrew installs CMake 4.x. That works for the course's firmware builds.
`check_setup.py` reports it as a warning.

### 2. Install ARM GCC

**Ubuntu 24.04 or WSL2**

Ubuntu 24.04's package is the pinned version:

```bash
sudo apt install -y gcc-arm-none-eabi binutils-arm-none-eabi \
    libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib gdb-multiarch
arm-none-eabi-gcc --version     # arm-none-eabi-gcc (15:13.2.rel1-2) 13.2.1 20231009
```

**macOS**

1. Download the Arm GNU Toolchain 13.2.Rel1 installer for Apple Silicon:
   <https://developer.arm.com/-/media/Files/downloads/gnu/13.2.rel1/binrel/arm-gnu-toolchain-13.2.rel1-darwin-arm64-arm-none-eabi.pkg>
2. Open the `.pkg` and install it (this needs an administrator password).
   It installs into
   `/Applications/ArmGNUToolchain/13.2.Rel1/arm-none-eabi/`.
3. Put it on your `PATH`:

   ```bash
   echo 'export PATH="/Applications/ArmGNUToolchain/13.2.Rel1/arm-none-eabi/bin:$PATH"' >> ~/.zshrc
   exec zsh
   arm-none-eabi-gcc --version     # ... 13.2.1 20231009
   ```

The debugger is `arm-none-eabi-gdb` (in the same folder). Wherever course
material says `gdb-multiarch`, use `arm-none-eabi-gdb` on macOS.

Alternative: `brew install --cask gcc-arm-embedded` installs the newest
Arm toolchain (15.x). The course's firmware builds with it, and
`check_setup.py` reports it as a warning. If you see an unexplained fault
in Renode or a link error against prebuilt libraries, switch to 13.2.Rel1
first.

### 3. Install Renode

Renode goes in `~/renode_portable`. Course scripts look for it there.

**Ubuntu 24.04 or WSL2**

```bash
mkdir -p ~/renode_portable
cd /tmp
curl -LO https://github.com/renode/renode/releases/download/v1.16.1/renode-1.16.1.linux-portable-dotnet.tar.gz
tar xf renode-1.16.1.linux-portable-dotnet.tar.gz -C ~/renode_portable --strip-components=1
rm renode-1.16.1.linux-portable-dotnet.tar.gz
```

Use the `-dotnet` package, not the plain `linux-portable` one: the plain one
runs on Mono and is two to three times slower, which makes some course
simulations and tests take far longer than their documented times. The `-dotnet` package carries its own .NET runtime. Nothing else is needed
for the console (`--console`) workflows the course uses. Renode's own guide
lists GTK packages; you need those only for Renode's GUI window.

**macOS (Apple Silicon)**

```bash
mkdir -p ~/renode_portable
cd ~/renode_portable
curl -LO https://github.com/renode/renode/releases/download/v1.16.1/renode-1.16.1-dotnet.osx-arm64-portable.dmg
hdiutil attach renode-1.16.1-dotnet.osx-arm64-portable.dmg
cp -R /Volumes/Renode_1.16.1/Renode.app ~/renode_portable/
hdiutil detach /Volumes/Renode_1.16.1
chmod -R u+w ~/renode_portable/Renode.app
xattr -dr com.apple.quarantine ~/renode_portable/Renode.app
rm renode-1.16.1-dotnet.osx-arm64-portable.dmg
```

`hdiutil attach` prints the mount point. If it is not
`/Volumes/Renode_1.16.1`, use the path it prints. Without the `chmod`, the
`xattr` command fails with `Permission denied`.

### 4. Put Renode on your PATH

**Ubuntu 24.04 or WSL2**

```bash
echo 'export PATH="$HOME/renode_portable:$PATH"' >> ~/.bashrc
source ~/.bashrc
renode --version     # Renode v1.16.1.17033 ... runtime: .NET 8.0...
```

**macOS**

```bash
echo 'export PATH="$HOME/renode_portable/Renode.app/Contents/MacOS:$PATH"' >> ~/.zshrc
exec zsh
renode --version     # Renode v1.16.1...
```

### 5. Create the Renode test environment

`renode-test` runs Robot Framework tests. It needs a few Python packages,
which go in a virtual environment inside the Renode folder:

```bash
python3.12 -m venv ~/renode_portable/renode-venv
source ~/renode_portable/renode-venv/bin/activate
python -m pip install pip==26.3
pip install robotframework==6.1 robotframework-retryfailed==0.2.0 \
    psutil==5.9.3 PyYAML==6.0.4 telnetlib3==2.0.8
deactivate
```

These are the versions in Renode's own `tests/requirements.txt`, which the
graders use too.

Before you run `renode-test`, activate this environment, or put it on your
`PATH` for one command:

```bash
PATH="$HOME/renode_portable/renode-venv/bin:$PATH" renode-test <test>.robot
```

See [Run firmware and tests in Renode](../howtos/renode.md).

### 6. Check it works

1. Run the setup check:

   ```bash
   cd ~/setup
   python3 check_setup.py --part 1B
   ```

   Every line should say `PASS` (or `WARN` for a newer CMake or ARM GCC on
   macOS).

2. Build a test program. This compiles a one-line `main` for the
   Cortex-M4:

   ```bash
   cd /tmp
   echo 'int main(void){ for(;;){} }' > t.c
   arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard \
       -nostdlib -e main t.c -o t.elf && echo BUILD-OK
   rm -f t.c t.elf
   ```

3. Start Renode, then quit:

   ```bash
   renode --console --disable-xwt
   ```

   At the `(monitor)` prompt, type `quit`.

## Troubleshooting

- **`arm-none-eabi-gcc: command not found` on macOS.** The `PATH` line in
  step 2 is missing, or you have not opened a new terminal since. Run
  `exec zsh`.
- **macOS: "cannot be opened because the developer cannot be verified".**
  Gatekeeper blocked a downloaded binary. For Renode, rerun the `xattr`
  line in step 3. For the Homebrew toolchain cask:
  `xattr -dr com.apple.quarantine "$(brew --prefix)/Caskroom/gcc-arm-embedded"`.
- **`renode: command not found`.** Step 4 is missing, or the shell was not
  reloaded.
- **Step 5 fails with `fatal error: Python.h: No such file or directory`.**
  `python3.12-dev` from step 1 is missing. Install it and rerun step 5.
- **WSL2: `which arm-none-eabi-gcc` finds a Windows `.exe`, or a
  Windows tool runs instead of the Linux one.** WSL appends the Windows
  `PATH` to the Linux one, so Windows installs of the Arm toolchain or
  OpenOCD can show up. The Linux tools from steps 1–2 come first once
  installed; if `arm-none-eabi-gcc --version` doesn't print 13.2.1, rerun
  step 2.
- **`renode-test` fails with `ModuleNotFoundError: No module named 'robot'`.**
  The Renode test environment (step 5) is not active.
- **CMake errors after you changed toolchains.** Delete the project's
  `build/` folder and configure again. CMake caches the compiler path.
- **CMake says a newer version is required.** Ubuntu's CMake 3.28 is
  enough for the course. If you see this inside the ExecuTorch environment
  (part 1C), that environment has its own CMake; see part 1C.
- **WSL2: builds are slow.** Keep your work under `~` (the Linux file
  system), not under `/mnt/c`.
