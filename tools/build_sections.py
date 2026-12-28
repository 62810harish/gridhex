"""Regenerate lightweight heading keywords from an already verified source ZIP."""
import argparse
from pathlib import Path
import hashlib
import json
import re
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def build(path):
    catalog = json.loads((ROOT / "gridhex-ecc/references/catalog.json").read_text(encoding="utf8"))
    result = {}
    with path.open("rb") as stream:
        if hashlib.sha256(stream.read()).hexdigest() != catalog["sha256"]:
            raise ValueError("Unexpected archive digest")
        with ZipFile(stream) as z:
            for item in catalog["guides"]:
                text = z.read("ECC-" + catalog["revision"] + "/" + item["path"]).decode("utf8")
                seen = {}
                fenced = False
                for line in text.splitlines():
                    if line.lstrip().startswith(("\x60\x60\x60", "~~~")):
                        fenced = not fenced
                    if not fenced and re.match(r"^#{1,4}\s", line):
                        for w in re.findall(r"[a-z][a-z0-9]{2,21}", line.lower()):
                            seen[w] = None
                result[item["id"]] = " ".join(list(seen)[:100])
    dest = ROOT / "gridhex-ecc/scripts/sections.json"
    dest.write_text(json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n")
    print(len(result), "guide records")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    build(parser.parse_args().archive)
