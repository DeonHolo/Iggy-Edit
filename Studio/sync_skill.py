"""Compare or install the skill. Preserve locally modified copies on install."""

import argparse
import datetime as dt
import os
import shutil
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "skill" / "iggy-edit"
FILES = (
    "SKILL.md",
    "agents/openai.yaml",
    "references/art-motion.md",
    "references/editing.md",
    "references/sound.md",
    "references/checks.md",
    "references/cues.md",
)


def sync(root, install=False):
    destination = root.expanduser().resolve() / "iggy-edit"
    if destination == SOURCE:
        raise ValueError("Choose an installation outside the source folder")
    changed = []
    for name in FILES:
        src, dst = SOURCE / name, destination / name
        if not src.is_file():
            raise FileNotFoundError(src)
        if not dst.resolve().is_relative_to(destination) or dst.is_symlink():
            raise ValueError(f"Unexpected link in destination for {name}")
        if not dst.is_file() or src.read_bytes() != dst.read_bytes():
            changed.append(name)
    if not changed:
        print("Skill in sync", len(FILES), "files")
        return 0
    print("Differences", ", ".join(changed))
    if not install:
        return 1
    backup = (
        root.parent
        / "skill-backups"
        / ("iggy-edit-" + dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    )
    if any((destination / name).exists() for name in changed):
        print("Preserving previous files in", backup)
        backup.mkdir(parents=True, exist_ok=False)
        for name in changed:
            if (destination / name).is_file():
                (backup / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(destination / name, backup / name)
    for name in changed:
        dst = destination / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SOURCE / name, dst)
    return sync(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    default = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "skills"
    parser.add_argument("--skills-dir", type=Path, default=default)
    parser.add_argument(
        "--install",
        action="store_true",
        help="copy only the listed files and back up differences",
    )
    args = parser.parse_args()
    sys.exit(sync(args.skills_dir.expanduser().resolve(), args.install))
