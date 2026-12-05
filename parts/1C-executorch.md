# 1C ExecuTorch

Installs: a Python 3.12 virtual environment with CPU-only PyTorch and
ExecuTorch built from source at the pinned version, the ExecuTorch runtime
built for the host (Linux or macOS) and for the Cortex-M4, and the pieces
of ExecuTorch's Cortex-M backend (TOSA serialization package, CMSIS-NN
source).

Needs part 1B first.

Versions are in [pins.env](../pins.env): `EXECUTORCH_*`, `PIP_1C_TORCH`,
`CMSIS_NN_VERSION`, `TOSA_TOOLS_VERSION`, `ET_BASE_OPS`.

| Item | Pinned version |
|---|---|
| ExecuTorch | v1.2.0 (commit `0b0e2c5cdd67`) |
| PyTorch | 2.11.0 (CPU) |
| Python | 3.12 |
| CMSIS-NN | v7.0.0 |
| tosa-tools | v2025.11.2 |

Plan for about an hour, most of it waiting for builds, and about 6 GB of
disk space.

Everything goes in `~/executorch`. Course projects look for it there:

```
~/executorch/
├── executorch/              ExecuTorch source (git clone)
├── et-env/                  Python virtual environment
├── executorch-build/
│   ├── host/                runtime built for your computer
│   └── cortex-m4/           runtime built for the STM32F407
├── tosa-tools/              source of the TOSA serialization package
└── CMSIS-NN/                CMSIS-NN source
```

On macOS, replace `-j$(nproc)` in the build commands with
`-j$(sysctl -n hw.logicalcpu)`.

## Steps

### 1. Before you start

1. Finish part 1B and check it:

   ```bash
   cd ~/setup
   python3 check_setup.py --part 1B
   ```

2. Make sure `python3.12` runs:

   ```bash
   python3.12 --version     # Python 3.12.x
   ```

   ExecuTorch v1.2.0 does not support Python 3.13 or newer. Ubuntu 24.04's
   Python is 3.12. On macOS, Homebrew's `python3` may be newer, so this part
   always says `python3.12`.

### 2. Clone ExecuTorch

```bash
mkdir -p ~/executorch
cd ~/executorch
git clone --branch v1.2.0 https://github.com/pytorch/executorch.git executorch
cd executorch
git submodule sync
git submodule update --init --recursive
git rev-parse --short=12 HEAD     # 0b0e2c5cdd67
```

Git prints a "detached HEAD" note. That is expected for a tag.

Missing submodules cause CMake errors later, such as "does not contain a
CMakeLists.txt file". If you see one, rerun the last two `git submodule`
commands.

### 3. Create the virtual environment

```bash
cd ~/executorch
python3.12 -m venv et-env
source et-env/bin/activate
python -m pip install pip==26.3
python --version     # Python 3.12.x
```

The prompt now starts with `(et-env)`.

Activate this environment in every new terminal before you run CMake or
Python for a project that uses ExecuTorch:

```bash
source ~/executorch/et-env/bin/activate
```

CMake runs Python during the configure step to generate code. With the
system Python instead of this one, it fails with
`ModuleNotFoundError: No module named 'executorch'`.

### 4. Install PyTorch (CPU)

**Ubuntu 24.04 or WSL2**

```bash
pip install torch==2.11.0+cpu torchaudio==2.11.0+cpu \
    --index-url https://download.pytorch.org/whl/cpu
```

Use the CPU build even if you have an NVIDIA GPU. A CUDA build makes the
ExecuTorch CMake configure fail on machines without CUDA. For GPU training,
use part 2A, a separate environment.

**macOS**

```bash
pip install torch==2.11.0 torchaudio==2.11.0
```

### 5. Build and install the ExecuTorch Python package

**macOS only: patch `flatcc` first.** With recent Xcode (Apple Clang 17),
the `flatcc` library bundled with ExecuTorch v1.2.0 fails to build with
`-Werror` errors such as `implicit conversion loses integer precision` or
`initializer-string for character array is too long`. Edit
`~/executorch/executorch/third-party/CMakeLists.txt` in two places:

