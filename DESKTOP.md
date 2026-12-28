# GridHex Desk · Windows guide

Start **GridHex Desk** from its shortcut or double-click **Start GridHex.cmd** in an extracted copy. For a new installation, use Windows with 64-bit Python 3.11–3.14 on PATH. First launch downloads PySide6 Essentials and Shiboken into a separate environment under your local app data. Subsequent launches use the existing environment. If you prefer manual installation, install [the desktop requirements](requirements-desktop.txt) in a virtual environment and run `python "GridHex Desk.pyw"` there.

![GridHex Desk with its local command box and app shortcuts](desktop/desk.png)

## Try a job

1. Click **Choose folder** and pick one project. Click **Project notes** to remember the folder and delivery requirements on this PC. Saving a different project replaces that single saved record.
2. Type **Check my latest reel** and press Enter. The panel searches the selected folder by modification time. Verify the full path before starting. You can instead drop one or more video files onto the panel and choose **Check export**.
3. Confirm the target ratio, expected length and audio requirement. Open the report to inspect any flagged intervals. Black frames, still shots or pauses can be deliberate.
4. For a single clip with previews, click its contact sheet to enlarge the samples. To get feedback, click **Ask Codex**, write a question and choose what to include. With multiple movies, only the text summary is available in this dialog.

## Useful controls

| Action | How to use it |
| --- | --- |
| Read an error from any app | Press Win + Shift + S, select a region, choose **Paste snip** and **Read image**. Windows OCR reads the visible words locally. Click the thumbnail to inspect it. |
| Dictate a request | Click the microphone and say one phrase, such as **Open Blender**. Check the transcript, then press Enter. Windows Speech uses the first installed recognition language and default microphone. It waits up to eight seconds for speech to begin. |
| Inspect movement | Attach a trusted .blend, choose **Inspect scene**, then **Measure motion**. Pick a bone or object, a short contact interval and the reference prop. For a foot planted on the ground, use World. Surface checks compare two meshes. |
| Find assets | Enter **Find Both Hands**, **Find videos**, or **Find Blender**. Choose a match. Audio, document and subtitle matches open the containing folder. |
| See missing dependencies | Press **Check tools**. Video checks need FFmpeg and FFprobe. Scene checks need Blender. Staged checks need Git. Each can be used independently. |
| Check a change | Select a trusted Git project and choose **Check staged files**. This checks staged content for a limited set of syntax and hygiene issues. |
| Move between apps | **Keep on top** pins the panel. Use the sidebar to open Blender or the offline library. **Open project folder** opens Explorer. YouTube Studio, Instagram and GitHub open in the default browser. |
| Ask for a guide | **How do I fix a sliding hand in Blender?** finds a relevant reference and prepares a prompt locally. Use **Ask Codex** for a model response. |

Enter runs a supported local command or prepares a guide. Shift + Enter inserts a new line. Ctrl + L focuses the request, Ctrl + O attaches files, Ctrl + Shift + V pastes a snip and Ctrl + Enter opens the Codex review dialog.

## Local work and online requests

- Typed requests use a small command router. It cannot run arbitrary text as a shell command. Browser shortcuts open fixed addresses. This release cannot publish, schedule posts, type into other applications or monitor your desktop.
- Images are selected explicitly. Windows OCR uses a temporary PNG. The app does not poll the clipboard. **Forget project** removes the remembered folder and note from the local GridHex Desk workspace file. This does not delete reports, source files or online records.
- Reports live under **GridHex Reviews** in your home folder. They can contain file names, timecodes and embedded frames. Clear the previews checkbox for text-only reports. Search examines up to 12,000 entries, six subfolder levels and 20 displayed matches. Hidden dot folders, symbolic links and common development cache folders are skipped.
- **Ask Codex** requires a signed-in, compatible official Codex CLI. Submitting uses your account and may consume allowance. The editable question, selected result, project note or image, and a fixed reviewer instruction form the request. Raw videos and .blend files are never attached by Desk. The CLI has its own device, network, authentication and service policies.
- The optional **three separate reviews** setting requests one direction review, one technical review and one delivery review in separate CLI processes. It uses three calls. Each answer is displayed separately and failures are labeled. No response is executed. The app requests a read-only sandbox, disabled web search and subagents, a temporary working directory, ephemeral runs and no user config. These settings do not guarantee server-side deletion. Keep secrets out of inputs. See the [Codex CLI reference](https://learn.chatgpt.com/docs/cli/reference).
- Opening a scene runs Blender with automatic scripts disabled. Select trusted files. Results based on origins, bones and intersections need a human check against the shot. Up to 1,000 consecutive frames can be sampled per measurement.
- The ChatGPT text file provides reference material. The desktop panel requires the actual local software.

## Verification

Run `python gridhex-ecc/scripts/studio.py verify` in the desktop environment. The broader suite also uses Node, Git, Blender, FFmpeg and FFprobe. Set `GRIDHEX_TEST_OCR=1` on Windows to include a synthetic-image OCR test. Tests use stubs for online responses and voice input. They do not make paid calls or listen through your microphone.
