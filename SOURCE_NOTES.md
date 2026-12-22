# Source notes

ICC Plus Local **0.10.0rc19** targets ICC Plus **2.11.4**, source commit `61bed155c446e4f31d46431733331a1a315a9cd0` (December 7, 2026).

- Distribution: `wahaha303/ICCPlus` (official Viewer release v2.11.4).
- Creator and Viewer source: `wahaha303/ICC-Plus-Svelte`, pinned as above.
- The previous Local pin was ICC Plus 2.10.16 at `2bba0cf9ebc2e54241c2390794e95e1c5091b293`. This update inspects every upstream commit from 2.10.17 through 2.11.4.
- 2.10.17 is a legacy-browser packaging fix. 2.11.0 reworks Requirements, adds Choice comparison and custom expressions, Build Form encoding, score-display flags, and Clear-selected reset of `addToAllowChoice`. 2.11.1 repairs Row `deselectChoices`. 2.11.2 and 2.11.3 repair comparison-requirement migration and display text. 2.11.4 is Creator UI only.
- Open parity work from [PR #32](https://github.com/TheDirepack/ICC-Plus-Local/pull/32) and [PR #34](https://github.com/TheDirepack/ICC-Plus-Local/pull/34) is incorporated here: race-capture ZIP replay, and native Result/Group Row card projection.
- Earlier 2.10.16 discount, Build Form restore, and card-click coverage remains in force unless a 2.11 source change supersedes it. Unsupported discount configurations are unchanged.

The field catalog and type metadata are checked against the pinned `types.ts`. The Viewer store and related components are used to audit game-state behavior. Creator source remains authoritative for authoring/import/export functionality and Svelte user-interface interactions.

The strongest returned external **Creator GUI** Save-to-Disk artifact is still the historical 2.10.6 C01 round-trip fixture. The pinned Chromium differential is an official **Viewer runtime** test, not a replacement for Creator GUI import/export validation. Unsupported discount configurations, unverified omission cases, audio/media, site hosting and browser layout need their own coverage.

ICC Plus Local is an independent Python command-line tool; it does not ship a patched Svelte Viewer or implement hosting or legacy-browser packaging fixes itself. Use the official 2.11.4 Viewer distribution for those browser concerns.
