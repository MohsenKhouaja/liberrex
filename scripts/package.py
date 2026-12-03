from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


root = Path(__file__).resolve().parent.parent
output = root / "liberrex-task-workflow.zip"
sources = [
    root / ".env.example",
    root / "README.md",
    root / "GLOSSARY.md",
    root / "design.md",
    root / "compose.yaml",
    root / "backend",
    root / "frontend",
    root / "docs",
    root / "scripts",
]
excluded_dirs = {".venv", "node_modules", "dist", "__pycache__", ".pytest_cache"}
excluded_files = {"README_ANSWERS.md"}

with ZipFile(output, "w", ZIP_DEFLATED) as archive:
    for source in sources:
        files = [source] if source.is_file() else source.rglob("*")
        for file in files:
            if not file.is_file() or any(part in excluded_dirs for part in file.parts):
                continue
            if file.name in excluded_files or file.suffix == ".pyc":
                continue
            archive.write(file, Path("liberrex-task-workflow") / file.relative_to(root))

print(output)
