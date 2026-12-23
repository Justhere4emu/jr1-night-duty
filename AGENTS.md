# AGENTS.md — Standing Rules for JR1 Night Duty

These standing rules apply to all agents and contributors working in `jr1-night-duty`. Read this alongside [SPEC.md](./SPEC.md) before modifying packs, app shell, or assets.

## 1. Clinical, Legal & Guideline Verification
- **Verify before writing JSON:** Check clinical guidelines, drug doses, cutoffs, scoring systems, and Indian statutes (e.g., BNS/BNSS/BSA 2023, BMW rules, MLC protocols) via web search against primary or current sources before adding or editing pack content.
- **Strict `verified` flag:**
  - Set `"verified": true` **only** when confirmed directly from a primary or current authoritative source.
  - Otherwise set `"verified": false` and include `"confirm against hospital SOP"` in the source badge/qualifier/note.
- **Preserve qualifiers:** Always keep critical qualifiers explicit (adult vs. pediatric, stable vs. unstable, weight-based, renal/hepatic adjustment, local antibiogram/SOP).

## 2. Pack Schema, Permanent IDs & JSON Validation
- **Schema version:** Every pack file in `packs/` must declare `"schemaVersion": "1.0"`, a unique `packId`, semver `packVersion`, `title`, `priority`, and `modules[]`.
- **Permanent IDs:** Every module, briefing card, case, and drill ID must be globally unique across all packs and **never** renamed or reused.
  - When updating existing content, bump `packVersion` (do not reset user progress).
  - Retire obsolete items with `"deprecated": true` rather than deleting them.
- **Validate before committing:** Run `python -m json.tool` on `packs/registry.json` and every `packs/*.json` file before committing.
- **SVG escaping:** Never put unescaped double quotes inside `svgLibrary` strings in JSON (escape attribute quotes as `\"` or use single quotes inside SVG markup), and keep SVG XML valid without `<script>`, `foreignObject`, or event handlers.

## 3. Deck Routing (Night Duty vs. JR1 Prep)
- **Night Duty tab (`P1–P3`):** Routes `P1`, `P2`, and `P3` packs/modules to the primary **Night Duty** tab.
- **JR1 Prep tab (`P4–P6`):** Routes `P4`, `P5`, and `P6` packs/modules to the separate **JR1 Prep** tab.
- **Shared infrastructure:** Both tabs share the same Red-Tag spaced queue, Parking Lot, mastery/streak tracking, settings, and `./packs/` loader (`packs/registry.json` + IndexedDB/localStorage).
- **Backward compatibility:** Do not break existing `P1–P3` packs, saved `localStorage`/`IndexedDB` state, or `jr1_save.json` (`saveSchemaVersion: "1.0"`).

## 4. Language & Patient-Speak (`phrases[]`)
- **Colloquial patient-speak only:** Use natural, everyday phrasing patients and families actually use at the bedside — avoid textbook/Sanskritized translations in `phrases[]`.
- **Dual script requirement:** Non-English regional scripts must include **both** the native script (`native`) **and** English romanized pronunciation (`romanized`) side-by-side (plus `en`, `lang`, and optional `cue`/`region`).

## 5. Clinical Images & Attribution (`images/` and `media[]`)
- **Real clinical images only:** Do **not** generate synthetic clinical scans, X-rays, CTs, ECGs, or skin lesions. Only use real, properly licensed/attributed clinical images.
- **Storage & format:** Place compressed `.webp` files in `images/` and reference them with relative paths (e.g. `./images/<name>.webp`).
- **`media[]` attribution:** Every image entry must include `src`, `alt`, `sourceName`, `license`, and plain `https://` `attributionUrl`.
- **No cropping on diagnostic/watermarked media:** Set `"preserveUncropped": true` for DermNet NZ watermarked photos, X-rays, ECGs, and any other diagnostic or watermarked images.
- **Processing helper:** Use [scripts/process_images.py](./scripts/process_images.py) (Pillow) to convert raw images from `C:\JR1Temp\raw_images` into uncropped `.webp` files in `images/` and generate ready-to-paste `media[]` JSON blocks.

## 6. Hosting, Keys & Service Worker Hygiene
- **Relative paths only:** Keep all app, pack, icon, and image paths relative (`./...`) for GitHub Pages / Cloudflare Pages compatibility.
- **API key isolation:** `jr1_local_api_key` stays strictly in `localStorage` and must **never** be committed to git or included in `jr1_save.json` exports.
- **Service worker cache bump:** Whenever modifying `index.html`, `manifest.json`, or app shell assets, bump `SHELL_CACHE` in [sw.js](./sw.js) (and bump `PACK_CACHE` only when intentionally refreshing cached pack assets).
