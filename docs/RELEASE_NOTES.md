# RC6 — Installation update & VIMP isolation hotfix

- Editable Paths and Browse controls, with a backup-first review when VODKA updates or the configured installation moves.
- Revalidate a known deployment or back up and clear uncertain ownership without overwriting stored saves.
- Detect native VIMP plugin/server-mod changes outside Multiplayer; prevent synchronization of potentially mixed progress.
- Validate official launcher runtime/data settings, native mods and extra mods folder. The external VIMP launcher still handles server selection.
- RC5 gameplay polling and launch environment improvements are unchanged.

**Validation:** local filesystem regression tests pass; Windows build, desktop tests and actual VODKA/VIMP gameplay require validation. Close both launchers and back up saves before testing this unsigned prerelease. Public builds omit the unapproved starter archive.
