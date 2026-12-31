# 1.0.0-rc.9 — Secure updates & notification

- Use native Windows certificate validation for official HTTPS release and mod downloads, retaining host restrictions and SHA-256 checks. Never bypass expired or otherwise invalid certificates.
- Show a circular-arrow update icon with a green notification dot only when a newer eligible release is found. Startup checks run in the background, with no automatic prompt or download.
- Clicking the indicator opens the existing confirmation flow. Manual certificate failures provide clock/Windows Update guidance and an official browser download option.
- Add certificate-safety, icon, notification, live release API and packaged Windows HTTPS regression checks.

# 1.0.0-rc.8 — FasterMP & startup polish

- Keep the root window hidden until its saved geometry and full widget layout are ready; eliminate the initial tiny window and retired VIMP launcher discovery. Skip unnecessary alternate-save scans when Vanilla already has known saves.
- Replace the VIMP launcher workflow with verified FasterMP client installation / update and normal VODKA launch. Open F8 in-game for multiplayer.
- Verify official ZIP and DLL hashes; deploy only the two known native DLLs from the dedicated Multiplayer package, retain previous packages for recovery, and keep legacy VIMP files backed up and unused.
- Detect FasterMP and legacy VIMP files outside Multiplayer. Keep protected save environments and prior updater/gameplay safeguards intact.

# 1.0.0-rc.7 — Manager updater & mod library

- Check official published releases on startup or from Settings → About; verify size and SHA-256, stage the update, restart after replacing the standalone Windows EXE, and retain the previous executable.
- Allow Sandbox without Kerosene; dismiss its reminder and restore it in Settings → General without changing the actual mod state.
- Right-click mods to copy, cut, paste, edit detected INI files, open folders, enable/disable, or archive for recovery. Paste into another profile or an empty Mods section; refuse duplicates.
- Preserve full packages and disabled state during transfer. Leave deployed files untouched until the user deploys.
- Keep prior installation-review and low-overhead game monitoring safeguards.

# 1.0.0-rc.6 — Installation update & VIMP isolation hotfix

- Make the Paths fields and Browse buttons editable during an existing deployment. Back up before changing a bound installation or confirming a replaced executable.
- Clearly flag an outdated deployment; if ownership is uncertain, preserve live saves and mods in an unassigned recovery backup before clearing it. Permit retaining ownership only after explicit confirmation of unchanged locations and no detected native VIMP session.
- Detect VIMP/SixM/VodkaMP plugins and VIMP's server-mod state outside Multiplayer; do not synchronize potentially mixed live saves into a single-player profile. Refuse to deploy VIMP inside a single-player profile.
- Validate VODKA's selected runtime, data path, native mods preference and extra mods folder before starting a profile. Do not rewrite the official launcher settings or move external mod folders.
- Keep the standalone VIMP launcher for server selection. Keep RC5's low-overhead in-game monitoring unchanged.
- Add update, path review, recovery, mod isolation and editable-path regression tests.

# 1.0.0-rc.5 — Gameplay performance hotfix

- Replace recurring tasklist subprocesses with a native Windows process snapshot; check every ten seconds during gameplay.
- Defer background folder discovery and pending mod inventories until the game exits. Preserve fresh process checks before file operations and require two clean observations before automatic exit sync.
- Isolate the external launch from PyInstaller DLL search and private environment paths, with an independent console process group. Task Manager may still group child processes.
- Add native-process, launch-environment and gameplay-monitoring regression coverage. Real-world FPS and frametime measurements remain required.

# 1.0.0-rc.4 — Settings layout

- Explicit 125% default interface scale; preserve a valid existing user selection.
- Replace native Settings notebook with rounded dark navigation/action buttons and a borderless panel. Size Settings according to DPI and screen limits (900 × 720 at 96 DPI). Keep footer visible, support keyboard navigation and scroll only when needed.
- No changes to save deployment, backups, or mod installation.

# 1.0.0-rc.3 — Release polish

- Keep one routine recovery point per deployment profile, synchronized save environment and managed configuration file by default. Reuse matching deployment backups and retain initial/manual recovery copies. Existing history can be reviewed before cleanup.
- Restyle and resize the Settings notebook, with dark padded tabs.
- Move the Kerosene installation guide into the installed-mod update dialog.
- Use Kerosene (God Mode/Client Menu) and retain the F4 instruction.
- Seed the supplied Free Roam save once into an empty Sandbox, when the archive is present; never overwrite existing progress or resurrect a deleted starter.

# 1.0.0-rc.2 — Release hardening

