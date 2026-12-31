<p align="center"><img src="icons/app-icon.png" width="120" alt="VODKA Profile Manager icon"></p>
<h1 align="center">VODKA Profile Manager</h1>
<p align="center">Independent saves, mod profiles and safe deployment for VODKA on Windows.</p>
<p align="center">
  <a href="https://github.com/Premium-Slice/VODKA-Profile-Manager/releases"><img alt="Releases" src="https://img.shields.io/github/v/release/Premium-Slice/VODKA-Profile-Manager?include_prereleases&amp;label=release"></a>
  <a href="https://github.com/Premium-Slice/VODKA-Profile-Manager/actions/workflows/build.yml"><img alt="Windows build and tests" src="https://github.com/Premium-Slice/VODKA-Profile-Manager/actions/workflows/build.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>
<p align="center"><a href="https://github.com/Premium-Slice/VODKA-Profile-Manager/releases"><strong>Download from GitHub Releases</strong></a></p>

**Version 1.0.0-rc.9 — Secure updates & notification (source).** Unofficial community application. RC9 uses native Windows certificate validation for official downloads and a discreet update indicator. RC8 replaces VIMP with a managed FasterMP native client and shows the full main window on first paint. RC7's verified manager updater and mod library, RC6's installation review and RC5's low-overhead game monitoring are retained. No game or third-party executable files are bundled.

## Run

- For an end-user release, download the Windows EXE and `SHA256SUMS.txt` from the repository's Releases page after a maintainer publishes a tested build. The EXE is unsigned; verify its checksum and source before running it.
- To run this source package, install Windows Python 3.10+ with Tk, extract the files and double-click `Start Manager.cmd`. Python 3.12 x64 is recommended for building.
- To build locally, run `Build Windows EXE.cmd`; the script uses a local virtual environment and creates `dist\VODKA Profile Manager.exe`. Or use the included GitHub Actions workflow to build natively on Windows. GitHub Actions has successfully compiled the Windows executable; the maintainer has tested it on their PC.

**Before updating:** close all game and multiplayer launchers and back up `%LOCALAPPDATA%\VodkaProfileManager` and your actual live save directory separately. Existing data is reused; no personal installation path is hardcoded.

## Manager updates

The standalone Windows EXE checks official published GitHub releases once at startup, when the game is closed. If a newer published release is available, a teal circular-arrow icon with a green notification dot appears in the top-right toolbar. Click it to review and approve the update; no startup pop-up or automatic download. Settings → About provides a manual check and an automatic-check preference (enabled by default). Windows builds use native certificate-chain validation. If verification fails, check the Windows clock, time zone, and system updates; use the official GitHub Releases page manually only if the browser verifies HTTPS. Certificate checks are never bypassed. Installation requires confirmation, verifies the release asset size and SHA-256, and replaces the executable after the manager exits; profiles, backups and live game files are left alone. The previous executable is retained in a sibling `.vpm-update-…` folder as `previous.exe` for manual recovery. Release candidates receive newer RC or stable releases; stable installations receive stable releases only. Source installations can check for updates but must update manually. Draft releases are not offered. The program is unsigned; the checksum verifies the GitHub-published asset, not independent publisher signing.

## FasterMP setup

