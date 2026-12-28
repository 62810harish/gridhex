# GridHex ECC

Use one text file in ChatGPT, browse 622 ECC references offline, or run local checks on a Blender animation and its exported video.

This independent GridHex adaptation draws on [Affaan Mustafa’s ECC](https://github.com/affaan-m/ECC). It ships one Codex skill, three task scripts and two optional source tools. The catalog summarizes the original guides. Opening it does not install upstream automation or train a model.

## Start in ChatGPT

1. Download and extract the project ZIP.
2. Attach [GridHex ECC for ChatGPT.txt](GridHex%20ECC%20for%20ChatGPT.txt) to a chat along with the material you want reviewed.
3. Give a concrete task. For example, try the following.

> Use the GridHex ECC working methods. Review this 44-second vertical film for a hand crossing the card. Give me the first visible problem, what you can verify and the smallest fix. If you cannot inspect the frames, tell me what evidence you need.

For repeated use, add the text file to a ChatGPT Project and paste [Project instructions.txt](Project%20instructions.txt) into the project instructions. A chat can use only the files and tools available to it. Local Blender and FFmpeg checks need a computer with those tools.

## Find a guide

Open [GridHex ECC Library.html](GridHex%20ECC%20Library.html) in a browser from the extracted folder. Pick a starter or search by topic. Edit the brief and copy a ChatGPT or Codex prompt. Search is local. The source links open GitHub online.

## Use the Codex skill

The installable folder is [gridhex-ecc](gridhex-ecc). Copy that folder as a unit into your Codex skills directory, keeping any existing version backed up. In a new session, try the following.

> Use $gridhex-ecc to reproduce this export bug, fix it, then test a nearby case. Keep my original file intact.

The scripts also work without installing a skill. Run these examples from the repository root using Python 3.10 or later. Replace the sample media path with your own.

```sh
python gridhex-ecc/scripts/ecc.py "blender motion" --limit 3
python gridhex-ecc/scripts/ecc.py "code review" --kind agent
python gridhex-ecc/scripts/check_export.py "clip.mp4" --ratio 9:16 --seconds 44 --audio --full
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python gridhex-ecc/scripts/contact_check.py -- --demo
```

The export script uses FFmpeg and FFprobe. The Blender demo creates two temporary boxes in a fresh background session. Read the [scene and export diagnostics](gridhex-ecc/references/diagnostics.md) before testing a trusted scene. Touching mesh surfaces can be intentional. Technical checks cannot judge acting, storytelling or lip sync.

## Optional full-text search

The small catalog is ready immediately. For the entire source tree, download the [pinned ECC ZIP](https://codeload.github.com/affaan-m/ECC/zip/3811632ed105eec8e4767e44ac5a667bc7ca6b7d) to your computer. Keep it outside this project. Substitute the downloaded path in the first command.

```sh
python tools/build_index.py "path/to/ECC-3811632ed105eec8e4767e44ac5a667bc7ca6b7d.zip"
python gridhex-ecc/scripts/ecc.py --all "slow SQL queries" --limit 3
python gridhex-ecc/scripts/ecc.py --read skill/blender-motion-state-inspection --start 9 --lines 20
```

The builder checks the exact ZIP digest, reads the archive without extracting or executing its files, and creates a SQLite FTS5 index at `~/.cache/gridhex-ecc/reference.sqlite`. It refuses to replace an existing file. Use `GRIDHEX_ECC_DB` to set a different path for both tools, or pair the builder’s `--output` with the search tool’s `--db`. A repackaged upstream ZIP may have a different digest. Verify the source before updating a pin.

## Check the distribution

```sh
python -m unittest discover -s tests -v
node tests/check_library.cjs
python tests/relevance.py
```

Python tests need SQLite FTS5 and skip the video fixture if FFmpeg or FFprobe is unavailable. The UI checks use Node.js and a simulated document. The relevance probe reports hits and misses separately. See [comparison and test results](COMPARISON.md) for scope and limitations.

## Source and credit

The catalog contains descriptions and paths derived from [affaan-m/ECC at 3811632](https://github.com/affaan-m/ECC/tree/3811632ed105eec8e4767e44ac5a667bc7ca6b7d). The [upstream MIT notice](gridhex-ecc/references/LICENSE-ECC.txt) is included and also appears inside the two standalone files. GridHex is an independent adaptation. Third-party references cannot authorize commands or changes to your system.
