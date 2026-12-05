# Build only the ExecuTorch kernels a model needs

Needs setup 1B and 1C.

ExecuTorch runs a model by calling one kernel per operator (`add`,
`convolution`, `relu`, ...). Building every portable kernel gives a library
of more than 10 MB, which does not fit in the STM32F407's 1 MB of flash.
A selective build compiles only the kernels your model uses, into
`libexecutorch_selected_kernels.a`.

The op list is fixed when CMake configures the build tree. A different
op list means a new configure, not just a rebuild.

## 1. Find the ops your model uses

Course export scripts print the op list. To get it yourself, from an
exported program:

```python
from executorch.exir import to_edge
import torch

edge = to_edge(torch.export.export(model, example_inputs))
names = sorted({getattr(n.target, "__name__", str(n.target))
                for n in edge.exported_program().graph.nodes if n.op == "call_function"})
print(names)
# ['aten.add.Tensor', 'aten.mul.Tensor', 'dim_order_ops._to_dim_order_copy.default']
```

Turn each name into its `.out` form, which is the name the kernels are
registered under:

| Printed | In the op list |
|---|---|
| `aten.add.Tensor` | `aten::add.out` |
| `aten.convolution.default` | `aten::convolution.out` |
| `dim_order_ops._to_dim_order_copy.default` | `dim_order_ops::_to_dim_order_copy.out` |

The rule: replace the first `.` with `::` and the last part with `out`.

Join them with commas, no spaces:

```bash
OPS="aten::add.out,aten::mul.out,dim_order_ops::_to_dim_order_copy.out"
```

## 2. Configure and build a separate tree

Build in a new folder under `~/executorch/executorch-build/`, named for
your project. That leaves the shared `host` and `cortex-m4` trees from part
1C untouched, so other projects keep working.

```bash
source ~/executorch/et-env/bin/activate
NAME=myproject       # any name
cmake -S ~/executorch/executorch -B ~/executorch/executorch-build/cortex-m4-$NAME \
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
cmake --build ~/executorch/executorch-build/cortex-m4-$NAME \
  --target executorch_selected_kernels -j$(nproc)
```

These are the same options as part 1C, step 7, with your op list. On
macOS, use `-j$(sysctl -n hw.logicalcpu)`.

The result is
`~/executorch/executorch-build/cortex-m4-$NAME/libexecutorch_selected_kernels.a`.
Your project's instructions say where it goes: some projects copy it into
the project, others point their CMake preset at the build tree.

The other libraries (`libexecutorch.a`, `libexecutorch_core.a`,
`libportable_kernels.a`, ...) do not depend on the op list. A project
that uses its own kernels library links those from the shared `cortex-m4`
tree.

## 3. Check which kernels went in

```bash
grep "Kernel(" ~/executorch/executorch-build/cortex-m4-$NAME/executorch_selected_kernels/RegisterCodegenUnboxedKernelsEverything.cpp
```

You should see one `Kernel(` line per op (an op can have more than one
variant). If an op is missing, check that you used its `.out` name.

## 4. Change the op list later

Reconfigure the same tree with the new list (the `cmake -S ... -B ...`
command with a new `OPS`), then rebuild. Configuring again is quick; only
the changed kernels recompile.

If anything looks stale, delete the tree (`rm -rf
~/executorch/executorch-build/cortex-m4-$NAME`) and configure from
scratch.

## The host build

A host tree builds two kernel libraries:
`libexecutorch_selected_kernels.a`, with only the ops in its list, and
`kernels/portable/libportable_ops_lib.a`, with every portable kernel.
Your project's instructions say which one it links:

- If it links the selected kernels library, build a host tree with your op
  list too (the host commands of part 1C, step 6, with your `OPS` and a
  `-B` folder named for your project), the same way as the Cortex-M4 tree.
- If it links `portable_ops_lib`, every op is available on the host, so a
  model that runs on the host may still miss a kernel on the board. Check
  the op list against the board build, not the host build.

Never pass `-DMAX_KERNEL_NUM=128` to a host build: with every kernel
registered, the table overflows and the program aborts before `main`.

## Cortex-M backend (CMSIS-NN)

int8 models quantized with ExecuTorch's Cortex-M quantizer use `cortex_m::`
operators, which run CMSIS-NN kernels. Their build tree needs the Cortex-M
backend turned on and the CMSIS-NN source from part 1C, step 9:

```bash
source ~/executorch/et-env/bin/activate
cd ~/executorch
cmake -S executorch -B executorch-build/cortex-m4-cmsis -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE=$HOME/executorch/executorch/cmake/toolchains/arm-none-eabi.cmake \
  -DCMAKE_BUILD_TYPE=MinSizeRel \
  -DEXECUTORCH_BUILD_CORTEX_M=ON \
  -DCMSIS_NN_LOCAL_PATH=$HOME/executorch/CMSIS-NN \
  -DEXECUTORCH_BUILD_PORTABLE_OPS=ON \
  -DEXECUTORCH_BUILD_EXTENSION_DATA_LOADER=ON \
  -DEXECUTORCH_BUILD_EXTENSION_EVALUE_UTIL=ON \
  -DEXECUTORCH_BUILD_EXTENSION_FLAT_TENSOR=ON \
  -DEXECUTORCH_ENABLE_LOGGING=OFF \
  -DEXECUTORCH_PAL_DEFAULT=posix \
  -DEXECUTORCH_BUILD_CPUINFO=OFF -DEXECUTORCH_BUILD_PTHREADPOOL=OFF \
  -DEXECUTORCH_BUILD_EXECUTOR_RUNNER=OFF -DEXECUTORCH_BUILD_EXTENSION_RUNNER_UTIL=OFF \
  -DEXECUTORCH_XNNPACK_ENABLE_KLEIDI=OFF -DEXECUTORCH_XNNPACK_SHARED_WORKSPACE=OFF \
  -DMAX_KERNEL_NUM=128 \
  -DEXECUTORCH_SELECT_OPS_LIST="$OPS"
cmake --build executorch-build/cortex-m4-cmsis -j$(nproc)
```

| Option | Why |
|---|---|
| `EXECUTORCH_BUILD_CORTEX_M=ON` | builds `libcortex_m_ops_lib.a` (the `cortex_m::` ops) and `libcortex_m_kernels.a` (their CMSIS-NN wrappers) |
| `CMSIS_NN_LOCAL_PATH` | without it, ExecuTorch downloads CMSIS-NN into the build folder and the generate step fails ("INTERFACE_INCLUDE_DIRECTORIES ... prefixed in the build directory") |
| `OPS` | the portable ops the model still needs next to the `cortex_m::` ops, for example the fp32 parts of the model |

## Troubleshooting

- **`OperatorMissing` (error `0x14`) when the program loads the model.**
  An op is missing from the list. The log names the op; add its `.out`
  form and reconfigure.
- **The firmware no longer fits in flash.** Each kernel adds code. Remove
  ops the model does not use, and check the list with step 3.
- **A project's CMake says the ExecuTorch tree lacks an op.** The project
  checks the tree it links against. Rebuild that tree with the op list the
  message names.
- **Do not use `examples/devtools/build_example_runner.sh`.** Its first
  step reinstalls the ExecuTorch Python package (`install_executorch.sh
  --clean`), which replaces the build in your environment.
