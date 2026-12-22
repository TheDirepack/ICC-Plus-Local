# ICC Plus Local release notes

## 0.10.0rc19 — ICC Plus 2.11.4 source sync and parity PRs (December 22, 2026)

- Source pin updated to official `61bed155c446e4f31d46431733331a1a315a9cd0` (`v2.11.4`).
- Ports 2.11 Requirement comparison/custom expressions, legacy selFrom migration, Row `deselectChoices`, and Build Form gzip+base64 encode/decode.
- Incorporates reviewed PR #32 race-capture ZIP replay and PR #34 Result/Group Row card projection, including projected-card checks in the race comparator.
- 2.10.17 legacy-browser packaging, 2.11 Creator UI, score strikethrough/notifications, backpack CORS image skipping, and 2.11.4 category/requirement-title UI remain official Viewer/Creator concerns and are recorded in `COVERAGE.md`.
- Local verification: `./run-tests` 474 passed; `./examples/test_examples.sh` passed; `./run-compression-tests` 6 passed and 3 skipped. A local Chromium differential against pinned 2.11.4 source passed 110 gameplay cases, 73 action traces, 13 sparse cases, and 3 projected-row DOM traces. The repository `run-upstream-parity-tests` script still uses Chrome `--dump-dom`, which timed out after 90 seconds in this environment; the same built Viewer harness completed through the Chrome DevTools Protocol. CI remains the dump-dom gate.

## 0.10.0rc18 — Viewer card-click simulator parity (November 4, 2026)

- Adds `Simulator.click()` and scripted `action: click` for player-style choice and selectable-add-on card interactions, distinct from explicit programmatic select/deselect.
- Preserves upstream 2.10.16 `selectOnce`/forced-choice protection; models no-op clicks, counter-card rules and selected custom-word editing without silently changing the official Viewer semantics.
- Includes five new click-interaction regression cases and related gameplay documentation.
- Verified PR #30 Tests and Pinned upstream Viewer parity CI on the code change. The official Viewer remains authoritative for DOM/browser behavior; full click-path Chromium comparison is still pending.
- The official ICC Plus target and pinned source commit remain 2.10.16 / `2bba0cf9ebc2e54241c2390794e95e1c5091b293`. This is a Local patch release, not a new upstream ICC Plus release.

## 0.10.0rc17 — ICC Plus 2.10.16 source sync (October 30, 2026)

- Source pin updated to official `2bba0cf9ebc2e54241c2390794e95e1c5091b293`.
- Build Form loading now preserves deliberately deselected targets of `isAllowDeselect` force providers, matching the official 2.10.16 fix.
- Expanded source-verified ordinary discount competition through three fixed nonnegative subtraction providers; reproduced the upstream strongest-third-provider removal/refund edge case with portable state tracking.
- Verified 99 gameplay differential cases, 62 per-action traces and 13 full/sparse comparison cases directly in official Chromium Viewer 2.10.16; the independent Python/CLI regression suite also passes.
- Quota providers with repeatable purchases, mixed-operator stacks and 4+ interacting sources remain out of scope; see issue #21.
- Add native Chromium restoration fixtures and continue discount parity regression coverage; see PR #20 and issue #21.


## Superseded 2.10.15 synchronization candidate (October 29, 2026; not a separate rc17 release)

- Pinned to official ICC Plus 2.10.15 at source commit `128c05799b6df2574fd870449d15a37e410fe3e6`, released October 29, 2026, with the independent Python authoring and simulator capabilities preserved.
- Upstream 2.10.15 changes are concentrated in Viewer deployment / Neocities compatibility, build tooling and packaging; its Viewer runtime store changes the version string only from 2.10.14. The official Svelte Viewer distribution, rather than the headless Local simulator, owns those deployment fixes.
- At that point the planned verification was to rerun the Chromium differential and TypeScript checks; the final 2.10.16 rc17 candidate above subsequently completed its own pinned Viewer parity suite.
- This transitional 2.10.15 candidate retained the 2.10.14-discovered refund fields and protected-selection behavior. The verified 2.10.16 scope and unsupported cases are documented above and in `COVERAGE.md`.

## 0.10.0rc16 — ICC Plus 2.10.14 compatibility candidate

- Re-pinned the project defaults, schema catalogs, capabilities and sparse serializer to official ICC Plus 2.10.14 source commit `21d340238fa16f4e66a61727f797d334b0486fda` (eight upstream commits after 2.10.7).
- Added `notDeselectedByReq` as a Choice/selectable-Addon boolean. Requirement-driven deselection and row-limit replacement respect the new protection flag.
- Retained `isChangeDiscount` and `tmpDisScore` in sparse Score serialization: upstream 2.10.14 reads these fields during discount refunds, making prior omissions unsafe.
- Aligned active-Addon visibility and result-row exclusions, retaining Local's existing separate `addonWidth` handling.
- Added regression tests for the new field, requirement protection, row-cap replacement, and newly runtime-sensitive sparse fields.
- Maintained the Python CLI and native authoring skill API. Official Svelte UI, delay cancellation, CSS and browser runtime remain outside this headless port. GitHub Actions core/CLI/example tests and the official pinned-source Chromium differential (35/35 gameplay cases plus TypeScript required-field checks) passed. The headless port still does not claim full visual, animation, media, or untested sparse-omission parity.

