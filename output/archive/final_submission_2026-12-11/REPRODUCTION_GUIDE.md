# Safe reproduction guide

Run from the project root, or pass the script by absolute path:

```powershell
python review_output/final_submission_2026-12-11/scripts/build_revision_bundle_safe.py
```

The safe builder reads the retained source tables and revised outputs, writes only under `review_output/final_submission_2026-12-11/`, applies `reassess_bindingdb_safe.py` after copying the tables, runs the validator into a new timestamped `validation_runs/` directory, then writes and verifies a version-specific SHA-256 manifest. It does not invoke the legacy in-place `review_output/build_revision_bundle.py` or `review_output/reassess_bindingdb.py`.

The BindingDB step is intentionally last among table transformations. It marks only the Haloperidol human alpha-2B adrenergic receptor Ki 480 nM row as externally corroborated. The other cache-matched rows remain cache-only. Rebuilding the version therefore cannot restore the earlier status that repeated one external link across all Haloperidol rows.

For a standalone validation run, choose a new, empty output directory:

```powershell
python review_output/final_submission_2026-12-11/scripts/validate_project.py `
  --source-root C:\Users\user\Desktop\20251272_data_mining `
  --output-root C:\Users\user\Desktop\20251272_data_mining\review_output\final_submission_2026-12-11\validation_runs\manual_run_01
```

The safe validator reads source CSVs and figures without rewriting them. It refuses a nonempty output directory and refuses output paths inside the source `data`, `experiment`, or `report` trees. Use a new output folder for each run.

The original `experiment/audit/validate_project.py` remains untouched. It writes audit products into its adjacent project audit/report locations; do not use that legacy entry point for isolated verification. The modified, versioned copy is `scripts/validate_project.py` in this bundle and writes to the explicitly supplied empty output root.

`source_original_sha256_manifest.csv` preserves the pre-change 84-file inventory. `sha256_manifest.csv` lists delivered version files (excluding itself); `sha256_manifest_sha256.txt` records the manifest's own digest.
