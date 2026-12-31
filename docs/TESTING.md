# Release acceptance checklist

Use copies of your game data and a disposable profile. Automated tests are synthetic; they do not launch the real game.

- [ ] Update from RC1. Check permanent Vanilla/Multiplayer ordering, custom profiles, groups, names and settings.
- [ ] Verify native file/folder picker, cancel, paste, drop, larger DPI and the icon on the actual EXE (100%, 125%, 150%, 200%).
- [ ] Run the Windows EXE on a clean machine without Python. Verify all resources and no command prompt is required.
- [ ] Import a save, clone/export it, launch and save in-game, close all launchers, then verify automatic synchronization. Repeat Vanilla → Sandbox → Vanilla on disposable backed-up data.
- [ ] Add/disable a mod in the already active profile. Deploy should reappear and disappear after successful deployment. Select an independent snapshot and repeat. Native slots still require in-game Load Game if needed.
- [ ] Replace a disposable mod, inspect Backups & recovery, restore the previous package and redeploy. Test canceled replacement. Kerosene's F4 menu works; update from official sources only. Install/update FasterMP from its official ZIP, reject incorrect hashes, and restore a previous managed package.
- [ ] Export a custom profile with and without mod binaries. Import both as independent profiles and verify save labels, icon and disabled mod state. Never share a binary or save without permission.
- [ ] Review storage use, raw recovery files, retention and permanent deletion. Cancel first; test confirmed deletion on a disposable archive only.
- [ ] On a disposable fixture installation, force an interrupted deployment and check the recovery button and launch lockout. Test low disk space safely in a small temporary volume; keep external backups.
- [ ] Manually remove an inactive test profile folder and refresh; verify no stale profile appears. Restore the folder and refresh. If an active profile is removed, synchronization must stop and not overwrite live data.
- [ ] Modify a disposable installation executable or path externally; verify the manager flags it and refuses attribution until verified. Settings > Paths > Verify changed installation backs up current live files and clears ownership; then import or deploy deliberately.
- [ ] Verify the first visible RC8 window has the saved size and no small-window flash. Test RC7 → RC8 automatic update, including backups and restart. Use Process Monitor to verify FasterMP's actual paths and game runtime. Join a trusted test server only with expendable data. Verify subsequent Vanilla deployment has no multiplayer files in managed locations. This is a release blocker for guaranteed isolation.
- [ ] Verify second manager instance is blocked; test paths with spaces, non-ASCII names and a different drive.
- [ ] Review optional Free Roam archive for personal data, settings, additional slots and redistribution permission before including in public distribution.
- [ ] Review diagnostic clipboard output for absence of personal paths. Check local log folder. No telemetry is sent.

Windows file picker, process detection, actual game sync, FasterMP isolation, real mod versions, and standalone packaging must be tested on Windows; passing Linux tests does not establish those results.


- [ ] RC9: confirm startup does not show a modal update prompt; the icon appears only for a newer eligible published release. Dismiss confirmation, then click the icon again. Disable automatic checks and use Settings → About manually. Validate with the next RC: verified download, previous EXE retained, restart, unchanged profiles/saves. If certificate validation fails, verify clock and system updates; do not bypass TLS.
