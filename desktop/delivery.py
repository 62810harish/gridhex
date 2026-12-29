"""Make new, verifiable SDR social copies. Originals and previous reports are never replaced."""
from datetime import datetime
from fractions import Fraction
from html import escape
from pathlib import Path
import json
import math
import os
import shutil
import subprocess

from . import core

SIZES = {"9:16": (1080,1920), "16:9": (1920,1080), "4:5": (1080,1350), "1:1": (1080,1080)}
PRESETS = ("9:16", "16:9", "Both", "4:5", "1:1")
BASE = Path.home() / "GridHex Deliveries"


def measure_tail(row):
    """Suggest a trim only for overlapping black and silent intervals reaching the actual end."""
    seconds = row.get("seconds") or 0
    try:
        margin = min(.11,1.25/float(Fraction(row["fps"])))
    except (ZeroDivisionError, ValueError, TypeError, KeyError):
        margin = .05
    stops = {}
    for event in row.get("events", []):
        if event["kind"] in ("silence", "black") and (event["end"] is None or event["end"] >= seconds-margin):
            stops[event["kind"]] = event["start"]
    if len(stops) != 2:
        return None
    cut = max(stops.values())
    return cut if 1 <= cut <= seconds-.5 and seconds-cut <= min(4.0, seconds*.33) else None


def geometry(dar, canvas):
    """Use the display ratio rather than coded dimensions. Leave all four picture edges visible."""
    ratio = Fraction(dar.replace(":", "/"))
    if not 0 < ratio < 100:
        raise ValueError("Invalid display ratio.")
    w,h = SIZES[canvas]
    if ratio > Fraction(w,h):
        picture = w, 2*round(w/ratio/2)
    else:
        picture = 2*round(h*ratio/2), h
    x,y = picture
    if x < 2 or y < 2:
        raise ValueError("The source is too narrow for this format.")
    return f"scale={x}:{y}:flags=lanczos,setsar=1,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:black"


