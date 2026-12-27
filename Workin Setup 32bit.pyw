#!/usr/bin/python3.13-32
"""Workin setup: builds Workin.exe and adds it to Start and the Desktop, in a normal window."""
import subprocess, threading, tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

FOLDER = Path(__file__).resolve().parent
LOG = FOLDER / "setup_log.txt"
HIDDEN = 0x08000000  # run helper programs without a Command Prompt window
PACKAGES = ["pyinstaller", "openai", "pyautogui", "pillow", "pyperclip", "openpyxl",
            "SpeechRecognition", "pyaudio"]
state = {"text": "Click Install to begin.", "value": 0, "result": None}


def run(command, start, end):
    """Run a hidden program, moving the bar from start towards end as it works."""
    state["value"] = start
    with LOG.open("a", encoding="utf-8") as log:
        proc = subprocess.Popen(command, cwd=FOLDER, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, errors="replace",
                                creationflags=HIDDEN)
        for line in proc.stdout:
            log.write(line)
            state["value"] += (end - state["value"]) * 0.01
    if proc.wait():
        raise RuntimeError(f"Step failed: {state['text']}")
    state["value"] = end


def shortcuts():
    exe = str(FOLDER / "dist" / "Workin" / "Workin.exe").replace("'", "''")
    script = ("foreach($f in 'Desktop','Programs'){$d=[Environment]::GetFolderPath($f);"
              "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($d+'\\Workin.lnk');"
              f"$s.TargetPath='{exe}';$s.IconLocation='{exe},0';$s.Save();"
              "Remove-Item ($d+'\\Krishna Agent.lnk'),($d+'\\Refined.lnk'),($d+'\\Within.lnk') -ErrorAction SilentlyContinue}; exit 0")
    run(["powershell", "-NoProfile", "-Command", "$ErrorActionPreference='Stop';" + script], 92, 100)


def install():
    try:
        LOG.write_text("", encoding="utf-8")
        if not (FOLDER / "agent32bit.py").exists():
            raise RuntimeError("agent32bit.py is missing. Keep it in the same folder as this setup.")
        state["text"] = "Downloading what Workin needs..."
        run(["py", "-3.13-32", "-m", "pip", "install", "--prefer-binary", *PACKAGES], 2, 35)
        state["text"] = "Building Workin. This takes a few minutes..."
        build = ["py", "-3.13-32", "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir",
                 "--noconsole", "--name", "Workin", "--collect-all", "speech_recognition",
                 "--hidden-import", "pyaudio"]
        if (FOLDER / "app32bit.ico").exists():
            build += ["--icon", "app32bit.ico"]
        if (FOLDER / "conversational_hindi_dictionary.txt").exists():
            build += ["--add-data", "conversational_hindi_dictionary.txt;."]
        run(build + ["agent32bit.py"], 35, 92)
        (FOLDER / "dist" / "Workin.exe").unlink(missing_ok=True)  # the old, slower app
        state["text"] = "Adding Workin to Start and the Desktop..."
        shortcuts()
        state["text"] = "Workin is installed."
        state["result"] = "ok"
    except Exception as e:
        state["text"] = "Installation failed."
        state["result"] = f"{e}\n\nClose Workin if it is open and try again. Details are in {LOG.name}."


def start():
    button.config(state="disabled", text="Installing...")
    state.update(result=None, value=0)
    threading.Thread(target=install, daemon=True).start()
    update()


def update():
    label.config(text=state["text"])
    bar["value"] = state["value"]
    percent.config(text=f"{int(state['value'])}%")
    if state["result"] is None:
        return root.after(200, update)
    if state["result"] == "ok":
        button.config(state="normal", text="Open Workin", command=open_app)
    else:
        button.config(state="normal", text="Try again", command=start)
        messagebox.showerror("Workin Setup", state["result"])


def open_app():
    subprocess.Popen([str(FOLDER / "dist" / "Workin" / "Workin.exe")])
    root.destroy()


root = tk.Tk()
root.title("Workin Setup 1.0 (32-bit)")
root.resizable(False, False)
try:
    root.iconbitmap(str(FOLDER / "app32bit.ico"))
except tk.TclError:
    pass  # no icon file
frame = ttk.Frame(root, padding=24)
frame.pack()
ttk.Label(frame, text="Install Workin", font=("Segoe UI", 16, "bold")).pack(anchor="w")
label = ttk.Label(frame, text=state["text"], width=55)
label.pack(anchor="w", pady=(12, 6))
bar = ttk.Progressbar(frame, length=420, maximum=100)
bar.pack()
percent = ttk.Label(frame, text="0%")
percent.pack(anchor="e")
button = ttk.Button(frame, text="Install", command=start)
button.pack(anchor="e", pady=(12, 0))
root.mainloop()
