# RC5 — Gameplay performance hotfix

- Native Windows process snapshots replace repeated `tasklist.exe` launches.
- Gameplay checks run at ten-second intervals; background folder discovery and pending mod inventory checks are deferred until exit.
- Two clean process observations confirm session exit; fresh safety checks still run before save operations.
- External VODKA/VIMP launches no longer inherit PyInstaller's private DLL search directory or bundled runtime paths. Console process group is independent, but Task Manager may still group the game under its parent.

**Validation:** automated tests and a Windows build are required; actual gameplay performance has not been measured. Back up saves before testing this unsigned prerelease. VIMP data isolation and broader compatibility remain unverified. Public builds omit the unapproved starter archive.