## Included in rc17 — CI, release tooling and runtime performance

- Unified normal CI and manual-release test dependencies through the `test` optional dependency set so image and schema tests cannot be skipped by one workflow. This fixes manual-release failures caused by Pillow not being installed.

- Manual release version input is now authoritative. The workflow synchronizes `VERSION` and current package metadata automatically instead of requiring a pre-matched tag/version state.
- CI and manual releases now use the same full ZIP + Viewer/test ZIP builder instead of maintaining a separate wheel/raw-source artifact path.
- Version consistency checks now cover canonical package/runtime metadata rather than depending on README or release-note heading placement.

- Made the repository launchers and installer symlink-safe so links created in `~/.local/bin` resolve the real repository root.
- The full release ZIP now marks the install/launcher scripts executable and omits root test-launcher scripts whose test trees are intentionally not shipped.
- The manual release workflow invokes repository test scripts through their required shells instead of relying on executable-bit preservation.

- Added lightweight `Simulator.row_visible()` / `visible_row_ids()` helpers for fast Row-gating tests.
- Indexed Row/Choice/Addon traversal and cached per-view Choice status to speed full `player_view()` calls.

## 0.10.0rc15

- Made the sparse `project.json` representation the normal authoring format across generation, phased edits, low-level apply, hydration, formatting, exports, and Viewer packaging. `--not-sparse` / `--not_sparse` remains the explicit opt-out for materialized full-project JSON.
- Fixed the authoring round-trip exposed by the sparse-default rollout. Canonical sparse saves now retain Score `idx` because ICC Plus Local uses it as stable Score identity and hydration deliberately does not invent missing identities.
- Retained Sound Effect `name` in canonical sparse saves because it is a non-derivable authoring label even though pinned Viewer playback does not consume it.
- Updated sparse-serialization regressions so Viewer-only omissions cannot silently destroy state needed by later ICC Plus Local commands.
- Carried forward the expanded 2.10.7 Viewer omission audit and one-omission-at-a-time verification kit from the preceding sparse-runtime work. New omissions still require pinned-Viewer equivalence evidence and must also preserve the editable authoring round trip.
- Refreshed the README, sparse-serialization documentation, CYOA guide, ICC Plus Local skill, project function guide, package manifest, and release metadata for rc15.
- Kept the ICC Plus engine target at 2.10.7 and the pinned upstream source commit `1ea9db888cde2286d18d0d5de50933cb8773b739`.
- GitHub Actions remains the authoritative release gate. The candidate is not considered releasable until core runtime/validation tests, CLI contract tests, and checked-in examples all pass on the final release commit.

## 0.10.0rc14

- Introduced the sparse normal-project-save candidate: normal ICC Plus Local writes hydrate and complete-validate in memory, then save the pinned behavior-preserving sparse representation by default.
- Made `generate`, `build`, `structure`, `rules`, `style`, `apply`, and ordinary direct edits share the same sparse save path.
- Split normal sparse compatibility validation (`project validate`) from explicit Creator-complete validation (`project validate --complete`).
- Made sparse serialization the invariant for full-project JSON outputs unless `--not-sparse` / `--not_sparse` is supplied.
- Kept invalid sparse writes blocked because omission safety requires a complete source project.
- Made the compiler/native ownership boundary explicit. ICC Plus Local owns native compatibility, validation, serialization, local simulation, explicit native edits, and reference integrity; source-level semantic normalization remains a compiler responsibility.
- Locked native Row semantics with regression coverage: `allowedChoices: 0` means unlimited, and hiding a Row does not implicitly deselect already selected children.
- Corrected the ICC Plus 2.10.8 Addon caveat: the upstream change concerns selectable-Addon width handling through `addonWidth`, not Row selection-limit semantics.
- Split CI into core runtime/validation, CLI contract, and checked-in-example jobs.
- Added `iccplus-sparse` and `iccplus-omission-probe`, plus the generated omission-verification matrix for unresolved Viewer cases.
- Added a version-consistency regression covering package metadata and live documentation.

## 0.10.0rc13

- Added the compressed high-level CYOA skill set: `cyoa-plan`, `cyoa-review`, `cyoa-migrate`, `cyoa-develop`, `cyoa-ship`, and exceptional `cyoa-compress`.
- Kept `iccplus-local` as the single native ICC Plus 2 implementation skill and retired redundant wrapper skills.
- Added the complete current CYOA guide and legacy ICC migration reference under `docs/cyoa/`.
- Refreshed current documentation for the ICC Plus 2.10.7 command model while preserving historical verification evidence in its dedicated audit files.

## Earlier releases

Detailed historical implementation and audit evidence for rc12 and earlier remains available in the repository history and the versioned/historical audit documents under `docs/`. Current operating instructions are maintained in the unversioned documentation and skills rather than copied forward unchanged from older candidates.
