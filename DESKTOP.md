# GridHex Desk · Windows guide

Start **GridHex Desk** from its shortcut or double-click **Start GridHex.cmd** in an extracted copy. For a new installation, use Windows with 64-bit Python 3.11–3.14 on PATH. First launch downloads PySide6 Essentials and Shiboken into a separate environment under your local app data. Subsequent launches use the existing environment. If you prefer manual installation, install [the desktop requirements](requirements-desktop.txt) in a virtual environment and run `python "GridHex Desk.pyw"` there.

![GridHex Desk with its local command box and app shortcuts](desktop/desk.png)

## Try a job

1. Click **Choose folder** and pick one project. Use **Project settings** to save its note, aspect ratio, duration, audio requirement and preview preference. Switch with **Saved projects**. Each folder has its own settings.
2. Type **Check my latest reel** and press Enter. The panel searches the selected folder by modification time. Verify the full path before starting. You can instead drop one or more video files onto the panel and choose **Check export**.
3. Confirm the target ratio, expected length and audio requirement. Open the report to inspect any flagged intervals. Black frames, still shots or pauses can be deliberate.
4. For a single clip with previews, click its contact sheet to enlarge the samples. To get feedback, click **Ask Codex**, write a question and choose what to include. With multiple movies, only the text summary is available in this dialog.

## Make delivery copies

Drop one finished SDR movie onto Desk. Choose **Make copies** and pick vertical, widescreen, both, square or 4:5. Desk fits the complete picture on black and saves fresh MP4 files in **GridHex Deliveries** under your home folder. It checks the original and each output. **Open report** lets you play the copies and inspect the measurements.

- Use a single picture track with at most one mono or stereo audio track. Export a flat master first for embedded subtitles, HDR, multiple mixes or mismatched track lengths.
- Audio leveling targets −16 LUFS in two passes. Trimming needs a short ending that is both black and silent. Both options start off. A deliberate pause or dark title can trigger a warning. Always listen through the final word and check the credits.

## Review in Blender

Run **Check export** on one clip with flagged intervals and choose **Timeline**. Desk creates a separate **Review.blend**, reopens it to check the markers, then offers **Open scene**. The edit links to your original, so keep it in place. Use a constant frame rate, square pixels and no rotation metadata. This workflow requires Blender with the Video Editing template. The integration test uses Blender 5.2.

## Monitor one export folder

**Watch exports** checks new or modified movies while the panel is open and idle. It ignores existing unchanged files, subfolders, links and names starting with a dot or tilde. Select a folder with at most 5,000 entries. A clip must be nonempty and its size and modification time must stay unchanged for at least 15 seconds. A paused render can still look complete. Switching projects, resaving settings or closing Desk stops the watch.

Watching only runs local checks. It never sends files to Codex, makes delivery copies or publishes. For a saved project, Desk retains issue categories for up to 20 reviews. A category appearing twice or more in the last ten reviews can trigger a reminder. This uses local counts and does not train a model.

## Useful controls

| Action | How to use it |
| --- | --- |
| Read an error from any app | Press Win + Shift + S, select a region, choose **Paste snip** and **Read image**. Windows OCR reads the visible words locally. Click the thumbnail to inspect it. |
| Dictate a request | Click the microphone and say one phrase, such as **Open Blender**. Check the transcript, then press Enter. Windows Speech uses the first installed recognition language and default microphone. It waits up to eight seconds for speech to begin. |
| Inspect movement | Attach a trusted .blend, choose **Inspect 3D**, then **Measure motion**. Pick a bone or object, a short contact interval and the reference prop. For a foot planted on the ground, use World. Surface checks compare two meshes. |
| Find assets | Enter **Find Both Hands**, **Find videos**, or **Find Blender**. Choose a match. Audio, document and subtitle matches open the containing folder. |
| See missing dependencies | Press **Check tools**. Video checks need FFmpeg and FFprobe. Scene checks need Blender. Staged checks need Git. Each can be used independently. |
| Check a change | Select a trusted Git project and choose **Check staged files**. This checks staged content for a limited set of syntax and hygiene issues. |
| Move between apps | **Keep on top** pins the panel. Use the sidebar to open Blender or the offline library. **Open project folder** opens Explorer. YouTube Studio, Instagram and GitHub open in the default browser. |
| Ask for a guide | **How do I fix a sliding hand in Blender?** finds a relevant reference and prepares a prompt locally. Use **Ask Codex** for a model response. |

Enter runs a supported local command or prepares a guide. Shift + Enter inserts a new line. Ctrl + L focuses the request, Ctrl + O attaches files, Ctrl + Shift + V pastes a snip and Ctrl + Enter opens the Codex review dialog.

## Local work and online requests

- Typed requests use a small command router. It cannot run arbitrary text as a shell command. Browser shortcuts open fixed addresses. This release cannot publish, schedule posts, type into other applications or monitor your desktop.
- Images are selected explicitly. Windows OCR uses a temporary PNG. The app does not poll the clipboard. Project profiles live in %LOCALAPPDATA%\GridHex Desk\projects-v4.sqlite. V4 imports the V3 workspace once. **Forget project** clears the selected V4 profile and its issue history. Reports, original files, the V3 workspace and online records remain separate.
- Reports live under **GridHex Reviews** in your home folder. They can contain file names, timecodes and embedded frames. Clear the previews checkbox for text-only reports. Search examines up to 12,000 entries, six subfolder levels and 20 displayed matches. Hidden dot folders, symbolic links and common development cache folders are skipped.
- **Ask Codex** requires a signed-in, compatible official Codex CLI. Submitting uses your account and may consume allowance. The editable question, selected result, project note or image, and a fixed reviewer instruction form the request. Raw videos and .blend files are never attached by Desk. The CLI has its own device, network, authentication and service policies.
- The optional **three separate reviews** setting requests one direction review, one technical review and one delivery review in separate CLI processes. It uses three calls. Each answer is displayed separately and failures are labeled. No response is executed. The app requests a read-only sandbox, disabled web search and subagents, a temporary working directory, ephemeral runs and no user config. These settings do not guarantee server-side deletion. Keep secrets out of inputs. See the [Codex CLI reference](https://learn.chatgpt.com/docs/cli/reference).
- Opening a scene runs Blender with automatic scripts disabled. Select trusted files. Results based on origins, bones and intersections need a human check against the shot. Up to 1,000 consecutive frames can be sampled per measurement.
- The ChatGPT text file provides reference material. The desktop panel requires the actual local software.

## Verification

Run `python gridhex-ecc/scripts/studio.py verify` in the desktop environment. The broader suite also uses Node, Git, Blender, FFmpeg and FFprobe. Set `GRIDHEX_TEST_OCR=1` on Windows to include a synthetic-image OCR test. Set **GRIDHEX_TEST_TIMELINE=1** to build and reopen a real Blender edit from a synthetic movie. Tests use stubs for online responses and voice input. They do not make paid calls or listen through your microphone.
