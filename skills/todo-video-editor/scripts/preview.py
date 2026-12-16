#!/usr/bin/env python3
"""Lightweight OpenFilm preview helper — stdlib only.

Wraps the local openfilm CLI for the preview-first workflow:
  look     draw frames / contact sheet, print the saved image paths
  open     start/reuse the persistent Studio and print the H5 preview URL
  serve    alias of `open`
  projects list projects that contain a film.html
  render   render the film to MP4, only with explicit --confirmed

This is intentionally NOT an MCP server and installs no dependencies.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

DEFAULT_OPENFILM = Path.home() / "bin" / ("openfilm.cmd" if os.name == "nt" else "openfilm")
OPENFILM = os.environ.get("OPENFILM_BIN", str(DEFAULT_OPENFILM))
PROJECTS = Path(os.environ.get("OPENFILM_PROJECTS", str(Path.home() / "Videos" / "OpenFilm" / "Projects")))
OPENFILM_HOME = Path(os.environ.get("OPENFILM_HOME", str(Path.home() / ".openfilm")))
RUN_FILE = OPENFILM_HOME / "run.json"
ENV = dict(os.environ)
ENV["OPENFILM_NO_BROWSER"] = "1"


def run(args, cwd=None, timeout=900):
    try:
        p = subprocess.run([OPENFILM] + args, cwd=cwd, env=ENV, capture_output=True,
                           text=True, timeout=timeout, encoding="utf-8", errors="replace")
        out = (p.stdout or "") + (p.stderr or "")
        return p.returncode, out.strip()
    except FileNotFoundError:
        return 127, ("openfilm not found. Run `python scripts/service.py doctor --fix`, "
                     "then set OPENFILM_BIN to your openfilm launcher if needed.")
    except subprocess.TimeoutExpired:
        return 124, "openfilm timed out."
    except Exception as e:
        return 1, str(e)


def studio_run():
    """Return a live Studio run record, or None."""
    try:
        data = json.loads(RUN_FILE.read_text(encoding="utf-8"))
        origin = data.get("origin")
        key = data.get("key")
        if not origin or not key:
            return None
        req = urllib.request.Request(f"{origin}/api/health")
        with urllib.request.urlopen(req, timeout=2) as res:
            body = json.loads(res.read().decode("utf-8", "replace"))
        if body.get("product") != "openfilm-studio":
            return None
        return data
    except Exception:
        return None


def wait_for_studio(timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        data = studio_run()
        if data:
            return data
        time.sleep(0.5)
    return None


def cmd_look(project, times):
    d = Path(project)
    if not d.is_dir():
        print("error: project folder not found:", project); return 2
    args = ["film", "look"] + (times.split() if times else [])
    code, out = run(args, cwd=str(d), timeout=300)
    print(out)
    # images are the lines beginning with an arrow
    imgs = [ln.lstrip("→ ").strip() for ln in out.splitlines() if ln.strip().startswith("→")]
    if imgs:
        print("\nIMAGES:")
        for im in imgs:
            p = (d / im).resolve()
            print(str(p))
    if code != 0:
        print("\n(openfilm exited", code, ")")
    return code


def cmd_open(project):
    """Start or reuse a persistent Studio; never stop it when this command exits."""
    code, out = run(["open", project])
    print(out)
    live = wait_for_studio()
    if not live:
        print("error: Studio did not become ready; preview URL is not usable")
        return 1

    urls = re.findall(r"https?://[^\s]+", out)
    preview_url = urls[0] if urls else live.get("origin")
    origin = live.get("origin", "http://127.0.0.1:4747")

    print("\nPREVIEW_URL:", preview_url)
    print("PREVIEW_STUDIO: persistent", origin)
    print("PREVIEW_KEEP: Studio stays running after this command exits. Do not stop it before the user finishes previewing.")
    print("EXPORT_HINT: the user can export MP4 in the page, or explicitly ask the agent to render.")
    return code


def cmd_render(project, extra):
    """Render MP4 only when the caller explicitly confirms user intent."""
    if "--confirmed" not in extra:
        print("error: MP4 export is disabled by default.")
        print("Give the user the preview URL first. Render only after the user explicitly asks to export/render MP4,")
        print("then rerun with --confirmed, e.g. render <project> --confirmed --fps 30 --loudness -14")
        return 2
    extra = [x for x in extra if x != "--confirmed"]

    d = Path(project)
    if not d.is_dir():
        print("error: project folder not found:", project); return 2
    code, out = run(["film", "render"] + extra, cwd=str(d), timeout=900)
    print(out)
    return code


def cmd_projects(limit):
    rows = []
    if PROJECTS.is_dir():
        for d in PROJECTS.iterdir():
            if d.is_dir() and (d / "film.html").exists():
                rows.append((d.stat().st_mtime, d.name, str(d)))
    rows.sort(reverse=True)
    for _, name, path in rows[:int(limit)]:
        print(f"{name}\t{path}")
    if not rows:
        print("no projects with film.html found")
    return 0


def main():
    if len(sys.argv) < 2:
        print(__doc__); return 2
    cmd = sys.argv[1]
    a = sys.argv[2:]
    if cmd == "look":
        return cmd_look(a[0] if a else ".", a[1] if len(a) > 1 else "")
    if cmd in ("open", "serve"):
        return cmd_open(a[0]) if a else (print("error: project required"), 2)[1]
    if cmd == "render":
        return cmd_render(a[0], a[1:]) if a else (print("error: project required"), 2)[1]
    if cmd == "projects":
        return cmd_projects(a[0] if a else "20")
    print("unknown command:", cmd); return 2


if __name__ == "__main__":
    sys.exit(main())