- Free-space preflight, journal before destination staging, recovery banner and launch lockout, byte-verified removal of redundant old copies, catalog of raw archives and storage totals.
- Pending deployment checks for changed enabled mod packages, independent save snapshots, installation metadata and known live mod files. Preserve live files if an active profile directory is missing or executable/path baseline changes.
- Profile ZIP import/export, optional mod binaries, archived mod replacement and rollback, explicit Kerosene and VIMP update actions. VIMP external installer rollback is not supported.
- Tabbed Settings, interface font/icon scaling, reset to Vanilla, local rotating diagnostic log and allowlisted clipboard summary.
- GitHub-ready workflow, pinned build tool, MIT license, issue templates, checksums and draft prerelease instructions. Public source excludes the unreviewed private starter archive.
- Native Windows and VIMP integration still require acceptance testing.

---

# VODKA Profile Manager v0.9 — Reliability update

## Install / update

Close the game, VODKA, VIMP/SixM and the old manager. Copy `%LOCALAPPDATA%\VodkaProfileManager` and your actual VODKA data folder to a separate safe location. Extract into a new permanent application folder, then run `Start Manager.cmd` using Windows Python 3.10+ with Tk. The app uses the same profile data location and internal Vanilla key (`Story Mode`); no migration or third-party Python packages are needed. The shortcut creation control has been removed from Settings for this release; shortcut setup will be revisited with the EXE.

## Reliability changes

- **Backups & recovery:** use the overlapping-squares icon next to Settings, or Settings → Backups & recovery. The list shows backup copies, archived saves, archived profiles and new pre-sync progress copies with known owners, timestamps and size. Restore a copy creates a new independent save in the chosen profile, or a recovered profile with its previous settings where recorded. No restore deploys live files. Older backups may have unknown origins; older deleted profiles may lack original UI metadata. Backups preserve full native save sets; runtime files in a backup are not deployed by the restore action. Some raw transaction/staging archives and pre-v0.9 sync archives are not catalogued; they remain accessible in the manager's archive folder. Hidden native slots can still be restored through the profile card. Empty save environments do not contain importable committed game progress.
- **Retention:** Backup retention / cleanup lets you save a keep-count (default 10) and review old backup copies before explicitly authorizing permanent deletion. It does not run automatically. Unknown-origin backups, the setup backup, each known profile's oldest and newest copies, and all archive items are protected. Cleanup is blocked during interrupted transactions. Listed sizes exclude uncatalogued raw archives; this is not a total disk-usage meter.
- **Automatic synchronization:** after detected game and launcher closure, while the manager remains open, it checks the actual data path, compares save/storage trees by content, and copies changed live progress to the active save environment using a recoverable journal. The previous stored progress is archived and available in recovery. No-op synchronization does not produce another save archive. A fresh process check happens before the sync commit. Unexpected empty live saves are refused if stored progress exists. Sync is deferred during other dialogs/operations or text editing. Use Backups & recovery → Sync active profile if the manager was closed when the game exited. Profile switching still synchronizes as a fallback. Process names cannot guarantee detection of all renamed/external game processes; do not open the game during file operations.
- **Mod configurations:** after a deployment made with v0.9, the manager records uniquely owned, existing packaged configuration files (`.ini`, `.json`, `.cfg`, `.toml`, `.yaml`, `.yml`, `.xml`, `.conf`, up to 16 MiB each). Changes to these files inside the managed runtime mods directory are copied back into that profile's library, with the prior config archived. If the library file was independently edited or ownership is ambiguous, it is not overwritten. Binaries, scripts, new/generated files, logs and configuration outside the managed directory are not synced. Existing v0.8 deployments lack the ownership manifest; relaunch the profile through v0.9 before testing this feature. Vanilla has no mod configuration syncing.
- **Background work:** profile preparation and launch, file/folder save and mod imports, current-save inspection/import, save cloning/export, synchronization and recovery scanning/restoration/cleanup run in serialized worker threads. The UI shows a responsive progress dialog and blocks conflicting actions until completion. No unsafe mid-transaction cancellation. Some lightweight discovery, metadata rendering, initial assignment, legacy recovery and local Kerosene installation work still use the UI thread. Progress is indeterminate, not an estimated percentage.
- **Application icon:** retain PNG and multi-resolution ICO, apply the ICO directly to the Tk window and set both native Windows small/large window icons via WM_SETICON on the wrapper window. Windows rendering has not been verified here. The eventual EXE must also embed the ICO as its executable resource.

## Windows acceptance tests (use disposable copies)

