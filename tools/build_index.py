"""Build a read-only search companion from the pinned ZIP. No downloads or extraction."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sqlite3
import zipfile


ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "gridhex-ecc/references/catalog.json").read_text(encoding="utf8"))
DEFAULT = Path(os.environ.get("GRIDHEX_ECC_DB") or Path.home() / ".cache/gridhex-ecc/reference.sqlite")


def build(archive, target):
    if target.exists():
        raise FileExistsError(f"Choose another --output. Already exists at {target}")
    with archive.open("rb") as handle:
        digest = hashlib.sha256()
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
        if digest.hexdigest() != CATALOG["sha256"]:
            raise ValueError("Archive SHA-256 differs from the pinned catalog. No index created.")
        with zipfile.ZipFile(handle) as z:
            prefix = "ECC-" + CATALOG["revision"] + "/"
            files = [entry.filename for entry in z.infolist() if not entry.is_dir()]
            if len(files) != CATALOG["files"] or len(set(files)) != len(files):
                raise ValueError("Unexpected number of files")
            if any(not k.startswith(prefix) or "\\" in k or ".." in PurePosixPath(k).parts for k in files):
                raise ValueError("Unexpected archive path")
            if not {prefix + g["path"] for g in CATALOG["guides"]}.issubset(files):
                raise ValueError("Missing catalog source")
            target.parent.mkdir(exist_ok=True, parents=True)
            target.touch(exist_ok=False)
            try:
                with closing(sqlite3.connect(target)) as conn, conn:
                    conn.execute("CREATE VIRTUAL TABLE docs USING fts5(path, body, tokenize='unicode61')")
                    conn.execute("CREATE TABLE snapshot(revision TEXT)")
                    conn.execute("INSERT INTO snapshot VALUES(?)", (CATALOG["revision"],))
                    for path in files:
                        raw = z.read(path)
                        try:
                            body = raw.decode("utf8") if b"\0" not in raw else ""
                        except UnicodeDecodeError:
                            body = ""
                        conn.execute("INSERT INTO docs VALUES(?,?)", (path[len(prefix):], body))
                    count = conn.execute("SELECT count(*) FROM docs WHERE body != ''").fetchone()[0]
                    if count != CATALOG["text_files"] or conn.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                        raise ValueError("Incomplete index")
            except BaseException:
                target.unlink(missing_ok=True)
                raise
    print(f"Indexed {len(files):,} paths and {count:,} text files in {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=DEFAULT)
    args = parser.parse_args()
    try:
        build(args.archive, args.output)
    except (OSError, ValueError, sqlite3.Error, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
