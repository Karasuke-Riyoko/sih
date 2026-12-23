#!/usr/bin/env python3
"""
Entry point.

    python run.py                 # start the server (seeds the database on first run)
    python run.py --reseed        # rebuild the demo workforce from scratch
    python run.py --port 8080     # choose a port

Then open http://127.0.0.1:5000
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend import db                      # noqa: E402
from backend.app import create_app          # noqa: E402
from backend.data.seed import seed          # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 5000)))
    ap.add_argument("--reseed", action="store_true", help="wipe and rebuild demo data")
    ap.add_argument("--officials", type=int, default=72)
    ap.add_argument("--debug", action="store_true")
    args = ap.parse_args()

    db.init_db()
    if args.reseed:
        seed(args.officials, reset=True)
    elif db.query("SELECT COUNT(*) n FROM officials", one=True)["n"] == 0:
        print("Empty database - seeding demo workforce...")
        seed(args.officials)

    app = create_app()

    print("\n  Sankhya-Skill  |  AI Skill Intelligence & Learning Platform")
    print("  " + "-" * 62)
    print(f"  Running at   http://{args.host}:{args.port}")
    print("  Learner      learner@mospi.gov.in / learner123")
    print("  Admin        admin@mospi.gov.in  / admin123")
    print("  " + "-" * 62 + "\n")

    app.run(host=args.host, port=args.port, debug=args.debug, threaded=True)


if __name__ == "__main__":
    main()