1. Verify Vanilla, existing profiles, saves and mods are unchanged. Check the title bar, taskbar and Alt+Tab icon. No shortcut needs to be created.
2. Create a disposable profile or clone an existing save, launch it and make a small in-game change. Save, then close the game AND all launchers while keeping the manager open. After the synchronization finishes, open the stored profile data (not the live folder) and verify its modified save files. Switch to another disposable profile and back; verify progress. A second manual Sync active profile should report already synchronized.
3. Open Backups & recovery. Verify the origin and timestamp, select a backup or previous synchronized progress, choose a disposable destination and Restore a copy. Confirm the restored entry appears and the active deployment stays the same. Test an archived inactive save/profile similarly. Do not use Vanilla for destructive testing.
4. Open Backup retention / cleanup, choose a small keep count, review the proposed deletions, then **Cancel**. Confirm no files were deleted. Only test confirmed cleanup on a separately backed-up test installation.
5. For a trusted mod containing an existing configuration file, deploy a disposable profile with v0.9. Change an actual setting in game (or edit the deployed config with the game closed), then sync. Switch away and back to confirm the setting persists. A newly generated file or external config is not supported by this first adapter. Do not modify executable plugins for this test.
6. Import a sizable trusted archive or export/clone a disposable save. The progress indicator should animate and the window remain responsive; overlapping operations and closing during a file operation should be blocked. After completion, ordinary controls should work again. Report any lingering Windows flicker.

Verification: 75 automated tests passed under Linux/Xvfb (64 existing tests, with asynchronous expectations adjusted, plus 11 new tests). The test suite uses synthetic data; no live Windows VODKA, VIMP, or Kerosene integration was tested. See TEST_RESULTS.txt. Native slot selection, unrecognized external loader isolation, actual multiplayer integration and standalone packaging remain future work. No personal paths from screenshots were used.

---

# VODKA Profile Manager v0.8 — Windows usability update

Close VODKA, SixM/VIMP and the manager. Back up `%LOCALAPPDATA%\VodkaProfileManager` and the actual VODKA save folder. Extract this release into a new permanent program folder and run `Start Manager.cmd`. Python 3.10+ with Tk remains required. No extra runtime packages or personal paths.

- **Vanilla** is the display name of the permanent unmodified profile. Its existing internal key and folder (`Story Mode`) are deliberately unchanged, preserving older save references, backups and active-state records. The profile stays pinned and cannot be deleted or assigned managed mods. The new display name is reserved for this profile; an existing custom profile with that name is identified separately.
- Import Save and Import Mod now offer native file and folder pickers through a Browse menu, with the last directory remembered separately. Pasting paths still works. The optional Windows shell-drop handler accepts a single file/folder into the path field; it does not import or run anything without explicit confirmation. If shell-drop registration fails, browsing still works.
- The Active indicator and footer show the last managed deployment, not simply the selected profile or a guarantee about unmanaged changes. Game/launcher process checks run on a worker thread. Start is disabled while recognized processes are running, while initially checking or when the process check fails; after closure save information refreshes. The actual launch still performs a fresh process check. Do not rely on name-based detection for renamed executables.
- New application artwork is embedded as a PNG and multi-resolution ICO. Settings → Create desktop companion shortcut creates a Windows `.lnk` via WScript.Shell with this icon (uses the actual Windows Desktop special folder).
- This release does not change the save-deployment engine. Automatic synchronization on game exit, a dedicated backup/recovery manager, background file-copy operations, drag-to-launch and the standalone executable remain future work. Native slot selection and external mod-loader limitations remain.

## Windows acceptance tests

1. **Backup first.** Use a disposable Sandbox clone or fresh custom profile. Confirm Vanilla still shows your previous saves and that existing mod assignments and profile groups remain unchanged.
2. **Native pickers.** In the mod import dialog choose Browse → Browse for file; check Downloads/Quick Access and select a known trusted ZIP or DLL. Cancel a selection and verify nothing changes. Choose Browse for folder and confirm the path is filled. Repeat for saves; reopen to check remembered locations.
3. **Explorer drop.** Drag a ZIP or folder from Explorer onto the open import dialog; only the path should change. Cancel without importing. If this fails, report Windows version and whether the manager is elevated (Explorer drops across elevation levels can be blocked).
4. **Active versus selected.** With a disposable profile deployed, select another card without launching. Active stays on the deployed profile. Start the selected disposable profile and verify the Active indicator follows only after successful deployment.
5. **Running state.** Start the launcher; Start should disable shortly. Try selecting another profile; the deployment must stay unchanged. Close the game AND all relevant launchers; Start should re-enable and the save list refresh. Save normally in-game before closing; verify the expected live save appears. Progress is still synced by the existing switch engine, not copied automatically at exit.
6. **Icon / shortcut.** Check title bar and Alt+Tab, then use Settings → Create desktop companion shortcut. Launch the new shortcut; it should open the manager, not the game. Check icon at ordinary and high DPI.
7. **Regression checks.** Toggle mods, reorder/group profiles, export/clone a disposable save and verify Vanilla remains mod-free within the manager's supported deployment scope. Report any flicker, error dialog text or unexpected changes.

Tests were run under Linux/Xvfb using synthetic game directories. Windows shell dialog appearance, actual Explorer file drops, process detection, shortcut creation and live VODKA behavior have not been exercised on Windows here. See TEST_RESULTS.txt for the automated results.

