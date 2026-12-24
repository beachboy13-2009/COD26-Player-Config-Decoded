"""Optional desktop launcher for a copied ZIP. The CLI works without Tk."""
import os
from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile

from menu_editor import run
from stage import read_snapshot


def main():
    from tkinter import Tk, filedialog, messagebox

    root = Tk()
    root.withdraw()
    archive = filedialog.askopenfilename(title="Open a copied COD26 ZIP", filetypes=[("ZIP archives", "*.zip")])
    if not archive:
        root.destroy()
        return
    try:
        path = Path(archive)
        donor = None
        try:
            _, data = read_snapshot(path)
        except ValueError as e:
            if not str(e).startswith("multiple snapshots"):
                raise
            if not messagebox.askokcancel("Research package",
                                          "Open the archived Live copy with the October donor profiles?"):
                return
            _, data = read_snapshot(path, "Live")
            _, donor = read_snapshot(path, "Oct", profiles_only=True)
        folder = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / ("COD26-Menu-" + uuid4().hex)
        messagebox.showinfo("COD26 offline settings", "Output folder\n" + str(folder) +
                            "\n\nKeep the terminal open while editing. Press Ctrl+C there to stop.")
        run(data, donor, folder)
    except (OSError, ValueError, BadZipFile) as error:
        messagebox.showerror("Cannot open settings", str(error))
    finally:
        root.destroy()


if __name__ == "__main__":
    main()
