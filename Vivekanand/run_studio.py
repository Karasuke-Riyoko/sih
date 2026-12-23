"""
Launcher script for EKAGRA Studio.
Spawns both the FastAPI backend (port 8000) and the Vite React frontend (port 5173).
"""

import os
import sys
import time
import webbrowser
import subprocess

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EKAGRA_DIR = os.path.join(BASE_DIR, "EKAGRA")
BACKEND_DIR = os.path.join(EKAGRA_DIR, "backend")
FRONTEND_DIR = os.path.join(EKAGRA_DIR, "frontend")

PYTHON_EXE = os.path.join(BACKEND_DIR, "venv", "Scripts", "python.exe")
if not os.path.exists(PYTHON_EXE):
    PYTHON_EXE = sys.executable

# Add local node to PATH if present
local_node = os.path.expandvars(r"%LOCALAPPDATA%\Programs\nodejs")
if os.path.exists(local_node) and local_node not in os.environ.get("PATH", ""):
    os.environ["PATH"] = local_node + os.pathsep + os.environ.get("PATH", "")

print("=" * 72)
print("  🌟 EKAGRA — Swami Vivekananda Teaching-to-Reel Generator 🌟")
print("  Authentic CWSV Wisdom | React Frontend (5173) | FastAPI Backend (8000)")
print("=" * 72)

processes = []

try:
    print("\n[1/2] 🚀 Starting FastAPI Backend on http://localhost:8000 ...")
    backend_proc = subprocess.Popen(
        [PYTHON_EXE, "-m", "uvicorn", "main:app", "--reload", "--port", "8000"],
        cwd=BACKEND_DIR
    )
    processes.append(backend_proc)

    time.sleep(2)

    print("[2/2] 🎨 Starting React Vite Frontend on http://localhost:5173 ...")
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    frontend_proc = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        cwd=FRONTEND_DIR,
        shell=(os.name == "nt")
    )
    processes.append(frontend_proc)

    print("\n" + "=" * 72)
    print("  ✨ EKAGRA IS RUNNING!")
    print("  👉 Web Studio UI:   http://localhost:5173")
    print("  👉 API / Swagger:   http://localhost:8000/docs")
    print("=" * 72)
    print("Press CTRL+C anytime to stop both services.\n")

    # Automatically open the browser to the web studio
    time.sleep(2)
    try:
        webbrowser.open("http://localhost:5173")
    except Exception:
        pass

    # Wait for processes
    backend_proc.wait()

except KeyboardInterrupt:
    print("\n[EKAGRA] Shutting down services...")
    for p in processes:
        try:
            p.terminate()
        except Exception:
            pass
    print("[EKAGRA] All services stopped.")