---

# VODKA Profile Manager v0.7 — update notes

Close VODKA, SixM/VIMP and the previous manager. Back up `%LOCALAPPDATA%\VodkaProfileManager` and your actual VODKA save directory. Extract this ZIP into a new program folder and run `Start Manager.cmd`. The existing data location, profile configuration, saves and mod packages are unchanged. No new dependencies or personal paths are introduced.

- The mod list now uses 24-logical-pixel, DPI-scaled rounded checkbox artwork (with seven image sizes) and a larger clickable label area. The native checkbutton retains keyboard focus and toggle behavior. Enabled items are mint green with a checkmark; disabled items have an outlined empty square.
- Profile headers, visible save rows and mod rows are retained and updated in place. Toggling a mod no longer destroys and recreates the expanded profile. Expanding or collapsing Mods shows/hides the existing list. Save edits and additions update the changed rows without remounting the unrelated mod controls. Flat profile additions, removals and reordering preserve other profile cards. Moving profiles into or out of groups can still rebuild that part of the hierarchy because their widget parents change.
- Rounded card backgrounds update their existing canvas polygon rather than deleting and drawing it again. Unchanged footer controls are not reconfigured. A narrow reserved scrollbar gutter avoids a width change and rewrap when the scrollbar appears or disappears; scrolling is still disabled when content fits. The UI no longer forces an idle layout pass before each guarded action.
- No save-container, mod-deployment, installer or backup logic has changed. The app remains standard-library-only at runtime.

Verification: 58 tests passed under Linux/Xvfb, including all 52 previous tests and six new UI regressions for checkbox state, widget retention, list order, stable scrollbar width and no-op refresh. The tests verify that widgets are retained, not that Windows rendering is completely flicker-free. Actual Windows repaint behavior still needs verification. See `TEST_RESULTS.txt` for details. Previous release notes follow.

---

# VODKA Profile Manager v0.6 — update notes

Close VODKA, SixM/VIMP and the manager. Back up `%LOCALAPPDATA%\VodkaProfileManager` and the actual VODKA save directory. Extract into a new program folder and run `Start Manager.cmd`. Existing settings and profiles are reused. No personal paths are hardcoded.

- **Import Current Save** is available in each expanded profile. With VODKA and its launcher closed, the manager checks the configured live data path and reads the current save set. If it is already active under a profile or its save-file contents match a managed copy, it asks whether you want another independent copy. If nothing is found, it explains how to save in game or import from a file. The source is never overwritten. Initial imports complete the backup/setup process first. The manager copies the complete native save set, not an individual game autosave pointer. Other-profile warnings are confined to the import confirmation and the advanced **Browse backups / other locations** dialog; the main Story card no longer displays that warning.
- **New Save** creates a blank independent save environment, selects it, and leaves existing game and profile files untouched. Choose Start VODKA to deploy the blank environment (existing live data is backed up before switching). Start a new game and save in-game. The manager then displays the real detected slot identifier. No fake Xbox save data is generated. Export becomes available once real save data exists. Multiple saves inside the same native save set still require in-game selection.
- Both automatic mod installers disable and gray out the download button while busy, including through the confirmation and installer execution phases. Other installation actions are also disabled. Downloads remain cancelable; a failed or declined install returns to a usable dialog. A successful Kerosene import or confirmed SixM/VIMP installation closes its dialog automatically and refreshes the main profile. The verified third-party installer still requires consent before execution. If the installer exits without a uniquely detectable installed launcher, the location dialog remains available to finish setup manually. The manager does not automatically launch multiplayer or run the game after installation.
- Kerosene version detection prefers the recorded hash-bound version and Windows file version resource, and adds fallback matching of the installed plugin against cached LARP ZIP contents, or a single standalone prerelease version string embedded in its binary. Fallback versions are reported metadata, not proof of authenticity. Conflicting or missing evidence still shows Unknown. Local detection is displayed even if the online update check fails.
- For a Russian-language game, VODKA v0.5.5 or newer offers Settings → Game & Paths → Game Language → English. Restart the game. Launcher Language is a separate setting. Do not edit save manifests to change the language.

Verification: 52 automated tests passed under Linux/Xvfb, including mock installer/download lifecycle tests, duplicate confirmation, fresh-save isolation, and Kerosene version fallback. Actual Windows executables, the live GTA VI runtime, and your specific installed Kerosene version were not exercised. The installer remains pinned to the previously verified VIMP v0.10.0; update checking is read-only. Older notes below are historical and superseded where they conflict.

---

# VODKA Profile Manager v0.5 — update notes