```cmake
# 1. In ExternalProject_Add(flatcc_ep ...), add one line to CMAKE_ARGS:
  CMAKE_ARGS -DFLATCC_RTONLY=OFF
             -DFLATCC_TEST=OFF
             -DFLATCC_ALLOW_WERROR=OFF          # <-- add this
             ...

# 2. Next to the other set(FLATCC_* ... CACHE BOOL "") lines, just before
#    add_subdirectory(flatcc), add:
set(FLATCC_ALLOW_WERROR OFF CACHE BOOL "")      # <-- add this
```

`git submodule update` does not undo this edit (the file is in the main
repo), but `git checkout .` or `git stash` does.

**Both systems:**

```bash
cd ~/executorch/executorch
source ~/executorch/et-env/bin/activate
./install_executorch.sh --minimal
hash -r
```

Do not leave out `--minimal`. Without it, the script also installs the
requirements of ExecuTorch's examples, which upgrade PyTorch to the newest
version. The build then no longer matches PyTorch, and importing
ExecuTorch fails with `undefined symbol: _ZN3c104impl3cow...`.

This takes 10 to 30 minutes. It installs ExecuTorch's Python
dependencies, including its own CMake (3.31) inside the environment.
`hash -r` makes the shell use that CMake while the environment is active.
That is expected: ExecuTorch needs CMake older than 4.0.

A message like `ERROR: pip's dependency resolver does not currently take
into account all the packages that are installed` is harmless.

Check the result:

```bash
pip show executorch | grep Version      # Version: 1.2.0a0+0b0e2c5
python -c "from executorch.extension.pybindings import portable_lib; print('ok')"
```

### 6. Build the ExecuTorch runtime for the host

The host runtime lets you run a model on your computer, to test it before
it goes on the board or into Renode.

The op list (`ET_BASE_OPS` in `pins.env`) is the course's base list of
operators. A project that needs other operators builds its own kernels
library; see
[Build only the ExecuTorch kernels a model needs](../howtos/executorch-selective-build.md).

```bash
source ~/executorch/et-env/bin/activate
OPS="aten::addmm.out,aten::convolution.out,aten::max_pool2d_with_indices.out,\
aten::mean.out,aten::permute_copy.out,aten::relu.out,\
aten::_native_batch_norm_legit_no_training.out,aten::batch_norm.out,\
aten::adaptive_avg_pool2d.out,aten::view_copy.out,\
dim_order_ops::_clone_dim_order.out,dim_order_ops::_to_dim_order_copy.out,\
aten::mul.out,aten::add.out"

cmake -S ~/executorch/executorch -B ~/executorch/executorch-build/host \
  -DCMAKE_BUILD_TYPE=Debug \
  -DEXECUTORCH_BUILD_EXECUTOR_RUNNER=OFF \
  -DEXECUTORCH_BUILD_EXTENSION_DATA_LOADER=ON \
  -DEXECUTORCH_BUILD_EXTENSION_TENSOR=ON \
  -DEXECUTORCH_BUILD_PORTABLE_OPS=ON \
  -DEXECUTORCH_BUILD_XNNPACK=OFF \
  -DEXECUTORCH_BUILD_KERNELS_OPTIMIZED=OFF \
  -DEXECUTORCH_BUILD_KERNELS_QUANTIZED=OFF \
  -DEXECUTORCH_SELECT_OPS_LIST="$OPS"
cmake --build ~/executorch/executorch-build/host -j$(nproc)
```

The first command (configure) takes under a minute. The second (build)
takes 15 to 30 minutes the first time.

A warning that "Manually-specified variables were not used by the project"
is harmless.

### 7. Build the ExecuTorch runtime for the Cortex-M4

