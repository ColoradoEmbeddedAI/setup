#!/usr/bin/env python3
"""Check an installed setup part against pins.env.

Usage:
    python3 check_setup.py --part 1B
    python3 check_setup.py --part 1B 1C 1D
    python3 check_setup.py --part 3B --venv ~/my-other-venv
    python3 check_setup.py --list

Each item prints PASS, WARN (differs from the pin but is known to work),
FAIL (with the fix), or INFO. The exit code is 1 if any item failed.

Uses only the Python standard library, so any python3 can run it.
"""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path.home()
IS_MAC = platform.system() == "Darwin"
IS_LINUX = platform.system() == "Linux"

PARTS = {
    "1A": ("Python notebooks", "parts/1A-python-notebooks.md"),
    "1B": ("ARM toolchain and Renode", "parts/1B-arm-toolchain-and-renode.md"),
    "1C": ("ExecuTorch", "parts/1C-executorch.md"),
    "1D": ("STM32F4 Discovery board (if using board)", "parts/1D-stm32f4-discovery-board.md"),
    "2A": ("GPU training", "parts/2A-gpu-training.md"),
    "3A": ("SCALE-Sim", "parts/3A-scale-sim.md"),
    "3B": ("PyTorch (CPU)", "parts/3B-pytorch-cpu.md"),
}


# ---------------------------------------------------------------------------
# pins.env
# ---------------------------------------------------------------------------

LINE_RE = re.compile(r'^([A-Z][A-Z0-9_]*)=(?:"([^"$`\\]*)"|([^"\s$`\\]*))$')


