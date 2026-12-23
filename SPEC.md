# JR1 Night Duty — SPEC.md (v1.0)

## 1. Tone & Progression
- **Default Tone:** Sharp Senior Reg — unadorned factual language on briefing cards, checklists, legal rules, doses, and rationales. Dry banter limited strictly to UI nudges, streak banners, and post-answer reactions.
- **Ranks (Readiness %):** `Intern` (0–39%) → `Casualty Rookie` (40–79%) → `Sharp JR1` (80–100%).
- **Daily Target:** Optional, enabled by default (`1` module/day); toggleable off in Settings.

## 2. Hosting, Paths & Key Isolation
- Relative paths only (`./packs/...`, `./manifest.json`, `./sw.js`, `./icons/...`, `./images/...`).
- Hosting: GitHub Pages (`main` branch, `/ (root)`) or Cloudflare Pages (root, no build command).
- API key (`jr1_local_api_key`) lives strictly in `localStorage` and is **never** included in `jr1_save.json` exports or repo files.
- Storage: `IndexedDB` (`jr1_night_duty_db`) for packs & progress; `localStorage` fallback. Calls `navigator.storage.persist()` on boot.

## 3. Master P1 Build Ledger (Chunked to Prevent Truncation)
| Sub-Pack | File | Module IDs (Permanent) | Status |
| :--- | :--- | :--- | :--- |
| **P1a · Skills Lab** | `packs/pack1a_skills_lab.json` | `skill-piv-abg`, `skill-ryles-foley`, `skill-icd-insertion`, `skill-id-debride`, `skill-suturing-knots`, `skill-instruments-sutures` | Next (Reply 2) |
| **P1b · Trauma & CritCare** | `packs/pack1b_trauma_critcare.json` | `gs-trauma-xabcde`, `gs-shock-resus`, `biochem-abg-interp`, `biochem-electrolytes-acute` | Queued |
| **P1c · Safety, MLC & Regional** | `packs/pack1c_safety_mlc_regional.json` | `psm-bmw-pep`, `fmt-mlc-bns-2023`, `reg-up-br-wb-acute`, `reg-as-pitviper-je`, `reg-jh-cg-malaria-scd` | Queued |

## 4. Schema Extensions (Additive over v1.0 Addendum)
- `pack.svgLibrary`: `{ "<svgId>": "<svg ...>...</svg>" }` rendered inside briefing cards via sanitized DOMParser (`image/svg+xml`).
- `briefing[].checklist`: `{ indications?, contraindications?, landmarks?, steps?, complications?, postOpOrders? }`.
- `briefing[].media[]`: plain `https://` `attributionUrl`, optional `preserveUncropped: true` (e.g., DermNet NZ).
- `drills[]`:
  - `type: "mcq"` (optional `testOnly: true` keeps unseen Clearance Test items out of Drill preview)
  - `type: "flashcard"` (`front`, `back`)
  - `type: "sequence"` (`orderedItems`)
  - `type: "loadout"` (`scenario`, `slots: [{ key, label, options[] }]`, `answerMap`)
- `phrases[]`: supports both `{ intent, en, hi }` AND `{ intent, lang, native, romanized, en, cue, region }` (native script + romanized pronunciation side-by-side; Hindi restricted to colloquial patient-speak).
- `jr1_save.json`: keeps exact `saveSchemaVersion: "1.0"` structure; adds `dailyLog`, `lastActivityAt`, `firstActivityAt`, `settings.dailyTargetEnabled`, `settings.dailyTargetModules`, `settings.geminiModel`, plus briefing/module/case records inside `progress` keyed by permanent IDs.

## 5. Safe-Update Rules
1. Never rename or reuse an existing `id`; bump `packVersion` when editing content.
2. Retire obsolete items with `"deprecated": true` rather than deleting.
3. Red-Tag rule: missed item → `correctStreak: 0`, due `+1 day`; 1st due hit → `correctStreak: 1`, due `+3 days`; 2nd consecutive due hit → cleared (`redTagged: false`, `mastered: true`, optional `+7 day` review).
4. Clearance Test: default `12 Qs` (`testPoolIds`), untimed default, optional `90 sec/Q` toggle, `80%` pass threshold. Skip-to-Quiz tracks `briefingRead` separately.
5. Engine extension hook: `window.JR1Engine.registerMode(id, { label, render })` for future mini-game modes.
