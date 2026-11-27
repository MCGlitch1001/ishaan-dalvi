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

### Mandatory Section-First Rules for AI Agents
1. **Do NOT read `index.html` in its entirety by default.** Treat `sections/` as the primary working surface for page sections.
2. **Identify the relevant section first**: Run `python3 scripts/html_sections.py status` (or inspect `sections/manifest.json`) to map your task to the appropriate section file:
   - `sections/01-hero-card.html` — Hero Monolith (`<main>` / `#hero-card`)
   - `sections/02-selected-software.html` — Selected Software Marquee (`aria-label="Selected Software"`)
   - `sections/03-bio-engineering-nature.html` — 3D Food Forest (`#food-forest-section`)
   - `sections/04-off-road-and-trails.html` — Off-Road & Trails Photo Gallery (`aria-label="Off-Road and Trails"`)
   - `sections/05-footer.html` — Minimal Footer (`<footer>`)
3. **Read only the target section file** (each file includes the actual section in the centre, flanked by black contextual placeholder areas above and below showing the previous/next section's element descriptor and boundary text).
4. **Inspect neighbouring sections for transitions/interactions**: When a task involves cross-section transitions, spacing, scroll-reveal timing, or shared interactions, also read the adjacent section file(s) in `sections/`.
5. **Edit inside the split markers and reassemble**:
   - Make section HTML edits **only** between `<!-- SECTION_SPLIT:BEGIN id="..." -->` and `<!-- SECTION_SPLIT:END id="..." -->` in the relevant `sections/*.html` file.
   - For shared `<head>` styles, global overlays (`#project-modal`, `#toast-message`), or `<script>` logic, edit the corresponding file in `sections/_shared/`.
   - After editing, reassemble and verify `index.html`:
     ```bash
     python3 scripts/html_sections.py reassemble
     python3 scripts/html_sections.py verify
     ```
   - If `index.html` was edited directly outside this workflow, re-sync the split files with:
     ```bash
     python3 scripts/html_sections.py split
     ```

---

## Activity Log

| Date (ISO) | Agent / Author | Action & Files Modified | Summary of Changes |
| :--- | :--- | :--- | :--- |
| 2026-11-19 | Antigravity | Created `facts.md`, Created `agents.md` | Extracted and documented all facts from `index.html` into `facts.md`. Established `agents.md` with guidelines requiring updates upon file modification. |
| 2026-11-20 | Antigravity | Updated `index.html`, `facts.md`, `agents.md`; Created `llms.txt`, `_headers`, `_redirects`, `robots.txt`, `sitemap.xml` | Implemented Generative Engine Optimization (GEO) and entity verification. Added JSON-LD schema with `sameAs`, bi-directional GitHub/Dalvi links, `/llms.txt` markdown context file, fact-dense neutral copy, and Cloudflare Pages hosting optimizations (security/cache headers, redirects, AI-friendly robots.txt, sitemap). |
| 2026-11-20 | Antigravity | Updated `index.html`, `llms.txt`, `facts.md`, `agents.md` | Anchored commercial work explicitly to legal business entity Dalvi Consultancy across the portfolio hero, footer, Schema.org Organization JSON-LD, and `/llms.txt`. |
| 2026-11-27 | Antigravity | Created `scripts/html_sections.py`, `sections/` (`01-hero-card.html`..`05-footer.html`, `manifest.json`, `_shared/`); Updated `agents.md` | Built automatic HTML section splitting & lossless reassembly system with contextual black prev/next section placeholders and documented the section-first workflow in `agents.md`. |
