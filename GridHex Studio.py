"""Run with Python 3 and Tk. Choose local movies, then open the report from the result screen."""
from datetime import datetime
from pathlib import Path
import json
import math
import queue
import subprocess
import sys
import threading
import webbrowser

ROOT = Path(__file__).resolve().parent
STUDIO = ROOT / "gridhex-ecc/scripts/studio.py"


def command(paths, folder, ratio, seconds, audio, frames):
    if not paths:
        raise ValueError("Choose at least one video.")
    cmd = [sys.executable, str(STUDIO), "review", *[str(Path(f).resolve()) for f in paths],
           "--out", str(folder)]
    if ratio != "Any":
        cmd.extend(["--ratio", ratio])
    if seconds.strip():
        value = float(seconds)
        if not math.isfinite(value) or value <= 0:
            raise ValueError("Enter a positive number of seconds or leave it blank.")
        cmd.extend(["--seconds", str(value)])
    if audio:
        cmd.append("--audio")
    if not frames:
        cmd.append("--no-frames")
    return cmd


def work(cmd, folder, events):
    try:
        with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              encoding="utf8", errors="replace") as proc:
            lines = []
            for line in proc.stdout:
                message = line.strip()
                if message:
                    lines.append(message)
                    events.put(("status", message))
            rc = proc.wait()
        if rc not in (0,2) or not (folder / "review.json").is_file():
            raise ValueError(lines[-1] if lines else "Review did not finish.")
        rows = json.loads((folder/"review.json").read_text(encoding="utf8"))["files"]
        events.put(("complete", (folder, [sum(r["state"] == state for r in rows)
                                         for state in ("pass","review","fail")])))
    except (OSError, ValueError, KeyError) as exc:
        events.put(("error", str(exc)))


def main():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    app = tk.Tk()
    app.title("GridHex ECC 3  /  Cut review")
    dark, card, ink, muted, accent = "#111316", "#202329", "#faf7ef", "#b4bbc3", "#ff8052"
    app.configure(bg=dark)
    app.minsize(570,510)
    app.option_add("*Font", "{Segoe UI} 11")
    body = tk.Frame(app, bg=dark, padx=36, pady=30)
    body.pack(fill="both", expand=True)
    paths = []
    events = queue.Queue()
    ratio = tk.StringVar(value="Any")
    duration = tk.StringVar()
    audio = tk.BooleanVar(value=True)
    frames = tk.BooleanVar(value=True)
    status = tk.StringVar(value="Your originals stay on this computer.")
    summary = tk.StringVar(value="Choose one or more videos")
    live = {"job":False, "report":None}

    def label(parent, text, color=ink, size=11, bold=False, **kwargs):
        obj = tk.Label(parent, text=text, bg=dark, fg=color, justify="left", anchor="w",
                       font=("Segoe UI", size, "bold" if bold else "normal"), **kwargs)
        obj.pack(anchor="w")
        return obj

    def button(parent, text, callback, primary=False):
        return tk.Button(parent, text=text, command=callback, padx=15, pady=9, cursor="hand2",
                         font=("Segoe UI",11,"bold"), relief="flat", bd=0,
                         fg=dark if primary else ink, bg=accent if primary else card,
                         activebackground="#ffaf8f", activeforeground=dark, disabledforeground="#767b83")

    def choose():
        selected = filedialog.askopenfilenames(title="Select local movies",filetypes=[
            ("Movies","*.mp4 *.mov *.mkv *.m4v *.webm *.avi"),("All files","*")])
        if selected:
            paths[:] = selected
            summary.set(Path(paths[0]).name if len(paths)==1 else f"{len(paths)} videos selected")
            status.set("The report will go into GridHex Reviews in your home folder.")
            start.config(state="normal")
            show.config(state="disabled")
            live["report"]=None

    def begin():
        dest = Path.home()/"GridHex Reviews"/datetime.now().strftime("%Y-%m-%d %H-%M-%S-%f")
        try:
            cmd = command(paths,dest,ratio.get(),duration.get(),audio.get(),frames.get())
        except ValueError as e:
            messagebox.showerror("Check the selection",str(e))
            return
        status.set("Inspecting the first video…")
        live.update(job=True,report=None)
        for b in controls:
            b.config(state="disabled")
        threading.Thread(target=work,args=(cmd,dest,events),daemon=True).start()

    def pump():
        while not events.empty():
            kind, data = events.get()
            if kind == "status":
                status.set(data)
                continue
            live["job"]=False
            for b in controls:
                b.config(state="normal")
            if kind == "complete":
                folder, counts = data
                live["report"]=(folder/"index.html").as_uri()
                status.set(f"{counts[0]} passed    ·    {counts[1]} to review    ·    {counts[2]} failed\n{folder}")
            else:
                status.set(data)
                show.config(state="disabled")
        app.after(180,pump)

    def close():
        if live["job"]:
            messagebox.showinfo("Review running","Please let the current review finish before closing.")
        else:
            app.destroy()

    label(body, "GRIDHEX    /    ECC 03", accent, 10, True)
    label(body, "Cut review", ink, 27, True)
    label(body, "Check the picture, pauses and final frame before publishing.", muted)
    choose_button = button(body,"Choose videos…",choose)
    choose_button.pack(anchor="w",pady=(21,7))
    label(body,"",ink,11,True,textvariable=summary,wraplength=490)
    opts=tk.Frame(body,bg=dark)
    opts.pack(anchor="w",pady=(17,10))
    left,right=tk.Frame(opts,bg=dark),tk.Frame(opts,bg=dark)
    left.pack(side="left",padx=(0,28));right.pack(side="left")
    label(left,"Frame ratio",muted,10)
    label(right,"Target seconds  ·  optional",muted,10)
    menu=tk.OptionMenu(left,ratio,"Any","9:16","16:9","1:1","4:5")
    menu.config(bg=card,fg=ink,highlightthickness=0,relief="flat",width=12)
    menu.pack(anchor="w")
    field=tk.Entry(right,textvariable=duration,bg=card,fg=ink,relief="flat",insertbackground=ink,width=20)
    field.pack(anchor="w",ipady=5)
    checks=[]
    for var,title in ((audio,"Flag missing or silent audio"),(frames,"Include three preview frames per clip")):
        check=tk.Checkbutton(body,text=title,variable=var,bg=dark,fg=ink,activebackground=dark,
                             activeforeground=accent,selectcolor=card,highlightthickness=0)
        check.pack(anchor="w")
        checks.append(check)
    actions=tk.Frame(body,bg=dark)
    actions.pack(anchor="w",pady=21)
    start=button(actions,"Review selection",begin,True)
    show=button(actions,"Open report ↗",lambda:webbrowser.open(live["report"]))
    for b in (start,show):
        b.config(state="disabled");b.pack(side="left",padx=(0,10))
    controls=[choose_button, start, show, menu, field, *checks]
    label(body,"",muted,10,textvariable=status,wraplength=500)
    app.protocol("WM_DELETE_WINDOW",close)
    pump()
    app.mainloop()


if __name__ == "__main__":
    main()
