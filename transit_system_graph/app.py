"""Entry-point shim for SynapticTransit (keeps `python app.py` and PyInstaller builds working)."""

from main import main

if __name__ == "__main__":
    main()
