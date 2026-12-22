# Source notes

ICC Plus Local **0.10.0rc19** targets ICC Plus **2.11.4**, source commit `61bed155c446e4f31d46431733331a1a315a9cd0` (December 7, 2026).

- Distribution: `wahaha303/ICCPlus` (official Viewer release v2.11.4).
- Creator and Viewer source: `wahaha303/ICC-Plus-Svelte`, pinned as above.
- See the repository-root `SOURCE_NOTES.md` for the 2.10.17–2.11.4 port notes and the incorporated parity PRs.

The field catalog and type metadata are checked against the pinned `types.ts`. The Viewer store and related components are used to audit game-state behavior. Creator source remains authoritative for authoring/import/export functionality and Svelte user-interface interactions.

ICC Plus Local is an independent Python command-line tool; it does not ship a patched Svelte Viewer. Use the official 2.11.4 Viewer distribution for browser deployment.
