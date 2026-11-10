# Setup, building and releases

## From source

Python 3.10 or newer.

```bash
pip install -r requirements.txt
python main.py
```

App data (SQLite database, spaced repetition state, quiz history) lives in
`data/`, logs in `logs/`. Delete `data/` to start fresh.

## Docker

```bash
cp .env.example .env
docker compose run --rm syllabo                       # interactive menu
docker compose run --rm syllabo python main.py search --topic "graphs"
docker compose run --rm syllabo-dev                   # shell with the repo mounted
```

`data/`, `logs/` and `exports/` are mounted from the host so progress and exports survive rebuilds. `.env` is optional.

## Building a standalone binary

The release binaries are built with PyInstaller:

```bash
pip install pyinstaller
python scripts/build_exe.py   # dist/syllabo(.exe) and release/syllabo-<os>.zip
```

Output goes to `dist/`. Windows Defender sometimes flags unsigned PyInstaller
executables; if that happens, run from source or add an exclusion for the
folder.

## Releasing

Edit `.github/release-notes.md`, then push a version tag (or run the workflow from the Actions tab with a version like `v1.4.0`):

```bash
git tag v1.4.0
git push origin v1.4.0
```

`.github/workflows/build-release.yml` builds Windows, macOS and Linux binaries
and attaches them to a GitHub release.