Close VODKA, SixM/VIMP and the old manager. Back up `%LOCALAPPDATA%\VodkaProfileManager` and your actual VODKA save directory. Extract into a new program folder and run `Start Manager.cmd`. Existing settings and profiles are reused; no personal paths are hardcoded.

- Profile scrollbars and wheel scrolling activate only when the content exceeds its viewport; the view resets when the list fits. Expanded sections have more internal padding. Import save and Import mod are now compact plus-icon buttons beside their respective folder buttons, with hover tooltips. Mods has a separate chevron and heading rather than a full-width import-style button.
- Find Story saves distinguishes active-profile data, recorded backup origin, exact file-content matches to managed profiles, and unverified candidates. A candidate matching another profile is not preselected or described as a recovered campaign; copying is explicit. Identical slot identifiers alone are not treated as proof of a match. Unknown older backups may still need manual identification.
- Kerosene and SixM show a checkmarked Installed button when detected; a disabled Kerosene package is labeled Disabled. Click the button to check the original project for the newest relevant release. Installed version is read from Windows file version resources where available, or a recorded verified Kerosene version bound to the plugin's SHA-256. If the installed version cannot be determined, the dialog says Unknown rather than claiming an update is required. Checks are read-only, initiated on click, and offer the official release page. No update is silently downloaded or installed. Manual Kerosene replacement should preserve the old package/configuration before importing an updated one.
- The original SixM project moved to `Vice-City-Multiplayer/VIMP` and has been renamed VIMP. The automatic installation now targets the independently pinned v0.10.0 Windows installer (published SHA-256 `68f968437f57bbd0ca8507926277b0b74a7b8f42192c5800598a791caafab8f7`). The legacy v0.8.1 metadata parser also accepts the verified renamed repo URL, but new installation uses v0.10.0. The installer is never executed without consent. New launcher filenames and install directories are recognized. Future releases are surfaced in the update checker but not automatically executed; use the official release page. VIMP may install its own files into the game runtime; close it before switching profiles and verify actual runtime isolation and game/save paths.

43 tests passed under Linux/Xvfb, including simulated release responses, digest mismatch rejection, scroll overflow, import icon placement, origin labels and installed/update dialogs. No live Windows installer, file-version resource reading, network downloads or actual game integration was exercised in these tests. See `TEST_RESULTS.txt`. The notes below are historical; the v0.5 notes supersede conflicting older instructions.

---

# VODKA Profile Manager v0.4 — update notes

Close VODKA, SixM and the previous manager, back up `%LOCALAPPDATA%\VodkaProfileManager` and the actual VODKA save directory, then extract this ZIP into a new program folder and run `Start Manager.cmd`. Existing profiles and settings are retained. Requires Python 3.10+ with Tk; no pip packages needed. No personal paths or usernames are hardcoded.

## What's new

- Save discovery is nonintrusive. Once VODKA is configured, startup scans for saves but does **not** automatically open save assignment or recovery windows. Story Mode displays a small **Auto-detected save(s)**, **Finish save setup**, **No Story saves listed**, or **Check VODKA save location** notification with an action button. Refresh rescans. Clicking Start before setup is complete opens the appropriate setup flow; locating a missing installation still requires the location dialog. A detected save is not automatically assigned or copied.
- The dialog title and explanation match the situation: detected existing saves, a conflicting live path, an empty Story profile, or a manual search. First-time assignment still lets you choose a profile, create a new one, or leave saves unassigned. The recovery list has one entry per location, a separately wrapped selected path and timestamp, automatic selection, and a dark path field. Live-path correction is emphasized only when the launcher reports a discrepancy, and is otherwise offered only when a different plausible live title folder is selected. Backups cannot become the live path. Copying remains non-destructive; confirm the source is your original campaign. A detected opaque save set is not necessarily a verified playable slot.
- Default captions are **Independent saves · Kerosene (God Mode)** and **Independent saves · SixM (Multiplayer Mod)**. Existing default captions are migrated, while custom captions and profiles are preserved.
- Each modded profile has an **Import mod** button accessible even when its Mods list is collapsed. Enter or browse to a ZIP, DLL, ASI or prepared mod folder; the package is copied into that profile only. No installer or script is executed by importing. Use the dedicated Kerosene/SixM installation workflows for their official packages/installers. The browser accepts folders and supported files in the same dialog. Story cannot import mods.
- Icon-only buttons have explicit larger pixel hit areas; labeled icon buttons have extra spacing. Long captions wrap in narrower windows, and the disabled Start button has a distinct neutral appearance. Existing drag-and-drop, save safeguards and required-mod prompts remain intact.

## Verification and limitations

31 automated tests passed under Linux/Xvfb, including 27 filesystem/metadata tests and four Tk UI tests for silent startup, contextual recovery, automatic selection, path-conflict notification and mod importing. See `TEST_RESULTS.txt`. Screenshots use synthetic example save data. Windows-native DPI rendering, actual campaign detection and live game integration still require testing on a real installation. Startup and the Refresh button scan the live save locations; no background polling of the entire drive was added. The older v0.3 documentation below is retained for technical context; these v0.4 notes override its description of automatic recovery popups.

