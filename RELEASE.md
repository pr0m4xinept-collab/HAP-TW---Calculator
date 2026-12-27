# Safe release procedure

1. Fetch main and create a dated backup branch from its current commit.
2. Run `python3 tests/release_gate.py --next` to calculate the next version. Existing unpublished versions must be reconciled before renumbering.
3. Prepare candidate on development branch; preserve storage schema and existing features.
4. Require successful HAP validation for the exact candidate commit. Static checks do not prove functionality.
5. Record browser tests for map selection, Top 10, backup/export/import, migration, calculators and Tampermonkey. Use disposable test data.
6. Open a pull request and obtain explicit owner approval before merge. Never bypass failed checks.
7. Verify GitHub Pages after merge; revert through a reviewed PR if needed.

No deployment workflow or automatic merge is enabled. Branch protection must be configured separately. Never upload personal map backups.
