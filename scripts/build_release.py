"""Build release assets: portable win64 ZIP, wheel, sdist, SHA256SUMS.txt.

Run from the repo root:  python scripts/build_release.py
Outputs land in dist/.
"""
import hashlib
import pathlib
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
APP = "GTA6-Save-Forge"

PORTABLE_FILES = [
    "START-HERE.bat",
    "gta6forge.cmd",
    "Install.ps1",
    "Uninstall.ps1",
    "README.md",
    "AGENTS.md",
    "CLAUDE.md",
    "LICENSE",
    "THIRD-PARTY.md",
    "CHANGELOG.md",
    "STATE.md",
    "PLAN.md",
    "DECISIONS.md",
    "pyproject.toml",
    "uabs-companion.json",
]


def version() -> str:
    ns = {}
    exec((ROOT / "src/gta6forge/__init__.py").read_text(encoding="utf-8"), ns)
    return ns["__version__"]


def portable_files() -> list[pathlib.Path]:
    """Everything the portable zip carries: the launchers, docs and records above, src/, skills/, scripts/ and
    tests/ whole (AGENTS.md names the builder and the test runner, and the tests read the records), and from docs/
    only the Markdown (docs/presentation/ holds README art that renders from the repo, not the download)."""
    files = [ROOT / name for name in PORTABLE_FILES]
    for base, pattern in (("src", "*"), ("skills", "*"), ("scripts", "*"), ("tests", "*"), ("docs", "*.md")):
        for p in sorted((ROOT / base).rglob(pattern)):
            if p.is_file() and "__pycache__" not in p.parts and not any(x.endswith(".egg-info") for x in p.parts) \
                    and p.suffix != ".pyc" and "presentation" not in p.relative_to(ROOT).parts:
                files.append(p)
    return files


def portable_zip(ver: str) -> pathlib.Path:
    out = DIST / f"{APP}-win64.zip"
    DIST.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in portable_files():
            z.write(p, f"{APP}/{p.relative_to(ROOT).as_posix()}")
    return out


def clean_dist() -> None:
    """Remove earlier builds, so SHA256SUMS lists only what this run made (a local dist/ can hold old wheels)."""
    if not DIST.is_dir():
        return
    for pattern in ("gta6_save_forge-*", f"{APP}-win64.zip", "SHA256SUMS.txt"):
        for p in DIST.glob(pattern):
            p.unlink()


def checksums(assets: list[pathlib.Path]) -> pathlib.Path:
    sums = DIST / "SHA256SUMS.txt"
    lines = []
    for a in assets:
        lines.append(f"{hashlib.sha256(a.read_bytes()).hexdigest()}  {a.name}")
    sums.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    return sums


def main() -> int:
    ver = version()
    clean_dist()
    DIST.mkdir(exist_ok=True)
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "build"], check=True)
    subprocess.run([sys.executable, "-m", "build"], cwd=ROOT, check=True)
    assets = [portable_zip(ver)]
    assets += sorted(DIST.glob(f"gta6_save_forge-{ver}-*.whl")) + sorted(DIST.glob(f"gta6_save_forge-{ver}.tar.gz"))
    assert len(assets) == 3, f"expected zip, wheel and sdist for {ver}: {[a.name for a in assets]}"
    missing = [a for a in assets if not a.is_file() or a.stat().st_size == 0]
    assert not missing, f"missing/empty assets: {missing}"
    sums = checksums(assets)
    for a in assets + [sums]:
        print(f"{a.stat().st_size:>10}  {a.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
