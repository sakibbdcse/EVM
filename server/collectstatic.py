"""
Collect compiled frontend static assets into STATIC_ROOT and verify MEDIA_ROOT.

Usage:
    python collectstatic.py
    python collectstatic.py --build   # Also runs `npm run build` in ../client first
"""

import argparse
import os
import shutil
import subprocess
import sys

SERVER_DIR = os.path.abspath(os.path.dirname(__file__))
if SERVER_DIR not in sys.path:
    sys.path.insert(0, SERVER_DIR)


def _load_paths():
    try:
        import config
        return {
            "PROJECT_ROOT": config.PROJECT_ROOT,
            "FRONTEND_DIST_DIR": config.FRONTEND_DIST_DIR,
            "STATIC_ROOT": config.STATIC_ROOT,
            "STATIC_URL": config.STATIC_URL,
            "MEDIA_ROOT": config.MEDIA_ROOT,
            "MEDIA_URL": config.MEDIA_URL,
            "PROFILE_FOLDER": config.PROFILE_FOLDER,
            "SYMBOL_FOLDER": config.SYMBOL_FOLDER,
        }
    except ModuleNotFoundError as exc:
        if exc.name != "dotenv":
            raise
        # Stdlib fallback if collectstatic is run before pip install -r requirements.txt
        env_vars = {}
        env_file = os.path.join(SERVER_DIR, ".env")
        if os.path.isfile(env_file):
            with open(env_file, encoding="utf-8") as fh:
                for raw_line in fh:
                    line = raw_line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        env_vars[k.strip()] = v.strip().strip("'\"")

        def _get(name: str, default: str) -> str:
            return os.environ.get(name, env_vars.get(name, default))

        def _resolve(name: str, default_path: str) -> str:
            val = _get(name, "").strip()
            if not val:
                return os.path.abspath(default_path)
            return os.path.abspath(val if os.path.isabs(val) else os.path.join(SERVER_DIR, val))

        project_root = os.path.abspath(os.path.join(SERVER_DIR, ".."))
        media_root = _resolve("MEDIA_ROOT", os.path.join(SERVER_DIR, "uploads"))
        return {
            "PROJECT_ROOT": project_root,
            "FRONTEND_DIST_DIR": _resolve("FRONTEND_DIST_DIR", os.path.join(project_root, "client", "dist")),
            "STATIC_ROOT": _resolve("STATIC_ROOT", os.path.join(SERVER_DIR, "staticfiles")),
            "STATIC_URL": "/" + _get("STATIC_URL", "/static").strip("/"),
            "MEDIA_ROOT": media_root,
            "MEDIA_URL": "/" + _get("MEDIA_URL", "/uploads").strip("/"),
            "PROFILE_FOLDER": os.path.join(media_root, "profile"),
            "SYMBOL_FOLDER": os.path.join(media_root, "symbols"),
        }


def build_frontend() -> None:
    """Run `npm run build` in the client workspace."""
    paths = _load_paths()
    client_dir = os.path.abspath(os.path.join(paths["PROJECT_ROOT"], "client"))
    if not os.path.isdir(client_dir):
        raise FileNotFoundError(f"Client directory not found: {client_dir}")

    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    print(f"Building frontend in {client_dir}...")
    subprocess.run([npm_cmd, "run", "build"], cwd=client_dir, check=True)


def collect_static(clear: bool = True) -> int:
    """Copy built frontend assets from FRONTEND_DIST_DIR into STATIC_ROOT."""
    paths = _load_paths()
    src_dir = paths["FRONTEND_DIST_DIR"]
    dst_dir = paths["STATIC_ROOT"]

    if os.path.abspath(src_dir) == os.path.abspath(dst_dir):
        raise ValueError("FRONTEND_DIST_DIR and STATIC_ROOT must be different directories.")

    if not os.path.isdir(src_dir) or not os.path.isfile(os.path.join(src_dir, "index.html")):
        raise FileNotFoundError(
            f"Frontend production build not found at '{src_dir}'. "
            "Run 'cd client && npm run build' first (or pass --build)."
        )

    if clear and os.path.isdir(dst_dir):
        for entry in os.listdir(dst_dir):
            entry_path = os.path.join(dst_dir, entry)
            if os.path.isdir(entry_path):
                shutil.rmtree(entry_path)
            else:
                os.remove(entry_path)

    os.makedirs(dst_dir, exist_ok=True)
    os.makedirs(paths["PROFILE_FOLDER"], exist_ok=True)
    os.makedirs(paths["SYMBOL_FOLDER"], exist_ok=True)

    copied = 0
    for root, dirs, files in os.walk(src_dir):
        rel_root = os.path.relpath(root, src_dir)
        target_root = dst_dir if rel_root == "." else os.path.join(dst_dir, rel_root)
        os.makedirs(target_root, exist_ok=True)
        for d in dirs:
            os.makedirs(os.path.join(target_root, d), exist_ok=True)
        for f in files:
            shutil.copy2(os.path.join(root, f), os.path.join(target_root, f))
            copied += 1

    print(f"Collected {copied} static file(s) from '{src_dir}' -> '{dst_dir}'")
    print(f"STATIC_URL = {paths['STATIC_URL']}")
    print(f"STATIC_ROOT = {paths['STATIC_ROOT']}")
    print(f"MEDIA_URL = {paths['MEDIA_URL']}")
    print(f"MEDIA_ROOT = {paths['MEDIA_ROOT']}")
    return copied


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect static files for EVM production deployment.")
    parser.add_argument("--build", action="store_true", help="Run frontend `npm run build` before collecting.")
    parser.add_argument("--no-clear", action="store_true", help="Keep existing files in STATIC_ROOT.")
    args = parser.parse_args()

    try:
        if args.build:
            build_frontend()
        collect_static(clear=not args.no_clear)
    except Exception as exc:
        print(f"collectstatic failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