1. Close VODKA and any external multiplayer launcher. Select **Multiplayer → Install FasterMP**.
2. Choose **Download / update FasterMP** or download the Windows manual client ZIP from [the official page](https://fastermp.app/download) and use **Import verified ZIP**. The import requires the current official checksum list; old or changed packages fail verification. No launcher executable or script is run.
3. Enable native mods in VODKA. Clear external extra-mod folders before deploying. Start Multiplayer, launch the game through VODKA, then press F8 to open the server browser. Only join servers you trust.
4. Switching to another profile removes the multiplayer DLLs from managed live runtime folders. Legacy VIMP packages and installed launchers are not deleted, but they are not used; the old configured launcher path is retained only to detect a running process. If foreign multiplayer files are detected in a single-player deployment, use Settings → Paths to back up and clear uncertain ownership before switching.
5. The client can update itself or switch builds while playing; update the stored pair from this dialog before redeploying to avoid reverting the live build. The manager does not silently copy downloaded or runtime-modified code back into its library. Multiplayer local saves are isolated and backed up, not synchronized into story profiles. Server progress and files outside managed paths are not controlled.

The manager passes FasterMP’s documented session usage-count opt-out (`FASTERMP_NO_ANALYTICS=1`) when it starts VODKA. FasterMP's crash-report controls are separate; consult its [download and privacy details](https://fastermp.app/download). Native mods run with the game's permissions. Official SHA-256 verification checks file integrity, not an independent publisher signature.

## Main features

- **Low-overhead gameplay monitoring:** native Windows process snapshots, ten-second in-game checks, and deferred background profile discovery. Automatic save synchronization resumes after confirmed exit. No game priority or affinity changes.

- **Vanilla:** permanent, unmodified-profile intent; original internal storage key preserved.
- **Multiplayer:** permanent FasterMP profile, separate from ordinary save/mod controls. The official two-DLL client is downloaded or imported into the profile, verified against the official ZIP and DLL SHA-256 hashes, and deployed only for Multiplayer. Use the normal VODKA launcher, load into the world, and press F8. No VIMP installer or launcher is used.
- **Sandbox:** Kerosene (God Mode/Client Menu) is optional; F4 opens its in-game menu when installed and enabled. Dismiss the reminder or restore it in Settings → General. More custom profiles, drag grouping, editable save labels, clone, import, export and recovery.
- **Deploy:** apply the selected independent save environment and managed mods without launching. Appears for different profiles, changed snapshots, or detected mod/deployment metadata changes. Active records the last managed deployment, not proof of pristine game files.
- **Mod management:** right-click a mod to Copy, Cut, Paste, open its INI settings or folder, enable/disable, or Delete (archive). Right-click a destination profile or its Mods section to paste, including empty profiles. Copy and Cut preserve the complete package and enabled state; duplicates are never overwritten. Deploy to apply changes. Import, replace and recover packages, and check/update Kerosene and FasterMP with explicit approval. Previous managed client packages can be recovered.
- **Backup and recovery:** free-space preflight, staging journal, prominent recovery lockout, raw archive visibility, rolling routine backups (one per relevant history group by default), explicit legacy-history cleanup, storage totals and automatic exit sync. Initial safety backups and explicitly deleted items remain recoverable.
- **Portability:** Settings > General allows full profile ZIP export/import; binary inclusion is optional. Imported profiles never deploy automatically.
- **Settings:** General, Paths, Backups, About; interface font/icon scaling applies after restart. Verify changed installation backs up live files and clears ownership; Copy diagnostic information supplies a path-free summary. No telemetry.

## Starter save

Private test packages may include a user-supplied Free Roam archive verified by checksum. Public source packages omit it pending privacy and redistribution review. See `starter_saves/README.md`. When included, Free Roam is seeded once into an empty Sandbox profile; existing saves are never replaced and a deleted starter is not recreated. You can import a ZIP or folder of your choice. The starter action explains the omission when the file is absent.

## Safety and limitations

**After a VODKA update:** close both launchers and the game. If the manager displays “Review required”, use Settings → Paths → Configure (or Verify changed installation). Confirm the real paths, back up and clear ownership if live saves may belong to another profile, then deploy the intended save. Recovery backups are unassigned and can be imported from Backups & recovery. Only retain existing ownership when you know the live saves belong to that exact profile. For Sandbox, VODKA → Mods must allow native mods, and Extra mods folder must be empty so external mods cannot bypass profile isolation. The manager leaves those launcher preferences unchanged.

This tool manages known VODKA save and runtime locations, not every possible external loader, VISE or server-managed mod. The manager blocks recognized running processes, but process-name checks cannot guarantee all games are stopped. Do not open a game while it is moving files. FasterMP gameplay, server compatibility and real Windows installation behavior need independent verification. Save switching preserves whole native save environments; use in-game Load Game for a specific slot. Normal save deletion is recoverable (native shared slots may be hidden); permanent archive deletion is explicitly confirmed. Low-space checks estimate required bytes with a safety margin; separate backups remain essential. Metadata-based pending checks cannot detect every possible same-size, same-timestamp modification. Unrecognized configuration or newly generated files are not synced. Read `docs/TESTING.md` before publishing a stable release.

## Development

The source is intentionally kept in the root to preserve existing resource and test lookup. Python standard library + Tk at runtime; PyInstaller is build-only. Run `python -m unittest discover -v` (use Xvfb on Linux). The CI workflow runs synthetic regression tests and compiles an unsigned Windows EXE, attaching it and its SHA-256 to a **draft** prerelease for tag pushes. The workflow has passed on GitHub on both Linux and Windows. See `docs/PUBLISHING.md`, `docs/TESTING.md`, `CHANGELOG.md`, `SECURITY.md` and `THIRD_PARTY.md`.

The MIT license applies to the original project code, not third-party games, mods, save data or trademarks. No official affiliation is claimed.

### Settings appearance
The default interface scale is 125%; valid saved preferences are retained. Settings uses custom dark navigation, a DPI-aware window size, and independently scrollable pages on smaller displays. Changes to interface scale apply after restarting.