1. Install the Cortex-M4 toolchain file. ExecuTorch v1.2.0 does not ship
   one. This repo has it in `files/`:

   ```bash
   mkdir -p ~/executorch/executorch/cmake/toolchains
   cp ~/setup/files/arm-none-eabi.cmake ~/executorch/executorch/cmake/toolchains/
   ```

   It sets the flags every course firmware uses: `-mcpu=cortex-m4 -mthumb
   -mfpu=fpv4-sp-d16 -mfloat-abi=hard`. Do not change them: libraries built
   with different flags do not link together correctly.

2. Configure and build. Use the same `OPS` as in step 6 (set it again if
   this is a new terminal):

   ```bash
   source ~/executorch/et-env/bin/activate
   cmake -S ~/executorch/executorch -B ~/executorch/executorch-build/cortex-m4 \
     -DCMAKE_TOOLCHAIN_FILE=$HOME/executorch/executorch/cmake/toolchains/arm-none-eabi.cmake \
     -DCMAKE_BUILD_TYPE=MinSizeRel \
     -DEXECUTORCH_BUILD_EXECUTOR_RUNNER=OFF \
     -DEXECUTORCH_BUILD_HOST_TARGETS=OFF \
     -DEXECUTORCH_BUILD_EXTENSION_DATA_LOADER=ON \
     -DEXECUTORCH_BUILD_PORTABLE_OPS=ON \
     -DEXECUTORCH_SELECT_OPS_LIST="$OPS" \
     -DMAX_KERNEL_NUM=128 \
     -DEXECUTORCH_BUILD_XNNPACK=OFF \
     -DEXECUTORCH_XNNPACK_ENABLE_KLEIDI=OFF \
     -DEXECUTORCH_XNNPACK_SHARED_WORKSPACE=OFF \
     -DEXECUTORCH_BUILD_PTHREADPOOL=OFF \
     -DEXECUTORCH_BUILD_CPUINFO=OFF \
     -DPTHREADPOOL_ALLOW_DEPRECATED_API=OFF \
     -DEXECUTORCH_BUILD_KERNELS_OPTIMIZED=OFF \
     -DEXECUTORCH_BUILD_KERNELS_QUANTIZED=OFF \
     -DEXECUTORCH_BUILD_EXTENSION_MODULE=OFF \
     -DEXECUTORCH_BUILD_EXTENSION_THREADPOOL=OFF \
     -DEXECUTORCH_BUILD_EXTENSION_RUNNER_UTIL=OFF
   cmake --build ~/executorch/executorch-build/cortex-m4 -j$(nproc)
   cmake --build ~/executorch/executorch-build/cortex-m4 \
     --target executorch_selected_kernels -j$(nproc)
   ```

   Use `$HOME`, not `~`, inside `-D` options: CMake does not expand `~`.

   Why so many `OFF` options: XNNPACK, pthreadpool and cpuinfo need
   threads, which a bare-metal Cortex-M4 does not have. They are on by
   default. `MAX_KERNEL_NUM=128` shrinks ExecuTorch's kernel table so it
   fits in the STM32's RAM. Use it only for Cortex-M builds, never for the
   host build.

3. Check that nothing thread-related is on:

   ```bash
   grep -i "xnnpack\|pthreadpool\|cpuinfo\|kleidi" \
     ~/executorch/executorch-build/cortex-m4/CMakeCache.txt | grep "=ON"
   ```

   This should print nothing.

### 8. Install the TOSA serialization package

ExecuTorch's Cortex-M quantizer (int8 models with CMSIS-NN kernels) imports
`tosa_serializer`. It is not on PyPI, so build it from Arm's `tosa-tools`:

```bash
source ~/executorch/et-env/bin/activate
cd ~/executorch
git clone https://git.gitlab.arm.com/tosa/tosa-tools.git
cd tosa-tools
git checkout v2025.11.2
echo "scikit-build-core==0.11.6" > /tmp/skb-constraint.txt
CMAKE_POLICY_VERSION_MINIMUM=3.5 BUILD_PYBIND=1 \
    pip install --build-constraint /tmp/skb-constraint.txt --no-dependencies ./serialization
python -c "from executorch.backends.cortex_m.quantizer.quantizer import CortexMQuantizer; print('ok')"
```

