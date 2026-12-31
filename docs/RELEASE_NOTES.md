# RC9 — Secure updates & notification

- Use Windows native certificate validation for official updater and mod requests, without weakening HTTPS or SHA-256 verification.
- Check for updates after the main window opens. A teal circular-arrow icon with a green dot appears only if a newer eligible release is available. Click it to approve downloading and restarting; no startup popup.
- Manual certificate errors now explain how to check date/time and Windows updates, and offer the official releases page.
- Retains RC8 FasterMP support and full-size startup, RC7 mod library, and earlier backup and low-overhead monitoring safeguards.

**Test prerelease:** unsigned Windows executable. If RC7/RC8 cannot update because of a certificate error, download RC9 from this official release and replace the executable while the manager and game are closed. Back up manager data and live saves. RC9 should show no notification while it is the newest release. The next published RC will test automatic replacement and restart on the user's Windows system. Actual FasterMP gameplay and user-machine certificate validation remain acceptance tests.
