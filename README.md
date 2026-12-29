# RC11 FIX1 — isolated test candidate

The exact RC11 remains in preview/A113-RC11. This separate, non-production branch fixes a confirmed startup/reload JavaScript error: the Growth module's warehouse table attempted to insert after a missing `h2 + p` node. It uses a robust existing heading fallback and preserves all other application code. Title identifies FIX1. The test verifies actual warehouse visibility and all 30 rows, then exercises map, backup and reload. No deployment, no merge to main, no real game actions. SHA-256: 2a1b8b29ba767609b0c6ee4a751dcbfab5334c8489029637ad8cb5e8617aefc8.