---

# VODKA Profile Manager v0.3 — update notes

**Before updating:** close VODKA, SixM and the previous manager. Back up `%LOCALAPPDATA%\VodkaProfileManager` and the actual VODKA `7952987A` title directory. Extract this version into a new program folder and run `Start Manager.cmd`. Existing profile data and settings are retained. Python 3.10+ with Tk is still required; no pip installs are needed.

## Recover a missing Story save first

V0.3 reads `paths.dataDir` and `paths.gameDir` from VODKA's `launcher-config.json`, and searches the portable and AppData locations as well as `LARP_DATA_DIR`. It also recognizes additional SARC manifest layouts. An unrecognized, nonempty `saves` tree appears as an opaque save set rather than disappearing; this is not a claim that the manager has validated its contents as a loadable game save.

If Story Mode is empty or the manager's path disagrees with an explicit launcher path, the manager opens **Find existing Story saves** on startup. You can also open it from Story Mode. It lists the configured live folder, discovered alternate locations and up to 20 recent manager backups containing saves. Verify the actual location in VODKA **Settings → Game & Paths**. Select that folder (or Browse) and click **Copy into Story Mode** to create an independent snapshot. If the manager was pointing at the wrong live folder, use **Use as actual live VODKA path** instead. This backs up both the old and new locations, copies the chosen save set into Story and clears the previous active mapping without syncing the wrong folder over your campaign. Neither live folder is modified by recovery. Select the recovered save when starting Story. Do not start a new game until you have verified the recovered campaign. If a path is still disputed, the manager refuses to deploy a profile. Do not select a sandbox or multiplayer save as your original Story campaign by accident.

## Interface changes

- Default window is 638 × 850 logical pixels on a sufficiently large display; first v0.3 launch scales existing saved window dimensions by 25% (screen-clamped). Font and icon scaling, more padding, rounded profile/group card borders, and a fixed launch footer. Native buttons remain rectangular for legibility and keyboard access. Resizing remains available. Larger dialogs and explicit Cancel actions in profile creation, import/browse, settings and installer prompts.
- Drag the grip: a floating card follows the pointer. Moving to a header edge opens an animated insertion gap. Moving to the center highlights the prospective group in amber and the floating label displays both names. Release to commit; Escape cancels. Drop into blank list space to ungroup. This is an animated gap/preview, not a full fluid morph animation; the actual group is created on release.
- Creating profiles is now single-confirmation (Create profile or Enter). Sensitive operations retain safeguards. Story remains pinned and cannot be moved or grouped.

## Required mods

Multiplayer checks its saved SixM launcher path, common Windows install folders and uninstall registry entries at startup, refresh and selection. If exactly one executable is found it is connected automatically; ambiguous locations can be selected manually. Sandbox checks enabled packages for the Kerosene plugin and recognizes a complete external VODKA installation (Kerosene.asi, ViceHook.dll and xinput1_4.dll). A warning appears if the required mod is missing or disabled, or if Kerosene was found externally but has not been assigned to Sandbox. Selecting the profile opens an install/locate/cancel prompt. Start will not proceed with a missing required mod. Enable a disabled installed package from Mods; remove/archive an obsolete package before reinstalling.

Kerosene's automatic download checks the official ACDevkit/Kerosene GitHub release metadata for the VODKA-compatible `-larp.zip` asset, HTTPS origin, size, published SHA-256 and required archive contents. Alpha releases are included because the official VODKA-compatible release uses an alpha label. If the asset lacks a digest or verification fails, automatic installation stops; import a trusted original ZIP manually or use the official release page. The manager extracts the known plugin, ViceHook, Kerosene assets and loader into Sandbox only, never runs `install.bat`, and does not replace VODKA executables. You can also explicitly copy a detected live Kerosene installation into Sandbox. Native mod code still has the risks of any third-party executable. SixM retains its verified installer workflow. Both downloads can be canceled (an outstanding network read may take until its timeout); a running third-party installer must be closed in its own window. Actual game/mod execution has not been tested here.

## Verification

24 automated synthetic filesystem / download-metadata tests pass. Linux/Xvfb UI smoke tests cover window geometry, expanded profile, actual rendered screenshot, new-profile dialog centering and drag-to-group commit. Windows-native appearance, full mouse-driven animation, install registry discovery, actual VODKA save recovery, and live multiplayer/mod behavior remain unverified. No third-party game or mod files are bundled. See the retained v0.2 documentation below for safety/recovery procedures, general operations and limitations (the v0.3 changes above take precedence).

---

