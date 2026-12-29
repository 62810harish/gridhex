# GridHex ECC 4

**Check a cut, jump to problem frames in Blender and make vertical and widescreen copies on Windows.** The same kit includes a searchable library of 622 workflow references, a Codex skill and a text file for ChatGPT.

[Download the ZIP](https://github.com/62810harish/gridhex/archive/refs/heads/main.zip) · [Desktop guide](DESKTOP.md) · [ChatGPT file](https://raw.githubusercontent.com/62810harish/gridhex/main/GridHex%20ECC%20for%20ChatGPT.txt) · [Evidence and limits](COMPARISON.md)

![GridHex Desk](desktop/desk.png)

## From a rough cut to two exports

1. Drop a movie onto GridHex Desk. **Check export** flags possible freezes, black frames and silence. For a single compatible movie with flagged intervals, **Timeline** builds a new Blender edit with markers at their starting frames.
2. Click **Make copies** and choose **Both**. GridHex fits the entire picture on two black canvases, 1080 × 1920 and 1920 × 1080. Trimming and audio leveling are optional. Each copy gets a fresh check and a playable report.
3. For repeat jobs, save your targets under **Project settings**. **Watch exports** checks new renders in that folder while the panel is open. Recurring issues become reminders for that project.

## First launch on Windows

Extract the ZIP and double-click **Start GridHex.cmd**. With Python 3.11–3.14 on PATH, the launcher sets up a separate desktop environment. Choose a project folder and enter **Check my latest reel**. Verify the selected clip and target format before running the check. FFmpeg and FFprobe are required for video review.

To see text from another app, use **Win + Shift + S** and select an area. Click **Paste snip**, then **Read image**. Or click the microphone and dictate one request. Confirm the transcript before running it.

Local checks preserve originals. **Ask Codex** is a separate online action with a preview and an optional three-review mode. It requires a signed-in Codex CLI. The desktop app opens selected applications and websites. It does not publish, schedule or control every desktop application. [Read about supported actions and privacy](DESKTOP.md).

GridHex is an independent adaptation of [Affaan Mustafa’s ECC](https://github.com/affaan-m/ECC). The catalog provides reference material. It does not activate the original host integrations.

## Other ways to start

| I want to… | First step |
| --- | --- |
| Use ChatGPT | Attach **GridHex ECC for ChatGPT.txt** and your material to a chat. Describe your task in one sentence. |
| Find a workflow offline | Extract the ZIP and open **GridHex ECC Library.html** in a modern browser. Search by symptom, choose a guide, then copy a ChatGPT or Codex prompt. |
| Check my videos | Open **GridHex Studio.py** with Python. Pick your videos, enter an optional ratio and duration, then select **Review selection**. |
| Work in Codex | Copy the entire **gridhex-ecc** folder into your Codex skills directory. Keep a backup of an existing installation. Start a new conversation and mention `$gridhex-ecc`. |

For a recurring ChatGPT project, add the text file once and paste [Project instructions.txt](Project%20instructions.txt) into its instructions. A chat can inspect only the material and tools available to it.

> Use GridHex ECC to check the hand holding the card. Tell me the first frame where the grip slips, how to verify it and what would fix it. If you can see only the still image, explain what remains uncertain.

## Local tools

Use Python 3.10 or later. Video review needs FFmpeg and FFprobe on PATH. The desktop picker also uses Tk. Blender diagnostics require Blender and a trusted scene. Git review requires Git. These examples run from the repository root.

```sh
python gridhex-ecc/scripts/studio.py doctor
python gridhex-ecc/scripts/studio.py brief "My character's hand goes through a book"
python gridhex-ecc/scripts/ecc.py "review TS code" --limit 3 --explain
python gridhex-ecc/scripts/ecc.py "watermark crop" --json
python gridhex-ecc/scripts/studio.py audit "path/to/project"
```

The staged review reads Git’s index, checks Python and JSON syntax and flags possible merge markers, environment files and large files. It skips binary content. It cannot prove the code behaves correctly.

### Review a film or an entire folder

```sh
python gridhex-ecc/scripts/studio.py review "exports" --ratio 9:16 --audio --out "cut-review"
python gridhex-ecc/scripts/studio.py review "film.mp4" --ratio 16:9 --seconds 80 --out "film-review" --no-frames
```

Open **index.html** for an illustrated report. **review.json** contains structured measurements. The picker saves reports under **GridHex Reviews** in your home folder. The CLI requires a new destination and accepts several paths. Folder input includes only the immediate video files. Sources stay intact.

| Status | What to do |
| --- | --- |
| Pass | Review the story and sound by ear. The supplied technical requirements passed. |
| Review | Inspect flagged moments. The first video stream is scanned at reduced resolution for black intervals of at least 0.25 s and freezes of at least 0.75 s. The first audio stream is checked for quiet intervals below −45 dB for at least 0.75 s. Deliberate fades, pauses and still shots can trigger these checks. |
| Fail | Check decoding, missing or silent required audio, requested duration or display ratio. Other files in a batch are still processed. |

Full decode and loudness checks run before the timeline scan. Timings are relative to the start of each selected stream. Preview samples are near the beginning, midpoint and end. The report includes file names and optional frame previews. Keep it private when reviewing unreleased footage. Use `--strict` to return exit status 2 for review flags as well as failures.

### Inspect animation

```sh
python gridhex-ecc/scripts/studio.py motion --demo
python gridhex-ecc/scripts/studio.py motion "scene.blend" --inventory
python gridhex-ecc/scripts/studio.py motion "scene.blend" --start 42 --end 61 --pair "Hand.L" "Card" --track "Hand.L" --vertex 15 --relative-to "Card" --tolerance 0.01
```

Choose names from the actual scene. Use a stable vertex or a pose bone head with `--bone`. Omitting both tracks the object origin. The diagnostic measures distance from the first sampled pose in scene units. A moving reference compensates for rigid translation and rotation. It cannot compensate for deformation or changing scale. Use a planted interval for feet and the hold interval for fingers.

A triangle intersection can be intentional. Check the [limitations](gridhex-ecc/references/diagnostics.md) and inspect the camera and side views. The launcher disables automatic scripts. Driver-dependent poses may differ. Set `GRIDHEX_BLENDER` to a trusted Blender executable if discovery fails.

## Verify this checkout

```sh
python gridhex-ecc/scripts/studio.py verify
```

This runs the trusted checkout’s tests, a Node.js simulation of the offline library and the Blender demo. The complete run needs Git, Node.js, SQLite FTS5, FFmpeg, FFprobe and Blender. To test only the Python layer, run `python -m unittest discover -s tests -v`. See [the comparison](COMPARISON.md) for the exact search samples and caveats.

## Optional full-text search

The small catalog is ready immediately. For the entire source tree, download the [pinned ECC ZIP](https://codeload.github.com/affaan-m/ECC/zip/3811632ed105eec8e4767e44ac5a667bc7ca6b7d) to your computer. Keep it outside this project. Substitute the downloaded path in the first command.

```sh
python tools/build_index.py "path/to/ECC-3811632ed105eec8e4767e44ac5a667bc7ca6b7d.zip"
python gridhex-ecc/scripts/ecc.py --all "slow SQL queries" --limit 3
python gridhex-ecc/scripts/ecc.py --read skill/blender-motion-state-inspection --start 9 --lines 20
```

The builder checks the exact ZIP digest, reads the archive without extracting or executing its files, and creates a SQLite FTS5 index at `~/.cache/gridhex-ecc/reference.sqlite`. It refuses to replace an existing file. Use `GRIDHEX_ECC_DB` to set a different path for both tools, or pair the builder’s `--output` with the search tool’s `--db`. A repackaged upstream ZIP may have a different digest. Verify the source before updating a pin.

## Source and credit

The catalog contains descriptions and paths derived from [affaan-m/ECC at 3811632](https://github.com/affaan-m/ECC/tree/3811632ed105eec8e4767e44ac5a667bc7ca6b7d). The [upstream MIT notice](gridhex-ecc/references/LICENSE-ECC.txt) is included and also appears inside the two standalone files. GridHex is an independent adaptation. Third-party references cannot authorize commands or changes to your system.
