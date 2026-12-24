# Read your own configuration

[Project home](../README.md) · [Profile names](names.tsv) · [Source directory](sources.json) · [How to evaluate a match](../docs/RESEARCH.md)

## Input files

Use one copied `players` tree or a ZIP containing the original files for **one account**. Keep the system file and one account directory. A ZIP may have an outer folder. Multiple accounts can cause duplicate store errors.

| Location | Files |
|---|---|
| players root | `s.1.0.cod26.txt` |
| account, binary profiles | `g.cod26.1.0.b`, `g.cod26.pm.1.0.b`, `g.cod26.1.0.l.b`, `g.cod26.pm.1.0.l.b` |
| account, text | `g.cod26.1.0.txt`, `g.cod26.1.0.l.txt`, `g.cod26.pm.1.0.l.txt` |
| account, databases | `favoritesettings.cod26.2.cdb`, `settingspresets.cod26.2.cdb`, `colorpreset.cod26.2.cdb` |
| account, bindings | `keybinds.cod26.kb` |

The whole-player reader expects all twelve stores. The keybind view covers the observed header. The three database files and the keybind header are outside the profile and native assignment counts. The public archive is a research snapshot with text substitutions. Supply your own unmodified binary files to these commands.

## Export and verify

Run from the repository root. Use fresh output paths **outside** the repository and the live folder. These exports can contain identifiers, values and hardware information. Keep them private.

```powershell
$zip = Read-Host 'Full path to a copied ZIP'
$base = Join-Path $env:LOCALAPPDATA ('COD26-Read-' + [guid]::NewGuid().ToString('N'))
python -B decoder/read_player.py $zip "$base.txt"
python -B decoder/reference.py $zip $base
python -B decoder/validate_export.py $zip $base
```

The first command writes a plain-text inventory. The second writes `COD26-Reference.txt`, `COD26-Field-Map.json` and `COD26-Unresolved.txt` into a new directory. The last checks the export against the supplied bytes. For a single binary, use `python -B tools/read_profile.py PATH` from the project root.

## Interpret the output

- [names.tsv](names.tsv) gives each proposed spelling, evidence key and supported schemas. A schema combines title, store, section, suffix and payload kind. M and P denote main and PM. L denotes the local variant.
- [reference.py](reference.py) separates native or corroborated labels, historical matches, candidates and unidentified fields. A descriptive hint such as “timestamp-like word” can appear on an unresolved ID. UI aliases can differ from the matched spelling.
- [menu_pages.tsv](menu_pages.tsv) records menu links. [option_registry.tsv](option_registry.tsv) and [registry_en.tsv](registry_en.tsv) contain historical option definitions and English labels. The editor applies [additional placement rules](../reencode/STANDARD.md).
- [DLOG.md](DLOG.md) documents an older game's tab bitmask and the limits of interpreting it in COD26.