# VODKA Profile Manager · v0.2 preview

A small Windows desktop companion for an existing VODKA installation. No bundled game files or mods, telemetry, or launcher patches. An optional, user-initiated SixM download uses the original GitHub release. Requires Python 3.10+ with Tk (the standard Windows installer includes it); no pip dependencies. Source included. The Windows executable is not compiled or signed. This preview has been tested against synthetic save trees, not the actual game.

## Quick start

1. Make a separate manual backup of your VODKA data folder (`7952987A`) and runtime before using the manager. Close VODKA, its launcher, and SixM. Extract this entire ZIP into a permanent folder.
2. Install Python from https://www.python.org/downloads/windows/ if needed (include Tcl/Tk and the Python launcher). Double-click `Start Manager.cmd`.
3. On first startup the app searches common installation folders, portable locations, PATH and Windows uninstall records. Verify the proposed launcher, runtime and title folder; if none or several are found, choose manually or select a detected installation. The actual `7952987A` data folder must match VODKA’s Game Paths. Common locations: `%APPDATA%\app.skuza.vodka\data\7952987A`, portable `data\7952987A`, or `%LOCALAPPDATA%\larp\data\7952987A`. Start VODKA once if its title folder does not exist. Existing active deployments lock the paths to avoid pointing their save synchronization at another installation.
4. Close both the launcher and game. The setup screen scans committed native SARC slots and allows you to assign each to Story Mode, Sandbox, Multiplayer, another existing profile, a newly created profile, or leave it unassigned. Confirm to create a full backup and copy the data; no live files are changed until you launch a profile. Native saves share container metadata, so the assigned profiles can still contain the complete original save set. Unassigned slots are hidden in that profile’s manager list and may remain visible in-game. Choosing Decide later defers setup; starting a profile reopens it. Existing mods are preserved in a separate profile. Verify independent external loaders/VISE settings manually.
5. Select Sandbox, import a native Xbox-format save ZIP or folder by pasting its path or using Browse, and add Kerosene’s VODKA-compatible LARP ZIP. Do not run its installer separately: the manager handles the documented `mods/` and `bin/xinput1_4.dll` itself. Close both launcher and game before changing profiles.
6. For Multiplayer, click Install SixM. The manager attempts to retrieve the original `rodyherrera/SixM` v0.8.1 release’s `SixM-Setup.exe` via the GitHub API, checks its release, HTTPS host, size and published SHA-256, and asks before running the normal installer. If verification fails, it does not execute the file. Use Official release or Locate installed launcher as a fallback. Install SixM in its own folder, not into VODKA’s runtime, and finish setup without starting a game. After installation, the manager attempts to detect the installed launcher; confirm it or browse manually. On Multiplayer launch, SixM opens instead of VODKA; configure it to use the same VODKA game/runtime and title data. Use a save past the prologue. Never join untrusted servers (server mods can contain executable native code). Actual installation, multiplayer availability and data path isolation remain unverified on Windows.

## Upgrading from v0.1

Close the manager and game. Back up `%LOCALAPPDATA%\VodkaProfileManager` and your live VODKA installation/save data. Extract v0.2 to a new program folder and run its `Start Manager.cmd`. Existing settings and profiles are reused; first-run assignment does not rerun if already initialized. Keep v0.1 until you are satisfied, but do not run both at once. If using the desktop shortcut, recreate it from Settings. No dependencies beyond standard Python/Tk are required.

## Interface

- Story Mode is pinned and immutable, with no mod controls. Select/deselect any profile by clicking its title. Start is fixed at the bottom and disabled without a selection. Standard Windows resizing; scrollable custom profile list and separate bounded Story details.
- Save list selects newest automatically, initially shows five, and has editable labels, true container folder names, individual ZIP export and clone icons, plus import and an open-save-folder button. Unknown saves use `Unnamed Save (1)`, `Unnamed Save (2)`, etc.; known archive labels are retained. The folder button opens the selected save’s actual folder (live or stored) when available. Trash opens a separate centered confirmation. Independent snapshots are archived; native slots are hidden rather than physically deleted because they share metadata. Restore hidden native saves from the expanded profile or delete them in-game. An active snapshot must be switched away from before archiving. Enter/focus loss commits the name, Escape cancels. Right-click a save row to open its location or clone to another profile.
- A save row is a native `SARCxxxx~hash` container, or a manager-created named snapshot. **Clone/export intentionally copy the whole associated save set (`saves` and `storage`), not just the selected container**; the original Xbox identifiers and manifests are not rewritten. This preserves related data. Imported saves become independent snapshots. Use the selected native slot in the in-game Load menu if the game continues from a different slot; the manager does not edit the game's autosave pointer. New progress on a snapshot remains associated with that snapshot, and is synchronized when switching next time. You can create more in-game slots within that snapshot. The manager displays one row for each snapshot rather than all nested slots.
- Profile add and archive use two-click confirmation. Custom name and icon picker. Drag the grip to a profile's center to group, to its upper/lower edges to reorder; drag to a group center to add, or to blank space in the list to ungroup. Click a group's editable name or arrow. Groups are visual, not filesystem merges. Story cannot be dragged or grouped.
- Mods section auto-discovers top-level files/packages. Toggle, add ZIP/DLL/ASI, archive, open profile mod folder. Dependencies can be grouped into packages; conflicts are rejected rather than overwritten. Only the documented Kerosene root loader `xinput1_4.dll` is deployed outside `mods`. Other root loaders and custom install layouts require future adapters. The manager does not run installers or arbitrary scripts. Always review native mods before loading them.
- Settings → Create desktop companion shortcut creates a shortcut script that opens the manager first. It does not watch or inject into the official launcher. Keep using the manager to switch profiles; launching VODKA directly will use whichever profile is currently deployed.

