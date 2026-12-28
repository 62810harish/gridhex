"""Compare the catalog against two ECC source ZIPs without extracting or executing them."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "gridhex-ecc/references/catalog.json").read_text(encoding="utf8"))
PRIMARY = re.compile(r"skills/[^/]+/SKILL\.md|(?:agents|commands)/[^/]+\.md|rules/.+\.md")


def inventory(path, pinned=False):
    with path.open("rb") as handle:
        sha = hashlib.sha256()
        for block in iter(lambda: handle.read(1 << 20), b""):
            sha.update(block)
        if pinned and sha.hexdigest() != CATALOG["sha256"]:
            raise ValueError("The first file must be the pinned source ZIP")
        with zipfile.ZipFile(handle) as archive:
            revision = archive.comment.decode("ascii")
            if not re.fullmatch("[a-f0-9]{40}", revision):
                raise ValueError("Expected a commit ZIP from GitHub codeload")
            prefix = "ECC-" + revision + "/"
            if any(not name.startswith(prefix) for name in archive.namelist()):
                raise ValueError("Unexpected root folder")
            files = [f for f in archive.infolist() if not f.is_dir()]
            if len(files) > 30000 or sum(f.file_size for f in files) > 512 * 1024**2:
                raise ValueError("Source archive is larger than expected")
            index = {f.filename[len(prefix):]: hashlib.sha256(archive.read(f)).hexdigest() for f in files}
            if len(index) != len(files):
                raise ValueError("Duplicate ZIP entry")
            return revision, index


def compare(pinned, candidate):
    source, base = inventory(pinned, pinned=True)
    other, latest = inventory(candidate)
    paths = {g["path"] for g in CATALOG["guides"]}
    if source != CATALOG["revision"] or paths != {k for k in base if PRIMARY.fullmatch(k)}:
        raise ValueError("Catalog path list differs from its source")
    changes = sorted(k for k in set(base) | set(latest) if base.get(k) != latest.get(k))
    primary = {k for k in latest if PRIMARY.fullmatch(k)}
    report = dict(pinned=source, candidate=other, source_files=len(base), candidate_files=len(latest),
                  catalog_files=len(paths), identical_guides=len(paths - set(changes)),
                  changed_guides=sorted(paths.intersection(changes)), new_guides=sorted(primary - paths),
                  all_differences=changes,
                  candidate_file_counts={p: sum(k.startswith(p) for k in latest)
                                         for p in ("scripts/", "hooks/", "tests/")})
    print(json.dumps(report, indent=2))
    return int(bool(report["changed_guides"] or report["new_guides"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pinned", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    raise SystemExit(compare(args.pinned, args.candidate))
