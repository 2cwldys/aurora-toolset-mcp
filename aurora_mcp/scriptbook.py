"""The scripts library: our own notes on writing scripts for Neverwinter Nights: Enhanced Edition, one file each in scriptbook/ (the form is in its README.md).
Uses entries.add. Running it writes the offline page with the notes and the game's functions together, and prints where."""
from pathlib import Path

import entries

entries.add(Path(__file__).with_name("scriptbook"))

if __name__ == "__main__":
    import scriptdocs
    print(scriptdocs.write_page())
