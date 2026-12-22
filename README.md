# PaperShelf

A Flask app for saving and browsing research papers. Papers are stored locally
in the SQLite database `papershelf.db`, which is created and upgraded on startup.

Run the app from this directory:

```powershell
uv sync
uv run python app.py
```