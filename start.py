"""Opens Border Wait in your browser. Needs only Python 3.11 or newer, nothing is installed.

    python start.py             open the app
    python start.py --collect   also keep a copy of the ministry's table every ten minutes, in live/raw
    python start.py --pipeline  install the pipeline's packages once, rebuild everything from the stored pages, then open
"""
import os
import pathlib
import subprocess
import sys
import threading
import time
import urllib.request
import venv
import webbrowser

HERE = pathlib.Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", 8033))
URL = f"http://127.0.0.1:{PORT}"


def running():
    try:
        return b"Border Wait" in urllib.request.urlopen(URL, timeout=2).read()
    except OSError:
        return False


def open_page():
    for _ in range(50):
        if running():
            print("Ready. Press Ctrl+C here to stop.")
            if "--no-browser" not in sys.argv:
                webbrowser.open(URL)
            return
        time.sleep(0.2)


def pipeline():
    env = HERE / ".venv"
    py = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    if not py.exists():
        print("Installing the pipeline's packages (about 90 MB, only the first time)...")
        venv.create(env, with_pip=True)
    subprocess.run([py, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", HERE / "requirements-pipeline.txt"], check=True)
    if (HERE / "live/.git").exists():
        subprocess.run(["git", "-C", HERE / "live", "pull", "--rebase", "-q"], cwd=HERE)  # the newest readings; without them the build still runs
    elif (HERE / ".git").exists() and not (HERE / "live").exists():
        subprocess.run(["git", "fetch", "-q", "origin", "data:data"], cwd=HERE)
        subprocess.run(["git", "worktree", "add", "-q", "live", "data"], cwd=HERE)
    if not (HERE / "live/raw").exists():
        from pipeline.collect import collect
        print("No stored pages here yet: reading the ministry's table now. Older ones: python -m pipeline.archive")
        collect(HERE / "live/raw")
    subprocess.run([py, "-m", "pipeline.forecast"], check=True, cwd=HERE, stdout=subprocess.DEVNULL)
    subprocess.run([py, "-m", "pipeline.build"], check=True, cwd=HERE)


def keep_collecting():
    from pipeline.collect import collect
    while True:
        state = collect(HERE / "live/raw")
        print("table read:", state["status"], state["ministry_updated_at"])
        time.sleep(600)


if __name__ == "__main__":
    if sys.version_info < (3, 11):
        sys.exit("This needs Python 3.11 or newer: https://www.python.org/downloads")
    os.chdir(HERE)
    try:
        if "--pipeline" in sys.argv:
            pipeline()
        if "--collect" in sys.argv:
            threading.Thread(target=keep_collecting, daemon=True).start()
        if running():
            print(f"Already running: {URL}")
            webbrowser.open(URL)
        else:
            threading.Thread(target=open_page, daemon=True).start()
            import app
            print(f"Border Wait: {URL}")
            app.ThreadingHTTPServer(("127.0.0.1", PORT), app.Page).serve_forever()
    except subprocess.CalledProcessError as e:
        sys.exit(f"This step failed: {' '.join(map(str, e.cmd))}")
    except KeyboardInterrupt:
        pass
