# Security and data safety

Use a separate backup of live game data and manager storage before testing. Only import trusted mods and saves. Hash verification checks file integrity against release metadata; it does not establish that third-party executable code is safe. Do not post account data, personal file paths or actual saves in issue reports.

For a suspected vulnerability, use GitHub's private vulnerability reporting if enabled by the maintainer. Otherwise contact the maintainer privately rather than posting exploitation details or sensitive data in a public issue. The maintainer should enable private vulnerability reporting before publishing.


Official HTTPS downloads require certificate and hostname validation. The Windows EXE uses the native certificate store. A certificate error stops the download; no insecure retry is performed. Only use the official browser download if the browser validates HTTPS.
