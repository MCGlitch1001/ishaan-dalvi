# Agent Instructions & Guidelines

> **IMPORTANT REQUIREMENT FOR ALL AGENTS / COLLABORATORS:**
> Whenever you create, edit, or write files in this repository, you **MUST** update this file (`agents.md`) to reflect your changes, document your actions, and log the latest state of the project.

---

## Agent Operational Rules
1. **Mandatory Documentation Update**:
   - Always update `agents.md` whenever writing or modifying files in this codebase.
   - Record what files were touched, what was changed, and why.
2. **Commit Policy**:
   - Stage and commit only the files you changed with a clear, meaningful commit message.
   - Never push unless explicitly instructed by the user.
   - Update existing commits if working on follow-up changes to the same task.
3. **Safety & Preservation**:
   - Respect concurrent work. Never run commands that overwrite or erase work without verification.
   - Avoid redundant heavy operations (builds/test suites) to conserve compute power.

---

## HTML Section Architecture & Workflow

`index.html` is managed via an automated section splitting and reassembly system (`scripts/html_sections.py`) so agents can inspect, preview, and edit individual page sections without loading the entire 130KB+ document.

### Mandatory Section-First Workflow (Separate → Edit → Rejoin)
1. **Separate / Sync Before Work**:
   - Whenever `index.html` has been updated (for example, after `git pull`), separate it into section files first:
     ```bash
     python3 scripts/html_sections.py split
     ```
   - Run `python3 scripts/html_sections.py status` (or inspect `sections/manifest.json`) to map your task to the appropriate section file:
     - `sections/01-hero-card.html` — Hero Monolith (`<main>` / `#hero-card`)
     - `sections/02-selected-software.html` — Selected Software Marquee (`aria-label="Selected Software"`)
     - `sections/03-bio-engineering-nature-and-the-garage.html` — 3D Food Forest & The Garage (`#food-forest-section`)
     - `sections/04-off-road-and-trails.html` — Off-Road & Trails Photo Gallery (`aria-label="Off-Road and Trails"`)
     - `sections/05-footer.html` — Minimal Footer (`<footer>`)
