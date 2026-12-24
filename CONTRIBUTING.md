# Contributing

Start with the [unresolved profile records](data/UNRESOLVED.md), [menu coverage](data/editor-coverage.csv) or [research guide](docs/RESEARCH.md). Open an issue to share a lead or submit a pull request for a reproducible change.

## Evidence for a change

- **Profile name** — Include the exact store, section, ID, suffix, descriptors and payload kind. Give the spelling, the evidence for it and a stable source link where possible. Separate literal citations from inferred names.
- **Menu mapping** — Include the build, menu path and input device. Describe a single change and its reversal in copies. Check other stored versions and mirrored rows.
- **Editing rule** — Document the accepted type, domain and conversion. Add tests for valid edits, rejected values, changed descriptors and preservation of unrelated records. A spelling alone cannot authorize a write.
- **Persistence** — Compare the staged result with a new copy taken after exit. Identify manual changes separately. A game can rewrite a record even when the ZIP verified successfully.

Keep raw player folders, files, screenshots with account details, logs, device IDs, private ZIPs, game executables and generated exports out of issues and commits. Use small synthetic test cases. Work on temporary copies for live-mode tests.

## Update the reference

Keep the original `archive/` and its checksum unchanged. The public [layout](data/profile-layout.csv) preserves the original binary signatures and source lines. Update [names.tsv](decoder/names.tsv) and [sources.json](decoder/sources.json) for a newly supported name. Use [the editor catalogs](reencode/STANDARD.md) for access changes. The generator reads the public archive and metadata. It needs no player inputs.

From the repository root, regenerate the views and check the results.

```sh
python -B tools/rebuild.py --write
python -B tools/verify.py
git diff --stat
```

Review the actual diff, especially new domain rules and generated files. Update the project summary if counts change. The historical release notes describe past versions.

## Tests

Use Python 3.12 and Node.js for the JavaScript checks. From the repository root, run each suite in its own directory.

```sh
cd decoder
python -B -m unittest discover
cd ../reencode
python -B -m unittest discover
node test_menu_ui.cjs
node test_standard_ui.cjs
```

Tests marked for a private fixture skip in a public checkout. The ordinary suite uses generated temporary files. Leave `COD26_PACK` unset unless you have the exact multi-snapshot research fixture. The optional `COD26_INPUT_ZIP` integration test accepts a copied twelve-store ZIP.

For an interface change, also try a ZIP-mode edit, inspect the review and verify the generated trial. For a folder change, use the [copied-folder rehearsal](reencode/README.md#windows-live-mode) and check that backup and rollback preserve unrelated files.

To compare a copied ZIP with the reference layout, run `python -B tools/verify.py --input-zip INPUT.zip` from the root. This optional read-only check compares each editor signature, access category, experimental guide and menu link. A mismatch can indicate another game build. The check prints no player values.
