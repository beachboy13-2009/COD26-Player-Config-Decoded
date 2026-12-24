# COD26 Player Config Decoded

Read Call of Duty COD26 player files, look up field IDs, and edit supported settings in a local browser. Work on a copied ZIP or use the Windows editor to back up and replace an installed configuration.

**[Open the editor guide](reencode/README.md)** · [Find a setting](data/FIELD-NAMES.md) · [Check edit access](data/editor-coverage.csv) · [Browse unresolved IDs](data/UNRESOLVED.md)

## Start here

Download the [repository ZIP](https://github.com/beachboy13-2009/COD26-Player-Config-Decoded/archive/refs/heads/main.zip) and extract it outside the game folder, or clone this repository. Use Python 3.12 and run these commands from the extracted root. The editor uses the Python standard library.

| Goal | Command or file |
|---|---|
| Read the main profile layout | [g.cod26.1.0.b.txt](decoded/g.cod26.1.0.b.txt) |
| Read your own [twelve-store copy](decoder/README.md) | `python -B decoder/read_player.py INPUT.zip OUTPUT.txt` |
| Edit a copy without touching the installation | `python -B reencode/open_menu.py` |
| Start Windows live mode | Double-click [COD26-Editor.bat](reencode/COD26-Editor.bat) in the extracted `reencode` folder |
| Check this checkout | `python -B tools/verify.py` |

**Live mode can replace your entire players folder.** Close the game first. Keep an independent backup and confirm the account. **Generate config** stages a separate copy. **Swap** installs it. Read the [rehearsal and recovery steps](reencode/README.md#windows-live-mode) before using Swap.

## What has been decoded?

**900 of 953 binary profile records have a matching name (94.44%).** There are 53 open records across 52 IDs. A matching spelling helps identify a field. It cannot establish what the game does with that field.

The editor also reads 238 native text assignments. On the reference layout, **507** of the combined 1,191 assignments support direct editing, **139** support copying from a compatible donor and **545** are read-only under standard rules. The [44 experimental controls](reencode/EXPERIMENTAL.md) overlap the last two groups. Counts vary by build and file signatures.

See the [generated breakdown](data/README.md) for counts by file, menu links and COD25 coverage. The [release notes](docs/CHANGES.md) explain corrections and moved paths.

## Project directory

| Folder | What to look for |
|---|---|
| [reencode](reencode/) | Browser editor, ZIP builds, Windows live mode, backups, import and sharing |
| [decoder](decoder/) | Twelve-store reader, field dictionary, evidence and menu definitions |
| [data](data/) | [CSV](data/field-map.csv) and [JSON](data/field-map.json) maps, editor access, source and menu indexes |
| [decoded](decoded/) | Four searchable profile layouts with type placeholders, plus favorites and presets |
| [docs](docs/) | [Profile format](docs/FORMAT.md), [menu format](docs/MENU-FORMAT.md) and [research methods](docs/RESEARCH.md) |
| [archive](archive/) | Original [sanitized ZIP](archive/player.26.zip), checksum and expanded historical snapshot |
| [tools](tools/) | Public reference builder, verifier, single-file reader and dictionary scanner |

The historical ZIP contains decoded COD26 text under binary filenames. **It cannot be loaded as an editor input or installed as a players folder.** To view the original public sample locally with current names, run `python -B tools/view_archive.py`.

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md) for checks and evidence requirements. Reports about unknown IDs, menu labels and reversibility are welcome. Keep private profiles, account details and generated files off GitHub.

This is an independent community project. File verification checks the encoded result. The game may ignore, alter or reset settings.
