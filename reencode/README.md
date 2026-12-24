# COD26 settings editor

[Project home](../README.md) · [Access by setting](../data/editor-coverage.csv) · [Experimental controls](EXPERIMENTAL.md) · [Menu mapping](STANDARD.md)

The editor runs a local web server on a random loopback port. Keep the terminal open and the printed address private. Use Python 3.12 with the standard library. Run the examples below **from this directory** with the adjacent `decoder` directory in place.

**Choose the source carefully.** With no ZIP arguments, the launcher opens Windows live mode. **Swap** replaces the whole selected `players` directory. Keep an independent backup outside the game and the editor's app data before trying it.

## ZIP mode

Pick a ZIP with `python -B open_menu.py` (requires Tk), or use PowerShell to choose the output location.

```powershell
$zip = Read-Host 'Full path to a copied twelve-store ZIP'
$out = Join-Path $env:LOCALAPPDATA ('COD26-Menu-' + [guid]::NewGuid().ToString('N'))
python -B menu_editor.py $zip $out
```

Use a [single-account copy](../decoder/README.md#input-files) with the original binary stores. The public research ZIP contains decoded text in their place. ZIP mode writes a fresh workspace and leaves the input ZIP alone. Add `--donor OTHER.zip` for compatible copied profile values, or `--no-browser` to open the printed address yourself.

1. Search for a setting or browse its category. **Saved version** selects one stored variant. Changing one variant leaves its siblings alone.
2. **Hidden settings** adds entries to the categories. **Developer details** shows record IDs, access filters and the All records view. **Experimental edits** unlocks the [separate trial controls](EXPERIMENTAL.md) after confirmation. Visibility alone grants no write access.
3. Open **Review changes**, check the destination and undo any unwanted edits. Choose **Generate config** and confirm. Each build creates a new `trial-*` folder under the output path printed at launch.
4. Find the result in `trial-*/staged.zip`. The same folder holds `plan.json` and `readback/`. The session and readback each have a menu-ordered `COD26-Menu-Reference.txt`.

To replay a saved ZIP trial, use its original input, the **trial directory**, and the same donor options used at build time.

```powershell
$trial = Join-Path $out (Read-Host 'Trial folder name')
python -B menu_editor.py $zip $trial --verify
```

## Windows live mode

Close Call of Duty. Double-click **COD26-Editor.bat** or run `python -B menu_editor.py`. The console shows the app data path. The editor retrieves the players tree and opens the account with the newest store writes. Check the account before editing. Switching accounts discards the draft after confirmation.

To rehearse the complete workflow on a **copy**, point `--players` at the copied directory containing `s.1.0.cod26.txt`. Use an independent app data directory. Optional `--account` takes the numeric account folder name.

```powershell
$copy = Read-Host 'Path to your separate copy of players'
$work = Join-Path $env:LOCALAPPDATA ('COD26-Rehearsal-' + [guid]::NewGuid().ToString('N'))
python -B menu_editor.py --players $copy --data $work
```

1. **Back up** saves a named copy of the retrieved folder. The editor checks that the source still matches the session.
2. Edit, review and **Generate config**. This builds a separate complete folder. **Open folder** shows the output. **Download config** exports the result for private use.
3. **Verify generated config** replays the plan, checks staged bytes and readback, and compares the generated tree with the source. Inspect `CHANGES.txt`. Stop here if you only want a staged copy.
4. **Swap** installs the generated tree. The editor rechecks the trial, checks for known game processes and verifies that the source is unchanged. It prepares a sibling directory, archives the original folder, renames the replacement and verifies it. A cross-volume archive can involve copying and deleting the old tree. Leave the terminal open until the operation finishes.
5. After success, **Back to settings** retrieves a fresh snapshot. **Close app** stops the server. You can also stop it with Ctrl+C when idle.

### Backups and rollback

The default Windows app data folder is `%LOCALAPPDATA%\COD26-Editor`. An explicit `--data` overrides it.

| Location | Contents |
|---|---|
| `sessions/<session>/trial-*/` | Generated players tree, plan, staged ZIP, readback and change report |
| `archive/<entry>/players/` | Named backup or the full tree from before a swap |
| `state.json` | State used to recognize previous snapshots and swaps |

If the install fails after moving the original, the editor attempts restoration. If restoration fails, follow the reported archive path. To undo a successful swap, close the game and editor, move the current `players` folder aside, and copy the chosen archive's **players** folder back to its original location. Check its contents before launching. Keep the archive until you confirm recovery.

## Import and sharing

**Import** previews differences from a compatible backup, folder or ZIP. Check which PC and player it recognized. The [local rules](specifics.tsv) keep device, player and game-specific information separate. Vendor-specific settings also depend on the destination GPU. The preview identifies skipped settings. A supported aim-assist import can carry the associated change flag. Check the full review before generating.

**Share settings** creates a filtered twelve-store ZIP under a placeholder account number. It can include pending changes. The filter removes known identifiers and selected device and account data. Unknown fields can still contain personal information. Review the result privately. Never post backups, full downloads, plans, change logs or session folders in issues.

## Other workflows

- **Plain text** — Run `python -B player_text.py init INPUT.zip WORK`, edit the generated views within their permitted domains, then use `python -B player_text.py build WORK TRIAL` and `python -B player_text.py verify WORK TRIAL`. Use fresh paths outside the repo. This workflow has no Swap step.
- **Selective recovery** — `recover.py` compares directly editable values across snapshots. `transfer.py` handles eligible copy-only values. Run either with `--help` to see the supported operations.
- **Portable Windows build** — `python -B pack_portable.py --smoke` downloads and checks a pinned Windows x64 Python runtime, packages an allowlist of source files and tests the launcher with a synthetic folder. The default ZIP is under `%LOCALAPPDATA%\COD26-Research\dist`. Keep build outputs outside Git.

Verification establishes what the tools wrote. Check the game separately for acceptance, persistence and effects. Changing the file can still lead to a reset.