def read_pins(path):
    """Read NAME=value lines. Same result as sourcing the file in sh."""
    pins = {}
    for n, raw in enumerate(Path(path).read_text().splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = LINE_RE.match(line)
        if not m:
            sys.exit(f"{path}:{n}: not in NAME=value form: {raw!r}")
        pins[m.group(1)] = m.group(2) if m.group(2) is not None else m.group(3)
    return pins


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------

class Report:
    def __init__(self):
        self.failed = 0
        self.warned = 0

    def line(self, status, name, detail, fix=None):
        print(f"  {status:<4}  {name}: {detail}")
        if fix:
            for fl in fix.splitlines():
                print(f"        fix: {fl}")
        if status == "FAIL":
            self.failed += 1
        elif status == "WARN":
            self.warned += 1


R = Report()


# ---------------------------------------------------------------------------
# Versions
# ---------------------------------------------------------------------------

def vtuple(s):
    m = re.match(r"(\d+(?:\.\d+)*)", s or "")
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def vcmp(a, b):
    a, b = vtuple(a), vtuple(b)
    n = max(len(a), len(b))
    a, b = a + (0,) * (n - len(a)), b + (0,) * (n - len(b))
    return (a > b) - (a < b)


def check_version(name, found, pin, minimum, fix):
    """PASS on the pin, WARN at or above minimum, else FAIL."""
    if found is None:
        R.line("FAIL", name, "not found", fix)
    elif vcmp(found, pin) == 0:
        R.line("PASS", name, found)
    elif minimum and vcmp(found, minimum) >= 0:
        R.line("WARN", name, f"{found}; the pin is {pin}. Versions from {minimum} on are known to work.")
    else:
        R.line("FAIL", name, f"found {found}, need {pin}", fix)


def run(cmd):
    """Run a command, return stdout+stderr, or None if it can't run."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (p.stdout or "") + (p.stderr or "")


def tool_version(cmd, regex):
    if shutil.which(cmd[0]) is None and not os.path.isfile(cmd[0]):
        return None
    out = run(cmd)
    if out is None:
        return None
    m = re.search(regex, out)
    return m.group(1) if m else None


# ---------------------------------------------------------------------------
# Virtual environments
# ---------------------------------------------------------------------------

PROBE = r"""
import json, sys
from importlib import metadata
out = {"python": "%d.%d.%d" % sys.version_info[:3], "pkgs": {}}
for name in sys.argv[1:]:
    try:
        out["pkgs"][name] = metadata.version(name)
    except metadata.PackageNotFoundError:
        out["pkgs"][name] = None
print(json.dumps(out))
"""


def venv_python(venv):
    return Path(venv) / "bin" / "python"


def probe_venv(venv, names):
    py = venv_python(venv)
    if not py.exists():
        return None
    out = run([str(py), "-c", PROBE, *names])
    try:
        return json.loads(out.strip().splitlines()[-1])
    except (AttributeError, ValueError, IndexError):
        return None


def split_spec(spec):
    name, _, version = spec.partition("==")
    return name, version


def pkg_matches(pinned, found):
    """Compare versions, including the local label (+cpu, +cu126)."""
    p_pub, _, p_loc = pinned.partition("+")
    f_pub, _, f_loc = found.partition("+")
    if p_pub != f_pub:
        return False
    if not p_loc:
        return True
    if f_loc == p_loc:
        return True
    # macOS wheels carry no +cpu label; they are CPU (and MPS) builds.
    return IS_MAC and p_loc == "cpu" and not f_loc


def mac_spec(spec):
    """On macOS, PyTorch wheels have no +cpu label."""
    return spec.replace("+cpu", "") if IS_MAC else spec


def check_venv_python(label, venv, info, pins):
    want = pins["PYTHON_VERSION"]
    if vtuple(info["python"])[:2] == vtuple(want):
        R.line("PASS", f"{label} venv", f"{venv} (Python {info['python']})")
    else:
        R.line("FAIL", f"{label} venv", f"{venv} runs Python {info['python']}, need {want}",
               f"rm -rf {venv}, then redo the step that creates it, with python{want}")


def check_venv(label, venv, pins, specs, fix_venv, fix_pkg, show_venv=True):
    """Check that a venv exists, runs the pinned Python and has the pinned packages.

    Returns the probe result, or None if the venv is missing.
    """
    venv = Path(venv)
    names = [split_spec(s)[0] for s in specs]
    info = probe_venv(venv, names)
    if info is None:
        if show_venv:
            R.line("FAIL", f"{label} venv", f"{venv} not found or not working", fix_venv)
        return None
    if show_venv:
        check_venv_python(label, venv, info, pins)
    for spec in specs:
        name, version = split_spec(spec)
        found = info["pkgs"].get(name)
        if found is None:
            R.line("FAIL", name, "not installed", fix_pkg(spec))
        elif pkg_matches(version, found):
            R.line("PASS", name, found)
        else:
            R.line("FAIL", name, f"found {found}, need {mac_spec(version)}", fix_pkg(spec))
    return info


def pip_fix(venv, index=None):
    def fix(spec):
        spec = mac_spec(spec)
        cmd = f"{venv}/bin/pip install '{spec}'"
        if index and not IS_MAC:
            cmd += f" --index-url {index}"
        return cmd
    return fix


def venv_path(pins, part, override):
    if override:
        return Path(override).expanduser()
    return HOME / pins[f"VENV_{part}"]


def specs(pins, key):
    return pins.get(key, "").split()


def doc(part):
    return PARTS[part][1]


def check_python(pins, part):
    want = pins["PYTHON_VERSION"]
    exe = f"python{want}"
    found = tool_version([exe, "--version"], r"Python (\S+)")
    if found:
        R.line("PASS", exe, found)
    else:
        fix = f"brew install python@{want}" if IS_MAC else f"sudo apt install python{want} python{want}-venv"
        R.line("FAIL", exe, "not found", fix + f"  (see {doc(part)})")


# ---------------------------------------------------------------------------
# Parts
# ---------------------------------------------------------------------------

def part_1A(pins, override):
    venv = venv_path(pins, "1A", override)
    if not venv_python(venv).exists():
        R.line("INFO", "local Jupyter", f"no venv at {venv}. Nothing to check if you use Google Colab.")
        R.line("INFO", "local Jupyter", f"For local Jupyter, follow {doc('1A')}, section B.")
        return
    check_python(pins, "1A")
    fix_venv = f"python{pins['PYTHON_VERSION']} -m venv {venv}  (see {doc('1A')})"
    if check_venv("Jupyter", venv, pins, specs(pins, "PIP_1A_TORCH"), fix_venv,
                  pip_fix(venv, pins["TORCH_INDEX_1A"])) is None:
        return
    check_venv("1A", venv, pins, specs(pins, "PIP_1A"), fix_venv, pip_fix(venv), show_venv=False)


def find_renode(pins):
    home = HOME / pins["RENODE_HOME_DIR"]
    candidates = [
        os.environ.get("RENODE", ""),
        str(home / "renode"),
        str(home / "Renode.app" / "Contents" / "MacOS" / "renode"),
        shutil.which("renode") or "",
    ]
    for c in candidates:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


def part_1B(pins, override):
    d = doc("1B")
    gcc_fix = (f"install Arm GNU Toolchain {pins['ARM_GCC_ARM_RELEASE']} ({d}, step 2)" if IS_MAC
               else f"sudo apt install gcc-arm-none-eabi={pins['ARM_GCC_APT']}  ({d}, step 2)")
    check_version("arm-none-eabi-gcc", tool_version(["arm-none-eabi-gcc", "-dumpversion"], r"(\d+\.\d+\.\d+)"),
                  pins["ARM_GCC_VERSION"], pins.get("ARM_GCC_MIN"), gcc_fix)

    cmake_fix = ("brew install cmake" if IS_MAC else f"sudo apt install cmake={pins['CMAKE_APT']}") + f"  ({d}, step 1)"
    cmake = tool_version(["cmake", "--version"], r"cmake version (\S+)")
    if cmake and os.environ.get("VIRTUAL_ENV") and str(shutil.which("cmake")).startswith(os.environ["VIRTUAL_ENV"]):
        R.line("INFO", "cmake", f"this is the venv's cmake ({shutil.which('cmake')}); "
               "run deactivate first to check the system one")
    check_version("cmake", cmake, pins["CMAKE_VERSION"], pins.get("CMAKE_MIN"), cmake_fix)

    ninja_fix = "brew install ninja" if IS_MAC else "sudo apt install ninja-build"
    check_version("ninja", tool_version(["ninja", "--version"], r"(\d+\.\d+\.\d+)"),
                  pins["NINJA_VERSION"], pins.get("NINJA_MIN"), ninja_fix)

    if shutil.which("xxd"):
        R.line("PASS", "xxd", shutil.which("xxd"))
    else:
        R.line("FAIL", "xxd", "not found", "brew install vim" if IS_MAC else "sudo apt install xxd")

    renode = find_renode(pins)
    renode_fix = f"install Renode {pins['RENODE_VERSION']} into ~/{pins['RENODE_HOME_DIR']} ({d}, step 3)"
    found = tool_version([renode, "--version"], r"Renode v?(\d+\.\d+\.\d+)") if renode else None
    check_version("renode", found, pins["RENODE_VERSION"], None, renode_fix)
    if renode and found and "runtime: Mono" in (run([renode, "--version"]) or ""):
        R.line("WARN", "renode runtime", "Mono build: two to three times slower than the .NET build",
               f"reinstall from the linux-portable-dotnet package ({d}, step 3)")
    if renode:
        rt = Path(renode).with_name("renode-test")
        if rt.exists():
            R.line("PASS", "renode-test", str(rt))
        else:
            R.line("FAIL", "renode-test", f"not next to {renode}", renode_fix)
        if not shutil.which("renode"):
            R.line("WARN", "renode on PATH", f"found {renode}, but 'renode' is not on your PATH", f"see {d}, step 4")

    venv = venv_path(pins, "1B", override)
    check_venv("Renode test", venv, pins, specs(pins, "PIP_1B"),
               f"python{pins['PYTHON_VERSION']} -m venv {venv}  ({d}, step 5)", pip_fix(venv))


def part_1C(pins, override):
    d = doc("1C")
    check_python(pins, "1C")
    et_root = HOME / pins["EXECUTORCH_DIR"]
    src = et_root / "executorch"
    venv = venv_path(pins, "1C", override)

    # Source checkout
    head = run(["git", "-C", str(src), "rev-parse", "HEAD"])
    head = head.strip() if head else None
    if head is None or not re.fullmatch(r"[0-9a-f]{40}", head):
        R.line("FAIL", "ExecuTorch source", f"no git checkout at {src}", f"see {d}, step 2")
    elif head == pins["EXECUTORCH_COMMIT"]:
        R.line("PASS", "ExecuTorch source", f"{src} at {pins['EXECUTORCH_VERSION']} ({head[:10]})")
    else:
        R.line("FAIL", "ExecuTorch source", f"{src} is at {head[:10]}, need {pins['EXECUTORCH_VERSION']} "
               f"({pins['EXECUTORCH_COMMIT'][:10]})",
               f"cd {src} && git fetch --tags && git checkout {pins['EXECUTORCH_VERSION']} "
               "&& git submodule update --init --recursive")

    # venv and packages
    info = check_venv("ExecuTorch", venv, pins, specs(pins, "PIP_1C_TORCH"),
                      f"see {d}, step 3", pip_fix(venv, pins["TORCH_INDEX_1C"]))
    if info is not None:
        et = probe_venv(venv, ["executorch"])["pkgs"]["executorch"]
        if et is None:
            R.line("FAIL", "executorch (Python)", "not installed", f"see {d}, step 5")
        elif et == pins["EXECUTORCH_PY_VERSION"]:
            R.line("PASS", "executorch (Python)", et)
        else:
            R.line("FAIL", "executorch (Python)", f"found {et}, need {pins['EXECUTORCH_PY_VERSION']} "
                   "(built from the source checkout)", f"see {d}, step 5")
        imports = [
            ("ExecuTorch runtime import", "from executorch.extension.pybindings import portable_lib", 5),
            ("Cortex-M quantizer import",
             "from executorch.backends.cortex_m.quantizer.quantizer import CortexMQuantizer", 8),
        ]
        for label, stmt, step in imports:
            out = run([str(venv_python(venv)), "-c", stmt + "; print('IMPORT-OK')"])
            if out and "IMPORT-OK" in out:
                R.line("PASS", label, "ok")
            else:
                last = (out or "").strip().splitlines()[-1:] or ["could not run"]
                R.line("FAIL", label, last[0], f"see {d}, step {step}")

    # Toolchain file and build trees
    tc = src / "cmake" / "toolchains" / "arm-none-eabi.cmake"
    R.line("PASS", "Cortex-M4 toolchain file", str(tc)) if tc.exists() else \
        R.line("FAIL", "Cortex-M4 toolchain file", f"{tc} missing", f"see {d}, step 7")
    for tree, step in (("host", 6), ("cortex-m4", 7)):
        lib = et_root / "executorch-build" / tree / "libexecutorch.a"
        if lib.exists():
            R.line("PASS", f"ExecuTorch build ({tree})", str(lib.parent))
        else:
            R.line("FAIL", f"ExecuTorch build ({tree})", f"{lib} missing", f"see {d}, step {step}")

    # CMSIS-NN
    cmsis = et_root / "CMSIS-NN"
    tag = run(["git", "-C", str(cmsis), "describe", "--tags", "--always"])
    tag = tag.strip() if tag and (cmsis / ".git").exists() else None
    if tag == pins["CMSIS_NN_VERSION"]:
        R.line("PASS", "CMSIS-NN", f"{cmsis} at {tag}")
    else:
        R.line("FAIL", "CMSIS-NN", f"{cmsis}: {'found ' + tag if tag else 'missing'}, need {pins['CMSIS_NN_VERSION']}",
               f"see {d}, step 9")
    R.line("INFO", "also", "ExecuTorch firmware builds need part 1B: run check_setup.py --part 1B")


def is_wsl():
    try:
        return "microsoft" in Path("/proc/version").read_text().lower()
    except OSError:
        return False


def usb_devices():
    """(vendor, product) pairs as 4-digit lowercase hex: from sysfs on Linux,
    from ioreg on macOS."""
    out = []
    if IS_MAC:
        text = run(["ioreg", "-p", "IOUSB", "-l", "-w0"]) or ""
        # One "+-o" line starts each device; its properties follow it.
        for block in text.split("+-o ")[1:]:
            v = re.search(r'"idVendor" = (\d+)', block)
            p = re.search(r'"idProduct" = (\d+)', block)
            if v and p:
                out.append((f"{int(v.group(1)):04x}", f"{int(p.group(1)):04x}"))
        return out
    for dev in Path("/sys/bus/usb/devices").glob("*"):
        try:
            out.append(((dev / "idVendor").read_text().strip(), (dev / "idProduct").read_text().strip()))
        except OSError:
            pass
    return out


def part_1D(pins, override):
    d = doc("1D")
    ocd = tool_version(["openocd", "--version"], r"Open On-Chip Debugger (\d+\.\d+\.\d+)")
    check_version("openocd", ocd, pins["OPENOCD_VERSION"], None,
                  ("brew install open-ocd" if IS_MAC else "sudo apt install openocd") + f"  ({d}, step 3)")

    # Ubuntu's picocom reports "v3.1"; Homebrew's reports a date, e.g. "v2024-07".
    pc = tool_version(["picocom", "--help"], r"picocom v(\d+\.\d+|\d{4}-\d{2})")
    if pc:
        R.line("PASS", "picocom", pc)
    else:
        R.line("FAIL", "picocom", "not found",
               ("brew install picocom" if IS_MAC else "sudo apt install picocom") + f"  ({d}, step 3)")

    # pyserial: in the 1C venv, or in the 1D venv
    spec = specs(pins, "PIP_1D")[0]
    name, version = split_spec(spec)
    venvs = [Path(override).expanduser()] if override else [HOME / pins["VENV_1C"], HOME / pins["VENV_1D"]]
    where = None
    for v in venvs:
        info = probe_venv(v, [name])
        if info and info["pkgs"].get(name):
            where = (v, info["pkgs"][name])
            break
    if where and pkg_matches(version, where[1]):
        R.line("PASS", name, f"{where[1]} in {where[0]}")
    elif where:
        R.line("FAIL", name, f"found {where[1]} in {where[0]}, need {version}", pip_fix(where[0])(spec))
    else:
        R.line("FAIL", name, "not in " + " or ".join(str(v) for v in venvs), f"see {d}, step 4")

    if IS_LINUX:
        groups = (run(["id", "-nG"]) or "").split()
        if "dialout" in groups:
            R.line("PASS", "dialout group", "you can open serial ports")
        else:
            R.line("FAIL", "dialout group", "you are not in it (needed for /dev/ttyUSB*)",
                   f"sudo usermod -aG dialout $USER, then log out and in (WSL: wsl --shutdown)  ({d}, step 3)")
        rules = [p for p in ("/usr/lib/udev/rules.d/60-openocd.rules", "/etc/udev/rules.d/60-openocd.rules")
                 if os.path.exists(p)]
        if rules:
            R.line("PASS", "ST-LINK udev rules", rules[0])
        else:
            R.line("FAIL", "ST-LINK udev rules", "60-openocd.rules not found", f"sudo apt install openocd  ({d}, step 3)")

    if is_wsl():
        usbipd = shutil.which("usbipd.exe")
        ver = tool_version([usbipd, "--version"], r"(\d+\.\d+\.\d+)") if usbipd else None
        if ver is None:
            R.line("WARN", "usbipd-win", "not found from WSL (it is installed on Windows; this check needs "
                   "Windows' PATH in WSL)", f"see {d}, step 2")
        else:
            check_version("usbipd-win", ver, pins["USBIPD_WIN_VERSION"], pins.get("USBIPD_WIN_MIN"),
                          f"see {d}, step 2")

    devs = usb_devices()
    if IS_LINUX or IS_MAC:
        if any(v == "0483" and p in ("3748", "374b", "374e", "374f", "3752", "3753") for v, p in devs):
            R.line("PASS", "board", "an ST-LINK is connected")
        else:
            R.line("INFO", "board", "no ST-LINK seen. Fine if the board is not plugged in"
                   + (" or not attached to WSL (usbipd attach)." if is_wsl() else "."))


def part_2A(pins, override):
    d = doc("2A")
    venv = venv_path(pins, "2A", override)
    info = probe_venv(venv, ["torch", "numpy"])
    if info is None:
        R.line("FAIL", "2A venv", f"{venv} not found",
               f"see {d}, step 2 or 3 (part 2A is optional: skip it if you have no suitable GPU)")
        return
    check_venv_python("2A", venv, info, pins)
    torch = info["pkgs"]["torch"]
    pin = split_spec(specs(pins, "PIP_2A_TORCH")[0])[1]
    old = split_spec(specs(pins, "PIP_2A_TORCH_OLD")[0])[1]
    if torch is None:
        R.line("FAIL", "torch", "not installed", f"see {d}")
    elif vtuple(torch.split("+")[0]) in (vtuple(pin), vtuple(old.split("+")[0])):
        R.line("PASS", "torch", torch)
    elif vcmp(torch, pins["TORCH_2A_MIN"]) >= 0:
        R.line("WARN", "torch", f"{torch}; the pin is {pin}. Training needs only a recent PyTorch.")
    else:
        R.line("FAIL", "torch", f"found {torch}, need {pin}", f"see {d}")
    np_pin = split_spec(specs(pins, "PIP_2A")[0])[1]
    np_found = info["pkgs"]["numpy"]
    R.line("PASS", "numpy", np_found) if np_found == np_pin else \
        R.line("FAIL", "numpy", f"found {np_found}, need {np_pin}", pip_fix(venv)(f"numpy=={np_pin}"))
    if torch:
        out = run([str(venv_python(venv)), "-c",
                   "import torch; print('DEVICE', 'cuda' if torch.cuda.is_available() else "
                   "'mps' if torch.backends.mps.is_available() else 'cpu', torch.version.cuda)"])
        m = re.search(r"DEVICE (\S+) (\S+)", out or "")
        if m and m.group(1) in ("cuda", "mps"):
            R.line("PASS", "training device", m.group(1) + (f" (CUDA {m.group(2)})" if m.group(1) == "cuda" else ""))
        else:
            R.line("FAIL", "training device", "cpu: PyTorch sees no GPU", f"see {d}, troubleshooting")


def part_3A(pins, override):
    venv = venv_path(pins, "3A", override)
    check_python(pins, "3A")
    check_venv("SCALE-Sim", venv, pins, specs(pins, "PIP_3A"),
               f"python{pins['PYTHON_VERSION']} -m venv {venv}  (see {doc('3A')})", pip_fix(venv))


def part_3B(pins, override):
    venv = venv_path(pins, "3B", override)
    check_python(pins, "3B")
    fix_venv = f"python{pins['PYTHON_VERSION']} -m venv {venv}  (see {doc('3B')})"
    info = check_venv("PyTorch (CPU)", venv, pins, specs(pins, "PIP_3B_TORCH"), fix_venv,
                      pip_fix(venv, pins["TORCH_INDEX_3B"]))
    if info is not None:
        check_venv("PyTorch (CPU)", venv, pins, specs(pins, "PIP_3B"), fix_venv, pip_fix(venv), show_venv=False)


CHECKS = {"1A": part_1A, "1B": part_1B, "1C": part_1C, "1D": part_1D,
          "2A": part_2A, "3A": part_3A, "3B": part_3B}


def main():
    ap = argparse.ArgumentParser(description="Compare installed tools with pins.env.")
    ap.add_argument("--part", nargs="+", metavar="PART", help="one or more parts, e.g. 1B 1C")
    ap.add_argument("--venv", help="check this venv instead of the part's default (one part only)")
    ap.add_argument("--pins", default=str(HERE / "pins.env"), help="pin file (default: pins.env next to this script)")
    ap.add_argument("--list", action="store_true", help="list the parts")
    args = ap.parse_args()

    if args.list or not args.part:
        for p, (title, path) in PARTS.items():
            print(f"{p}  {title:<42} {path}")
        if not args.part:
            print("\nRun: python3 check_setup.py --part <part> [<part> ...]")
        return 0

    parts = [p.upper() for chunk in args.part for p in chunk.split(",") if p]
    unknown = [p for p in parts if p not in PARTS]
    if unknown:
        ap.error(f"unknown part(s): {', '.join(unknown)}. Known: {', '.join(PARTS)}")
    if args.venv and len(parts) != 1:
        ap.error("--venv works with one part at a time")

    pins = read_pins(args.pins)
    system = "macOS" if IS_MAC else ("Ubuntu on WSL2" if is_wsl() else platform.system())
    print(f"setup {pins['SETUP_VERSION']} checks, on {system} ({platform.machine()})")
    for p in parts:
        print(f"\n{p} {PARTS[p][0]}")
        CHECKS[p](pins, args.venv)

    print()
    if R.failed:
        print(f"{R.failed} item(s) failed. Fix them in order; later items often depend on earlier ones.")
        return 1
    print("All checks passed" + (f" ({R.warned} warning(s))." if R.warned else "."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
