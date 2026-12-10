# Versions

A course version is a git tag (`v1`, `v2`, ...) applied to every repo in
the release: this setup repo, the labs and the sample code.

- A tag never moves. A fix after a release is a new tag (`v2.1`).
- Written instructions that clone a repo name the tag:
  `git clone --branch v2 ...`.
- Use the setup version your labs name.

Each new tag gets a row here before it is pushed.

| Version | What it is | Used by |
|---|---|---|
| v1 | The repos as the Fall 2026 in-person course ran them. There was no setup repo: install steps were in each repo's README | In-person, Fall 2026 |
| v2 | Coursera port: renames, shared setup repo, combined graders, new Lab 2 and Lab 5 | Coursera |

## Tool versions per course version

| Tool | v1 | v2 |
|---|---|---|
| Ubuntu | 24.04 | 24.04 |
| Python | 3.12 | 3.12 |
| ARM GCC | 13.x (Ubuntu package) | 13.2.1 |
| CMake | 3.20 or newer | 3.28.3 |
| Renode | 1.16.1 | 1.16.1 |
| ExecuTorch | release/1.2 | v1.2.0 |
| PyTorch in the ExecuTorch environment | 2.11.0 (CPU) | 2.11.0 (CPU) |
| SCALE-Sim | 3.0.0 (NumPy 2.3.5) | 3.0.0 (NumPy 2.3.5) |

v1 had no setup repo. Its install steps were in each repo's README. For v2
and later, [pins.env](pins.env) at that tag is the full list.