def sound_filter(path, stop):
    """Two-pass normalization. Skip unmeasurable input instead of boosting silence."""
    specification = "loudnorm=I=-16:TP=-1.5:LRA=11"
    args = ["ffmpeg","-hide_banner","-nostdin","-nostats","-i",str(path),"-map","0:a:0",
            "-af",f"atrim=end={stop:.6f},{specification}:print_format=json","-f","null",os.devnull]
    r = subprocess.run(args,stdin=subprocess.DEVNULL,capture_output=True,timeout=1200,
                       creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    log = r.stderr.decode("utf8","replace")
    if r.returncode or "{" not in log:
        raise ValueError("Could not measure the audio for leveling.")
    vals = json.loads(log[log.rindex("{"):log.rindex("}")+1])
    pairs = dict(measured_I="input_i", measured_TP="input_tp", measured_LRA="input_lra",
                 measured_thresh="input_thresh", offset="target_offset")
    if not all(math.isfinite(float(vals[k])) for k in pairs.values()):
        raise ValueError("No measurable loudness. Turn off leveling and inspect the audio.")
    values = ":".join(f"{key}={float(vals[v])}" for key,v in pairs.items())
    return f"{specification}:{values}:linear=true,aresample=48000"


def validate_input(path, row):
    if row.get("decode") != "passed" or not row.get("seconds"):
        raise ValueError("This movie could not be decoded. Check the input report first.")
    streams = json.loads(core.process(["ffprobe","-v","error","-show_streams","-of","json",path]))["streams"]
    videos = [s for s in streams if s["codec_type"]=="video" and not s.get("disposition",{}).get("attached_pic")]
    audios = [s for s in streams if s["codec_type"]=="audio"]
    if len(videos)!=1 or len(audios)>1 or any(s["codec_type"]=="subtitle" for s in streams):
        raise ValueError("Choose a single video with at most one audio track and no embedded subtitles.")
    if videos[0].get("color_transfer") in ("smpte2084","arib-std-b67") or videos[0].get("color_primaries")=="bt2020":
        raise ValueError("Export an SDR master first. This workflow does not tone-map HDR.")
    if audios:
        if audios[0].get("channels",0)>2:
            raise ValueError("Use a mono or stereo audio master.")
        start = lambda s: float(s.get("start_time",0))
        if abs(start(videos[0])-start(audios[0]))>.1 or abs(row.get("audio_minus_video_s",0))>.15:
            raise ValueError("Audio and video timing differ. Check sync before creating a copy.")
    return bool(audios)


def stats(result):
    return json.loads(result.report.with_name("review.json").read_text(encoding="utf8"))["files"][0]


def overview(folder, rows):
    parts = ['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GridHex · Delivery review</title><style>
body{background:#111418;color:#f6f5f2;max-width:960px;margin:50px auto;padding:0 24px;font:16px/1.55 system-ui}
small{letter-spacing:.15em;color:#fe8454;font-weight:700}h1{font-size:40px;line-height:1.05;letter-spacing:-.04em}
section{margin:22px 0;padding:20px;border:1px solid #383c45;border-radius:14px;background:#1b1e23}
p{color:#d5d9df;white-space:pre-wrap;overflow-wrap:anywhere}a{color:#ff9d6e;margin-right:22px}
video{width:100%;max-height:440px;display:block;margin:16px 0;background:#08090b}
</style><main><small>GRIDHEX &nbsp; / &nbsp; DELIVERY</small><h1>Review your copies</h1>
<p>Open a check for its timeline. Play the last spoken word and check the first and last shots before publishing.</p>''']
    for title, result, file, status in rows:
        link = result.report.relative_to(folder).as_posix()
        parts.append(f'<section><h2>{escape(title)}</h2><p>{escape(status)}</p>')
        if file:
            parts.append(f'<video controls preload="metadata" src="{file.name}"></video>')
        parts.append(f'<p>{escape(result.text)}</p><a href="{escape(link)}">Open detailed check</a></section>')
    parts.append("</main></html>")
    target = folder/"index.html"
    target.write_text("".join(parts),encoding="utf8")
    return target


def deliver(path, preset, normalize=False, trim=False, previews=True, base=BASE, progress=None):
    def say(text):
        if progress:
            progress(text)

    path = Path(path).resolve(strict=True)
    if not path.is_file() or path.suffix.lower() not in core.MOVIES or preset not in PRESETS:
        raise ValueError("Select a supported movie and delivery format.")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise ValueError("FFmpeg and FFprobe are needed for delivery.")
    canvases = ["9:16","16:9"] if preset=="Both" else [preset]
    original = path.stat()
    folder = Path(base)/datetime.now().strftime("%Y-%m-%d %H-%M-%S-%f")
    folder.mkdir(parents=True,exist_ok=False)
    say("Checking source picture and sound")
    before = core.review([path],base=folder/"Source",audio=False,previews=previews)
    row = stats(before)
    audio = validate_input(path,row)
    cut = measure_tail(row) if trim and audio else None
    duration = cut if cut is not None else row["seconds"]
    actions = ["Source kept intact."]
    if cut:
        actions.append(f"Copies end at {cut:.3f} s. Removed {row['seconds']-cut:.3f} s of black and silent tail.")
    elif trim:
        actions.append("No qualifying tail found. Duration preserved.")
    if normalize and not audio:
        raise ValueError("This source has no audio. Disable leveling for a silent video.")
    mix = sound_filter(path,duration) if normalize else None
    if mix:
        actions.append("Applied two-pass leveling toward −16 LUFS.")
    if not audio:
        actions.append("Source has no audio. Copies are silent.")
    rows = [("Original",before,None,"\n".join(actions))]
    output, warnings = [], []
    for idx,canvas in enumerate(canvases,1):
        say(f"{idx}/{len(canvases)}   ·   Encoding {canvas}")
        name = "GridHex-"+canvas.replace(":","x")
        target = folder/(name+".mp4")
        partial = folder/(name+".partial.mp4")
        args = ["ffmpeg","-nostdin","-n","-v","error","-xerror","-i",path,
                "-map","0:V:0","-map","0:a:0?","-map_metadata","-1","-map_chapters","-1",
                "-vf",geometry(row["display_aspect"],canvas),"-c:v","libx264","-pix_fmt","yuv420p",
                "-crf","17","-preset","fast","-movflags","+faststart"]
        if cut:
            args.extend(["-t",f"{cut:.6f}"])
        if mix:
            args.extend(["-af",mix])
        if audio:
            args.extend(["-c:a","aac","-b:a","192k"])
        args.append(partial)
        core.process(args,timeout=7200)
        if partial.stat().st_size < 32:
            raise ValueError("Encoder did not produce a movie.")
        if target.exists():
            raise ValueError("Delivery destination already exists.")
        partial.rename(target)
        say(f"{idx}/{len(canvases)}   ·   Verifying {canvas}")
        result = core.review([target],aspect=canvas,seconds=duration,audio=audio,previews=previews,
                             base=folder/("Check-"+name))
        after = stats(result)
        flags = []
        if after.get("state")!="pass":
            flags.append("Check the flagged intervals or failed requirements.")
        if after.get("encoded_size")!=list(SIZES[canvas]):
            flags.append("Unexpected encoded dimensions.")
        if mix:
            level = float(after.get("lufs_i","-inf"))
            peak = float(after.get("true_peak_dbtp","inf"))
            if not math.isfinite(level) or not math.isfinite(peak) or abs(level+16)>1 or peak > -1:
                flags.append("Check the measured mix against the target.")
        summary = " ".join(flags) or "Automatic checks passed."
        rows.append((canvas,result,target,summary))
        if flags:
            warnings.append(canvas)
        output.append(f"{canvas}   ·   {after.get('seconds','?')} s   ·   {after.get('lufs_i','—')} LUFS\n{summary}")
    end = path.stat()
    if original.st_size != end.st_size or original.st_mtime_ns != end.st_mtime_ns:
        raise ValueError("The source changed during encoding. Inspect the copies and run again.")
    report = overview(folder,rows)
    return core.Result("Check "+", ".join(warnings) if warnings else "Copies verified",
                       "\n".join(actions)+"\n\n"+"\n\n".join(output)+"\n\n"+str(folder),
                       report=report,samples=rows[1][1].samples if len(rows)==2 else ())


def marker_list(row):
    fps = Fraction(row["fps"])
    seen = {}
    for event in row["events"]:
        frame = 1+round(event["start"]*fps)
        seen.setdefault(frame,set()).add(event["kind"])
    if len(seen)>1000:
        raise ValueError("Over 1,000 cues. Choose a shorter clip for a readable timeline.")
    return [[n, " + ".join(sorted(seen[n])).upper()+f"  {(n-1)/float(fps):.2f}s"] for n in sorted(seen)]


def timeline(path, row, signature, base=BASE):
    from .projects import Watch
    if Watch.signature(path)!=signature:
        raise ValueError("The clip changed since the review. Check the export again.")
    import sys
    if str(core.SCRIPTS) not in sys.path:
        sys.path.insert(0,str(core.SCRIPTS))
    from studio import get_blender
    exe = get_blender()
    if not exe:
        raise ValueError("Install Blender with its Video Editing template.")
    validate_input(path, row)
    meta = json.loads(core.process(["ffprobe","-v","error","-select_streams","V:0",
                                    "-show_streams","-of","json",path]))["streams"][0]
    if (row["rotation"] or meta.get("sample_aspect_ratio","1:1") not in ("1:1","N/A")
            or Fraction(meta["r_frame_rate"])!=Fraction(row["fps"])):
        raise ValueError("Use a constant-rate, square-pixel master without rotation metadata.")
    data = {key:row[key] for key in ("fps","encoded_size","seconds","audio_streams")}
    data["markers"] = marker_list(row)
    folder = Path(base)/("Review "+datetime.now().strftime("%Y-%m-%d %H-%M-%S-%f"))
    folder.mkdir(parents=True,exist_ok=False)
    spec = folder/"markers.json"
    dest = folder/"Review.blend"
    spec.write_text(json.dumps(data,indent=2),encoding="utf8")
    result = core.process([exe,"--background","--factory-startup","--app-template","Video_Editing",
                           "--disable-autoexec","--python-exit-code","1","--python",
                           core.ROOT/"desktop/blender_markers.py","--",path,spec,dest])
    lines = [s for s in result.splitlines() if s.startswith("GRIDHEX_MARKERS ")]
    if len(lines)!=1 or not dest.is_file() or Watch.signature(path)!=signature:
        raise ValueError("The linked scene could not be verified. Check the source again.")
    details = json.loads(lines[0].split(" ",1)[1])
    return dest,details