## Manual folders

State is in `%LOCALAPPDATA%\VodkaProfileManager`, independent of this program's folder. `profiles\Story Mode` is reserved. New profile folders under `profiles` are discovered automatically. Put `saves` and `storage` in `profiles\Your Profile\data`, or import through the UI. For mods, put individual DLL/ASI files in `profiles\Your Profile\mods` or use a package structure:

```
profiles/Your Profile/mods/My Mod/
  mods/                    # contents copied to runtime/mods
    plugin.asi
    plugin-config/
  root/                    # optional, only xinput1_4.dll supported
    xinput1_4.dll
```

The manager uses Windows directory-change notifications where available, with a shallow metadata polling fallback. It recognizes new folders and mod entries, not necessarily arbitrary internal changes to a live game save until refreshed. Use Refresh after the game closes. Manually editing the active profile's stored `data` while its live copy is deployed is unsupported: the live copy is authoritative until the next switch. Do not edit the manager's settings/journal by hand while running.

## Safety and recovery

Switches are blocked if the usual VODKA/SixM processes are detected. Close any renamed or alternate launcher processes yourself. The program stages new folders, captures a backup, journals swaps, and restores previous files after a failed transaction. It never changes game executables. It isolates `saves`, `storage`, `mods` and the known Kerosene root loader, **not the entire game installation or every possible external mod**. Story launches request `LARP_NO_MODS=1` and refuse some ambiguous external root DLLs or an inherited extra mod directory. Legitimate runtime DLLs can cause a conservative refusal: verify the installation instead of deleting DLLs blindly. VODKA's own settings may override native mod flags; manually disable external/VISE loaders in its launcher. Mod packages are copied from the profile on each switch; runtime mod config/log changes are backed up but are not automatically synced into the library. No guarantee of compatibility with future VODKA builds.

If interrupted: close all game/launcher processes, open Settings → Recover transaction. `backups` and `archive` under the manager folder contain copies. Do not delete these until verified. To restore manually, close everything, copy the desired backup's `data/saves` and `data/storage` back into the verified title folder (replace the corresponding directories, not merge); restore runtime mods/loader only if wanted. Before doing so make an additional backup of the live state. If you stop using the manager, activate Story first, close the game and launcher, and make a final backup of the live save data. Archive and backup retention is manual in this preview; file copies may consume disk space.

## References (checked December 13, 2026)

- VODKA docs: https://git.gtahub.st/github/skuza-oss--vodka (native mod directory, `LARP_NO_MODS`, separate VISE loader)
- Kerosene: https://kerosene.gg/docs/ (VODKA uses LARP ZIP; root xinput loader)
- SixM: https://github.com/rodyherrera/SixM/releases/tag/v0.8.1 (separate Windows launcher)
- Save formats: https://github.com/Noamb15/gta6-save-to-anything
- Optional sandbox save, not bundled: https://libertycity.net/files/gta-6/249873-37-save-game-with-46000-xbox-vodka-larp.html

## Testing

`python -m unittest -v` tests synthetic save trees, Story protection, independent progress, importing/exporting, loader deployment/removal, manual discovery, ZIP path traversal and interrupted swap recovery. v0.2 adds synthetic tests for setup assignment, numbered names, folder imports, archive/hide/restore, portable discovery, stable no-op settings writes and the SixM release/digest/URL guards (16 tests total). The Tk UI was smoke-tested under Linux/Xvfb, including centered profile dialog and retained unchanged cards, radio selection and SixM dialog. DPI-aware PNG controls are bundled at multiple sizes; the app retains unchanged profile widgets and updates selected save controls in place. Windows rendering and residual flicker have not been visually tested. Windows process checks, file notifications, actual game loading and the SixM integration have not been run against a real Windows VODKA installation. Use a disposable test profile first. No third-party code or mods are included.