2. **Do NOT read `index.html` in its entirety by default.** Read only the target section file in `sections/` (each file includes the actual section in the centre, flanked by black contextual placeholder areas above and below showing the previous/next section's element descriptor and boundary text).
3. **Inspect neighbouring sections for transitions/interactions**: When a task involves cross-section transitions, spacing, scroll-reveal timing, or shared interactions, also read the adjacent section file(s) in `sections/`.
4. **Edit inside the split markers**:
   - Make section HTML edits **only** between `<!-- SECTION_SPLIT:BEGIN id="..." -->` and `<!-- SECTION_SPLIT:END id="..." -->` in the relevant `sections/*.html` file.
   - For shared `<head>` styles, global overlays (`#project-modal`, `#toast-message`), or `<script>` logic, edit the corresponding file in `sections/_shared/`.
5. **Rejoin & Verify After Work (Mandatory)**:
   - After completing any edits to `sections/`, **always** rejoin all sections back into `index.html` and verify integrity before committing:
     ```bash
     python3 scripts/html_sections.py reassemble
     python3 scripts/html_sections.py verify
     python3 scripts/html_sections.py reassemble --check
     ```
   - Never leave `index.html` out of sync with `sections/`.

---

## Activity Log

| Date (ISO) | Agent / Author | Action & Files Modified | Summary of Changes |
| :--- | :--- | :--- | :--- |
| 2026-11-19 | Antigravity | Created `facts.md`, Created `agents.md` | Extracted and documented all facts from `index.html` into `facts.md`. Established `agents.md` with guidelines requiring updates upon file modification. |
| 2026-11-20 | Antigravity | Updated `index.html`, `facts.md`, `agents.md`; Created `llms.txt`, `_headers`, `_redirects`, `robots.txt`, `sitemap.xml` | Implemented Generative Engine Optimization (GEO) and entity verification. Added JSON-LD schema with `sameAs`, bi-directional GitHub/Dalvi links, `/llms.txt` markdown context file, fact-dense neutral copy, and Cloudflare Pages hosting optimizations (security/cache headers, redirects, AI-friendly robots.txt, sitemap). |
| 2026-11-20 | Antigravity | Updated `index.html`, `llms.txt`, `facts.md`, `agents.md` | Anchored commercial work explicitly to legal business entity Dalvi Consultancy across the portfolio hero, footer, Schema.org Organization JSON-LD, and `/llms.txt`. |
| 2026-11-22 | Gemini | Updated `index.html`, `agents.md`; Created `garage-bikes.js` | Made the 3D Food Forest smoothly expand to full screen (`100vw × 100vh`) when fully zoomed in without WebGL framebuffer reallocation. Added a seamless full-width **The Garage** section directly beneath the garden displaying both procedural 3D voxel bikes (**Hero Impulse** and **Kawasaki KLX 230R**) spinning on illuminated turntables inside a single shared `WebGLRenderer`. Added full lazy-loading (on-demand Three.js + `garage-bikes.js` via `IntersectionObserver`), off-screen/hidden render-loop pausing, InstancedMesh batching for 748+ forest terrain/bund meshes, and mobile-adaptive voxel resolution, shadow, and DPR caps. |
| 2026-11-22 | Gemini | Updated `garage-bikes.js`, `index.html`, `agents.md` | Fixed washed-out bike colors in Three.js r128 by converting sRGB hex material/instance colors to linear (`.convertSRGBToLinear()`) and rebalancing garage studio lighting, exposure (`0.96`), and per-material `envMapIntensity`. Upgraded the 3D Food Forest scroll track (`440vh`) to a 3-phase curve: zoom in & expand to full screen (`0–36%`), hold in 1st-person interactive clearing (`36–68%`), and smoothly zoom back out into its framed glass card (`68–100%`) before entering The Garage. |
| 2026-11-22 | Gemini | Updated `garage-bikes.js`, `index.html`, `agents.md` | Combined both spinning bikes (**Hero Impulse** & **Kawasaki KLX 230R**) into a single unified plain-black (`#000000`) 3D room (removing split-screen scissor viewports, cyan rings, and bay dividers). Updated the 3D Food Forest scroll transition to silently swap the sticky backdrop from transparent (blue halftone) to solid `#000000` while at 100% full screen (`rawProgress >= 0.50`), so zooming back out transitions cleanly straight into the plain-black garage without exposing the blue background again. |
| 2026-11-24 | Gemini | Updated `garage-bikes.js`, `index.html`, `agents.md` | Recreated The Garage 3D backdrop as a batched `InstancedMesh` voxel-style motorcycle workshop (interlocking tiled floor, staggered cinder-block back wall, steel I-beams, overhead LED shop lights, red rolling tool chest, pegboard with tools, fuel jerrycan, spare knobby tires, shelving rack with oil bottles & MX helmet, paddock stand, and spinning voxel turntable plinths). Mounted a clickable 3D-wall-anchored **DirtShack.in** logo sign (`https://dirtshack.in`) inside a neon-lime voxel frame with raycast fallback. Locked both bikes (**Hero Impulse** & **Kawasaki KLX 230R**) into mirror-synced opposite-direction rotation via a shared phase for both auto-spin and horizontal drag. |
| 2026-11-24 | Gemini | Updated `garage-bikes.js`, `index.html`, `agents.md`; Created `dirtshack-logo-wide.png` | Fixed floating bikes on the voxel stands via per-instance world-space grounding (`computeInstancedMinY`) + contact shadow decals. Saved the exact full uncropped wide DirtShack logo (`dirtshack-logo-wide.png`, 1371×200) and rendered it as-is across the back garage wall as a clickable wallpaper (`https://dirtshack.in`). Replaced the 2D shrinking-window transition with a real transparent 3D architectural window cutout in the voxel garage back wall (`alpha: true` WebGLRenderer + surround occluders) and a smoothly damped 3D camera backwards dolly (`window.setGaragePullbackProgress`) that pulls directly backwards away from the corner window into the wide garage bay while keeping the live 3D Food Forest permanently visible through the glass. |
| 2026-11-27 | Antigravity | Created `scripts/html_sections.py`, `sections/` (`01-hero-card.html`..`05-footer.html`, `manifest.json`, `_shared/`); Updated `agents.md` | Built automatic HTML section splitting & lossless reassembly system with contextual black prev/next section placeholders and documented the section-first workflow in `agents.md`. |
| 2026-11-27 | Antigravity | Merged `origin/main` (`dad4a33`); Re-split `index.html` into `sections/`; Updated `agents.md` | Pulled remote garage updates, re-split `index.html` (updating section 3 to `03-bio-engineering-nature-and-the-garage.html`), and updated `agents.md` to enforce separating before work and rejoining/verifying after work. |
| 2026-11-27 | Antigravity | Updated `scripts/html_sections.py`, `sections/*.html`, `agents.md` | Added `75vh` scroll-runway height to prev/next black context placeholders, removed `.reveal-section` opacity override so IntersectionObserver/scroll-zoom/3D pullback animations play naturally, and injected `<base href="../">` in preview heads so relative assets (`garage-bikes.js`, `dirtshack-logo-wide.png`) load from `sections/`. |
| 2026-11-27 | Antigravity | Updated `sections/03-bio-engineering-nature.html`, `sections/_shared/head.html`, `sections/_shared/raw-05.html`, `garage.html`, `index.html`, `agents.md` | Implemented the Garden -> Dirt -> Pitch-Black -> Garage Lights On scroll transition: added procedural organic soil/loam `#forest-dirt-canvas` and `#forest-blackout-veil` with downward garden camera pitch (`0.62..0.96`), synced `garage-lights` `postMessage` into `garage.html` so embedded garage spotlights, key/rim lights, neon-lime sign glow, and HUD power on smoothly out of `#000000` darkness with `prefers-reduced-motion` support. |
| 2026-11-27 | Antigravity | Updated `sections/_shared/head.html`, `sections/_shared/raw-05.html`, `index.html`, `sections/*.html`, `agents.md` | Updated the Selected Software marquee pills so each pill smoothly extends downwards to reveal its project description (`proj.description`) as the user scrolls down, using CSS `view-timeline` (`animation-timeline` / `animation-range`) with `@media (prefers-reduced-motion: no-preference)` and a `--pill-expand` scroll fallback for non-supporting browsers. |
| 2026-11-29 | Antigravity | Updated `garage.html`, `agents.md` | Replaced the left-bay 4-pane window and outdoor food-forest diorama in `garage.html` with a continuous cinder-block back wall, rear-left overhead shop light bar, dedicated `helmetSpot` spotlight, and an illuminated steel multi-tier **Helmet Stand** holding 4 pedestal-mounted voxel MX/rally helmets, MX riding boots, gloves, and flanking dirt-bike-proportioned knobby tire stack + spoked spare wheel leaning cleanly against the helmet stand & jerrycan. |
| 2026-11-29 | Antigravity | Updated `garage.html`, `garage-impulse.js`, `garage-klx230.js`, `agents.md` | Rebuilt `buildTurntable` in `garage.html` into a single 2-layer 3D voxel spinning plate (wider charcoal lower voxel tier with segmented cyan LED step accents + inset brushed gunmetal upper voxel deck, removing the stationary bottom plinth), added per-instance `InstancedMesh` grounding (`groundBikeOnPlate`) and soft contact shadow decals (`attachBikeWithContactShadow`) so both bikes sit flush on the plate, and converted sRGB hex colors to linear (`.convertSRGBToLinear()`) with tuned `envMapIntensity` and richer paint/rubber values in `garage-impulse.js` and `garage-klx230.js`. |
| 2026-12-03 | Antigravity | Updated `sections/_shared/head.html`, `sections/_shared/raw-02.html`, `sections/_shared/raw-05.html`, `sections/01-hero-card.html`..`05-footer.html`, `index.html`, `garage.html`, `impulse.html`, `klx230.html`, `sitemap.xml`, `agents.md` | Completed full website audit & optimization: added canonical/OG/Twitter/favicon metadata across all pages and updated `sitemap.xml`; removed `cdn.tailwindcss.com` from `garage.html` and made Google Fonts non-render-blocking; fixed WCAG 2.2 AA zoom restrictions (`user-scalable=no`), focus trapping/restoration in `#project-modal`, `:focus-visible` outlines, target sizes, `aria-hidden` on decorative SVGs, and `prefers-reduced-motion` guards; fixed `#modal-site-iframe` fallback occlusion and `break-all` word-splitting, eliminated 404 favicon requests, attenuated cyan halftone backdrop for text contrast, and improved mobile 3D garage framing and footer wrapping. |
| 2026-12-03 | Antigravity | Updated `sections/_shared/head.html`, `sections/_shared/raw-00.html`, `sections/_shared/raw-04.html`, `sections/_shared/raw-05.html`, `sections/01-hero-card.html`..`05-footer.html`, `garage.html`, `index.html`, `agents.md` | Redesigned navigation and layout into a full-viewport (`100vh`/`100dvh`) slide-based experience with sections arranged side-by-side (`flex-direction: row` + `translate3d(-100% * index, 0, 0)`): locked document scroll inside `#slides-viewport`/`#slides-track`, added left/right liquid glass Prev/Next buttons and bottom progress dots, implemented wheel/trackpad momentum-guarded scroll-to-navigate, horizontal/vertical touch swipe, and keyboard (`ArrowUp`/`ArrowDown`/`ArrowLeft`/`ArrowRight`, `PageUp`/`PageDown`, `Home`/`End`) navigation with `inert` slide management and `prefers-reduced-motion` support; removed intra-section scroll reveals, hero parallax, scroll-triggered marquee pill expansion, and the 260vh food forest scroll-zoom/dirt/blackout track; updated `garage.html` to forward keyboard and vertical swipe navigation to the parent slideshow. |
| 2026-12-03 | Antigravity | Removed `garage-bikes.js`, `sections/03-bio-engineering-nature-and-the-garage.html`, `sections/04-off-road-and-trails.html`; Updated `agents.md` | Cleaned up unused legacy files (`garage-bikes.js` superseded by `garage-impulse.js` + `garage-klx230.js`, and orphaned section split files not referenced in `sections/manifest.json` or `index.html`). |
| 2026-12-03 | Antigravity | Added `sections/05-organic-ai.html`, `sections/embeds/ai.html`; Moved `garage.html`, `garage-impulse.js`, `garage-klx230.js`, `impulse.html`, `klx230.html`, `dirtshack-logo-wide.png` to `sections/embeds/`; Renamed `sections/05-footer.html` -> `sections/06-footer.html`; Updated `sections/04-the-garage-3d-motorcycles.html`, `sections/manifest.json`, `sections/_shared/raw-05.html`, `_redirects`, `sitemap.xml`, `index.html`, `agents.md` | Embedded `ai.html` (Organic AI 3D showcase) as section 5 before the footer (`06-footer.html`), added parent-iframe visibility/wheel/key/swipe messaging in `ai.html` and `raw-05.html`, and organized all section-related embeds and 3D assets into `sections/embeds/` with 301 redirects in `_redirects` and updated `sitemap.xml`. |
