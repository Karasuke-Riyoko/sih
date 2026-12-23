#!/usr/bin/env python3
"""
Nirvans — entry point.

    python run.py                 # start the server (seeds the database on first run)
    python run.py --reseed        # rebuild the demo workforce from scratch
    python run.py --port 8080     # pin a specific port
    python run.py --host 0.0.0.0  # expose on the LAN (for demoing from a phone)

Then open the URL printed in the terminal.

This file deliberately does its own dependency and port checks and prints a plain
instruction when something is missing, rather than showing a raw traceback. On demo
day the person running it should never have to read a stack trace.
"""

import argparse
import os
import socket
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def _die(title, *lines):
    print("\n  " + title)
    print("  " + "-" * max(len(title), 58))
    for line in lines:
        print("  " + line)
    print()
    sys.exit(1)


# ---------------------------------------------------------------- preflight

if sys.version_info < (3, 9):
    _die("Python 3.9 or newer is required.",
         f"You are running Python {sys.version.split()[0]} from {sys.executable}.",
         "",
         "On many machines 'python' is an old Python 2 or 3.8. Try:",
         "    python3 run.py")

_MISSING = []
for module, package in (("flask", "Flask"), ("sklearn", "scikit-learn"), ("numpy", "numpy")):
    try:
        __import__(module)
    except ImportError:
        _MISSING.append(package)

if _MISSING:
    _die("Missing dependencies: " + ", ".join(_MISSING),
         "Install them with:",
         "",
         f"    {os.path.basename(sys.executable)} -m pip install -r requirements.txt",
         "",
         "If that fails with a 'externally-managed-environment' error, either use a",
         "virtual environment:",
         "",
         "    python3 -m venv .venv",
         "    source .venv/bin/activate        (Windows: .venv\\Scripts\\activate)",
         "    pip install -r requirements.txt",
         "    python run.py",
         "",
         "or add --break-system-packages to the pip command.")

from backend import db                      # noqa: E402
from backend.app import create_app          # noqa: E402
from backend.data.seed import seed          # noqa: E402


# Chrome and Firefox refuse to load pages on these ports (ERR_UNSAFE_PORT), so never
# fall forward onto one - the server would start and the browser would still show nothing.
_UNSAFE_PORTS = {
    1, 7, 9, 11, 13, 15, 17, 19, 20, 21, 22, 23, 25, 37, 42, 43, 53, 69, 77, 79, 87, 95,
    101, 102, 103, 104, 109, 110, 111, 113, 115, 117, 119, 123, 135, 137, 139, 143, 161,
    179, 389, 427, 465, 512, 513, 514, 515, 526, 530, 531, 532, 540, 548, 554, 556, 563,
    587, 601, 636, 989, 990, 993, 995, 1719, 1720, 1723, 2049, 3659, 4045, 4190, 5060,
    5061, 6000, 6566, 6665, 6666, 6667, 6668, 6669, 6679, 6697, 10080,
}


def _port_is_free(host, port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False


def _pick_port(host, wanted, explicit):
    """macOS hands port 5000 to AirPlay Receiver, so fall forward unless pinned."""
    if _port_is_free(host, wanted):
        return wanted
    if explicit:
        _die(f"Port {wanted} is already in use.",
             "Something else is listening there. Either stop it, or pick another port:",
             "",
             f"    python run.py --port {wanted + 1}",
             "",
             "On macOS, port 5000 belongs to AirPlay Receiver by default",
             "(System Settings → General → AirDrop & Handoff → AirPlay Receiver).")
    for candidate in range(wanted + 1, wanted + 12):
        if candidate in _UNSAFE_PORTS:
            continue          # the server would bind, but browsers would refuse to load it
        if _port_is_free(host, candidate):
            print(f"  Port {wanted} was busy — using {candidate} instead.")
            return candidate
    _die(f"No free port found between {wanted} and {wanted + 11}.",
         "Pass one explicitly, e.g.  python run.py --port 8080")


def main():
    ap = argparse.ArgumentParser(description="Nirvans — AI Skill Intelligence Platform")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 5000)))
    ap.add_argument("--reseed", action="store_true", help="wipe and rebuild the demo data")
    ap.add_argument("--officials", type=int, default=72)
    ap.add_argument("--debug", action="store_true")
    args = ap.parse_args()

    explicit_port = ("--port" in sys.argv or "-p" in sys.argv or "PORT" in os.environ)

    try:
        db.init_db()
    except Exception as exc:
        _die("Could not open the database.",
             str(exc), "",
             f"Check that this folder is writable: {os.path.join(HERE, 'instance')}")

    if args.reseed:
        seed(args.officials, reset=True)
    elif db.query("SELECT COUNT(*) n FROM officials", one=True)["n"] == 0:
        print("  Empty database — seeding the demo workforce (takes a few seconds)…")
        seed(args.officials)

    app = create_app()
    port = _pick_port(args.host, args.port, explicit_port)
    shown = "localhost" if args.host in ("127.0.0.1", "0.0.0.0") else args.host

    print("\n  Nirvans  |  AI Skill Intelligence & Learning Platform")
    print("  " + "-" * 62)
    print(f"  Open         http://{shown}:{port}")
    print("  Learner      learner@mospi.gov.in / learner123")
    print("  Admin        admin@mospi.gov.in  / admin123")
    print("  Stop         Ctrl+C")
    print("  " + "-" * 62 + "\n")

    try:
        app.run(host=args.host, port=port, debug=args.debug, threaded=True)
    except KeyboardInterrupt:
        print("\n  Stopped.\n")


if __name__ == "__main__":
    main()
