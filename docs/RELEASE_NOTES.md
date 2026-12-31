# RC8 — FasterMP multiplayer & startup polish

- Show the full Profile Manager window at its saved size on startup; remove retired VIMP discovery and unnecessary startup save scans.
- Replace VIMP with FasterMP, installed from the official manual Windows ZIP. Verify ZIP and both DLLs against published SHA-256 hashes. No external installer is executed.
- The protected Multiplayer profile deploys FasterMP only there, then starts normal VODKA. Press F8 in-game. Previous packages stay recoverable; existing VIMP files are not deleted.
- Retains RC7 automatic manager update, optional Kerosene reminder, and mod context menu. RC6 path review and low-overhead game monitoring are unchanged.

**Test prerelease:** unsigned Windows executable. Back up manager data and live game saves. Actual FasterMP gameplay, joining a server, and the RC7 → RC8 automatic update still need Windows acceptance testing.
