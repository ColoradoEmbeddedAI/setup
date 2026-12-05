"""Check that ExecuTorch can export a model and run it on the host.

Run with the ExecuTorch environment active (setup part 1C):
    source ~/executorch/et-env/bin/activate
    python ~/setup/files/et_smoke_test.py

It exports f(x) = x * 2 + 1 to a .pte program in memory, runs it with
ExecuTorch's Python runtime, and compares the result with PyTorch.
"""

import torch
from executorch.exir import to_edge
from executorch.extension.pybindings.portable_lib import _load_for_executorch_from_buffer


class TinyModel(torch.nn.Module):
    def forward(self, x):
        return x * 2 + 1


def main():
    model = TinyModel().eval()
    example = (torch.randn(1, 4),)

    edge = to_edge(torch.export.export(model, example))
    ops = sorted({getattr(n.target, "__name__", str(n.target))
                  for n in edge.exported_program().graph.nodes if n.op == "call_function"})
    program = edge.to_executorch()
    print(f"Exported {len(program.buffer)} bytes. Ops: {', '.join(ops)}")

    x = torch.tensor([[1.0, 2.0, 3.0, 4.0]])
    got = _load_for_executorch_from_buffer(program.buffer).forward((x,))[0]
    want = model(x)
    print(f"ExecuTorch: {got.tolist()}  PyTorch: {want.tolist()}")
    if not torch.allclose(got, want):
        raise SystemExit("ExecuTorch smoke test FAILED: outputs differ")
    print("ExecuTorch smoke test PASSED")


if __name__ == "__main__":
    main()
