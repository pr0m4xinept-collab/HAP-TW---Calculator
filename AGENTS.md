# HAP Continuous Development System
- Read CHECKPOINT.json and inspect current source before changes.
- Never remove working features; preserve map storage keys and backup compatibility.
- Create a backup ref before each release. Develop on a separate branch.
- Run automated checks and record physical browser tests separately. Never claim unperformed tests.
- Require explicit owner approval and successful tests before merging to main.
- Never commit personal map data, credentials or local backups.
- Increment version only for actual releases; update checkpoint and changelog.
- Rollback via reviewed revert; preserve user data.