The build constraint is needed because newer `scikit-build-core` versions
reject this package's `pyproject.toml` ("Use build.verbose instead of
cmake.verbose"). `--build-constraint` needs pip 25.3 or newer, which step 3
installs. With an older pip, use `PIP_CONSTRAINT=/tmp/skb-constraint.txt`
in front of the `pip install` command instead.

### 9. Get the CMSIS-NN source

CMSIS-NN v7.0.0 is the version ExecuTorch v1.2.0's Cortex-M backend uses.
Projects that use CMSIS-NN kernels compile it from this folder.

```bash
cd ~/executorch
git clone --depth 1 --branch v7.0.0 https://github.com/ARM-software/CMSIS-NN.git
```

Building ExecuTorch with the Cortex-M backend is a separate build tree with
its own op list. It is in
[Build only the ExecuTorch kernels a model needs](../howtos/executorch-selective-build.md#cortex-m-backend-cmsis-nn).

### 10. Check it works

1. Run the setup check:

   ```bash
   cd ~/setup
   python3 check_setup.py --part 1B 1C
   ```

   Every line should say `PASS`.

2. Export and run a tiny model on the host. This makes a model that
   computes `x * 2 + 1` and runs it with ExecuTorch's Python runtime:

   ```bash
   source ~/executorch/et-env/bin/activate
   cd /tmp
   python ~/setup/files/et_smoke_test.py
   ```

   The last line should be `ExecuTorch smoke test PASSED`.

## Troubleshooting

- **`ModuleNotFoundError: No module named 'executorch'` during a CMake
  configure.** The environment is not active. Run
  `source ~/executorch/et-env/bin/activate`, delete the build folder, and
  configure again.
- **`... does not contain a CMakeLists.txt file` (flatbuffers, gflags,
  json, ...).** Submodules are missing. In `~/executorch/executorch`, run
  `git submodule sync && git submodule update --init --recursive`.
- **`Could not find toolchain file: ~/executorch/...`.** CMake does not
  expand `~`. Use `$HOME/executorch/...`.
- **Errors about `pthread_t`, `pthread_once_t` or `pthread_mutex_t` in the
  Cortex-M4 build.** A thread-related option is on. Run the check in step
  7.3, delete `~/executorch/executorch-build/cortex-m4`, and configure again
  with all the options shown.
- **The firmware hangs or aborts before `main` on the host build.**
  `MAX_KERNEL_NUM` was set on the host build. Delete
  `~/executorch/executorch-build/host` and redo step 6 without it.
- **`pip show executorch` shows 1.4.x or another version, not
  1.2.0a0+0b0e2c5.** A PyPI wheel replaced the source build. Rerun
  `./install_executorch.sh --minimal` in `~/executorch/executorch`.
- **`ImportError: ... undefined symbol: _ZN3c10...` when importing
  ExecuTorch.** PyTorch is not 2.11.0. Check with `pip show torch`. Redo
  step 4, then step 5 with `--minimal`.
- **CUDA errors from CMake (`Caffe2`, `CUDA_TOOLKIT_ROOT_DIR`).** A CUDA
  build of PyTorch is in the environment. Redo step 4 with the CPU index
  URL, then step 5.
- **macOS: `flatcc` errors with `-Werror`.** Do the patch at the top of
  step 5, then rerun `./install_executorch.sh --minimal`.
- **`No module named 'tosa_serializer'`.** Step 8 is missing.
- **Step 8 fails with `Use build.verbose instead of cmake.verbose`.** The
  build constraint was not applied. Check `pip --version` (26.3 from step
  3) and that the command has `--build-constraint`.
- **CMake 4.x errors while building ExecuTorch.** The system CMake is
  being used instead of the environment's. Activate the environment and
  run `hash -r`; `which cmake` should print a path inside `et-env`.
- **Do not edit `operator_registry.cpp` to change the kernel table size.**
  That file is shared by every build tree. Use `-DMAX_KERNEL_NUM` on the
  configure command of the tree that needs it.
