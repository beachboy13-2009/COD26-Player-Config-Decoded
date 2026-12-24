# How the menu connects to stored settings

[Editor guide](README.md) · [Full access table](../data/editor-coverage.csv)

A menu row, a stored assignment and a writable control are different units. Quick Settings may repeat a row from another tab. One menu row may group several stored versions. A heading or in-game action may have no stored value.

| Layer | Purpose |
|---|---|
| [Menu pages](../decoder/menu_pages.tsv) | Candidate placements and original links |
| [Standard view](standard.py) and [additional rows](branches.py) | Refined links, roles, captions and placement of hidden controls |
| [Display rules](menu/display.js) | Conversion between raw units and display units, captions and visible slider steps |
| [Base rules](controls.tsv) and [expanded rules](expanded.tsv) | Direct domains and donor-only signatures validated by [catalog.py](catalog.py) and [stage.py](stage.py) |
| [Experimental signatures](experimental.tsv) | Opt-in trials guarded by [experimental.py](experimental.py) |
| [Import rules](presets.py) and [local settings](specifics.py) | Transfer eligibility, identity checks and companion records |

## Access

- **Direct** requires a matching store, section, key including suffix, kind and descriptors. Text rules also check the source comment and protected markers. The writer validates stored values even when the UI uses a different scale.
- **Copy only** permits a compatible donor record. It provides no arbitrary input box under the standard rules.
- **Read only** keeps the ordinary editor from changing that assignment directly. Special import companions are reviewed as part of the supported operation.
- **Experimental** is an overlay on some copy-only and read-only records. A request cannot use two write paths for one record.

The `observed` basis limits tokens to a reviewed set. A menu caption alone cannot establish enum order. The `peer` basis borrows a range or choices from a related control. Such inferences need testing. Cloud rows and protected melee choices retain their restrictions.

## Labels and badges

**Pending** indicates missing evidence. An action, header, account setting, keybind, device label or preset can appear without a direct editor input. The code uses `MW4` for one menu reference. Labels and availability can differ across game builds. **Hidden settings** affects placement only.

**Risky** marks certain bounded settings that import rules keep local. A missing badge gives no guarantee of game acceptance or portability. Free-text device strings, for example, can lack declared limits.
