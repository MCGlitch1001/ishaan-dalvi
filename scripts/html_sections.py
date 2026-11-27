#!/usr/bin/env python3
"""Automatic HTML Section Splitting & Reassembly System.

Splits a monolithic HTML file (e.g., index.html) into independently readable,
browser-previewable section HTML files with contextual black placeholder areas
above and below each section, and losslessly reassembles them back into the
original HTML file.

Zero external dependencies (Python 3 standard library only).
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass, asdict
from html.parser import HTMLParser
from pathlib import Path
from typing import List, Optional, Tuple


VOID_ELEMENTS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
})

SECTION_TAGS = frozenset({
    "main", "section", "header", "footer", "article", "nav",
})

BEGIN_MARKER_RE = re.compile(
    r'<!--\s*SECTION_SPLIT:BEGIN\s+id="([^"]+)"\s*-->\r?\n?'
)
END_MARKER_RE = re.compile(
    r'\r?\n?<!--\s*SECTION_SPLIT:END\s+id="([^"]+)"\s*-->'
)

PREVIEW_STYLE = """  <style data-section-preview="true">
    /* Contextual preview placeholders (stripped during reassembly) */
    .section-context-placeholder {
      position: relative;
      z-index: 10;
      min-height: 75vh;
      display: flex;
      align-items: center;
      background: #000000;
      color: #9ba4b5;
      border-top: 1px dashed rgba(6, 182, 212, 0.28);
      border-bottom: 1px dashed rgba(6, 182, 212, 0.28);
      padding: 40px 24px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12px;
      line-height: 1.6;
    }
    .section-context-placeholder.is-edge {
      min-height: 0;
      padding: 18px 24px;
    }
    .section-context-inner {
      width: 100%;
      max-width: 1120px;
      margin: 0 auto;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .section-context-badge {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      font-size: 11px;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: #67e8f9;
      font-weight: 600;
    }
    .section-context-meta {
      color: #cbd5e1;
      font-size: 12px;
    }
    .section-context-boundary {
      color: #64748b;
      font-size: 11.5px;
      border-left: 2px solid rgba(6, 182, 212, 0.35);
      padding-left: 10px;
      margin-top: 2px;
      white-space: pre-wrap;
      word-break: break-word;
    }
  </style>
"""


@dataclass
class SpanNode:
    """Represents a parsed HTML element or comment with exact source offsets."""
    kind: str  # "element" | "comment"
    tag: str
    attrs: dict
    start: int
    end: int
    children: List["SpanNode"]


class OffsetScanner(HTMLParser):
    """Resilient HTML parser that records exact character spans in the source."""

    def __init__(self, source: str) -> None:
        super().__init__(convert_charrefs=False)
        self.source = source
        self.line_starts = [0]
        for idx, ch in enumerate(source):
            if ch == "\n":
                self.line_starts.append(idx + 1)
        self.root = SpanNode(
            kind="element", tag="__root__", attrs={},
            start=0, end=len(source), children=[]
        )
        self.stack: List[SpanNode] = [self.root]
        self._in_raw_text: Optional[str] = None

    def _pos_to_index(self) -> int:
        lineno, col = self.getpos()
        if lineno - 1 < len(self.line_starts):
            return self.line_starts[lineno - 1] + col
        return len(self.source)

    def _find_tag_end(self, start_idx: int) -> int:
        """Find the closing '>' of a tag starting at start_idx, respecting quotes."""
        i = start_idx
        n = len(self.source)
        quote: Optional[str] = None
        while i < n:
            ch = self.source[i]
            if quote is not None:
                if ch == quote:
                    quote = None
            else:
                if ch in ('"', "'"):
                    quote = ch
                elif ch == ">":
                    return i + 1
            i += 1
        return n

    def handle_starttag(self, tag: str, attrs: list) -> None:
        tag_lower = tag.lower()
        start = self._pos_to_index()
        end = self._find_tag_end(start)
        # HTML5 implicit close: <body> closes an unclosed <head>
        if tag_lower == "body":
            for idx in range(len(self.stack) - 1, 0, -1):
                if self.stack[idx].tag == "head":
                    while len(self.stack) - 1 >= idx:
                        unclosed = self.stack.pop()
                        unclosed.end = start
                    break
        attr_dict = {k.lower(): (v if v is not None else "") for k, v in attrs}
        node = SpanNode(
            kind="element", tag=tag_lower, attrs=attr_dict,
            start=start, end=end, children=[]
        )
        self.stack[-1].children.append(node)
        if tag_lower not in VOID_ELEMENTS:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        tag_lower = tag.lower()
        start = self._pos_to_index()
        end = self._find_tag_end(start)
        attr_dict = {k.lower(): (v if v is not None else "") for k, v in attrs}
        node = SpanNode(
            kind="element", tag=tag_lower, attrs=attr_dict,
            start=start, end=end, children=[]
        )
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag: str) -> None:
        tag_lower = tag.lower()
        if tag_lower in VOID_ELEMENTS:
            return
        start = self._pos_to_index()
        end = self._find_tag_end(start)
        # Search stack from top down for matching open tag
        for idx in range(len(self.stack) - 1, 0, -1):
            if self.stack[idx].tag == tag_lower:
                # Close this tag and any unclosed children inside it
                while len(self.stack) - 1 > idx:
                    unclosed = self.stack.pop()
                    unclosed.end = start
                matched = self.stack.pop()
                matched.end = end
                return
        # Stray closing tag with no matching open tag: ignore gracefully

    def handle_comment(self, data: str) -> None:
        start = self._pos_to_index()
        close_idx = self.source.find("-->", start + 4)
        end = (close_idx + 3) if close_idx != -1 else len(self.source)
        node = SpanNode(
            kind="comment", tag="__comment__", attrs={},
            start=start, end=end, children=[]
        )
        self.stack[-1].children.append(node)

    def close_remaining(self) -> None:
        eof = len(self.source)
        while len(self.stack) > 1:
            node = self.stack.pop()
            node.end = eof


def parse_html_spans(source: str) -> SpanNode:
    scanner = OffsetScanner(source)
    scanner.feed(source)
    scanner.close()
    scanner.close_remaining()
    return scanner.root


def find_first_tag(node: SpanNode, tag_name: str) -> Optional[SpanNode]:
    for child in node.children:
        if child.kind == "element" and child.tag == tag_name:
            return child
        found = find_first_tag(child, tag_name)
        if found is not None:
            return found
    return None


def slugify(text: str, fallback: str = "section") -> str:
    cleaned = html.unescape(text).strip().lower()
    cleaned = cleaned.replace("&", " and ")
    cleaned = re.sub(r"[^a-z0-9]+", "-", cleaned)
    cleaned = cleaned.strip("-")
    return cleaned[:48] if cleaned else fallback


def extract_text_snippets(raw_html: str) -> List[str]:
    """Extract readable text lines from an HTML fragment, ignoring script/style."""
    stripped = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
    stripped = re.sub(r"<!--.*?-->", " ", stripped, flags=re.S)
    stripped = re.sub(r"<[^>]+>", "\n", stripped)
    lines = []
    for line in stripped.splitlines():
        norm = re.sub(r"\s+", " ", html.unescape(line)).strip()
        if norm:
            lines.append(norm)
    return lines


def extract_first_heading(raw_html: str) -> Optional[str]:
    m = re.search(r"<h[1-6]\b[^>]*>(.*?)</h[1-6]>", raw_html, flags=re.S | re.I)
    if not m:
        return None
    text = re.sub(r"<[^>]+>", " ", m.group(1))
    return re.sub(r"\s+", " ", html.unescape(text)).strip() or None


def derive_section_slug(node: SpanNode, raw_html: str, index: int) -> str:
    aria = node.attrs.get("aria-label", "").strip()
    if aria:
        return slugify(aria, f"section-{index}")
    el_id = node.attrs.get("id", "").strip()
    if el_id:
        return slugify(el_id, f"section-{index}")
    # Check immediate semantic child (e.g., <main><section id="hero-card">)
    for child in node.children:
        if child.kind == "element" and child.tag in SECTION_TAGS:
            c_aria = child.attrs.get("aria-label", "").strip()
            if c_aria:
                return slugify(c_aria, f"section-{index}")
            c_id = child.attrs.get("id", "").strip()
            if c_id:
                return slugify(c_id, f"section-{index}")
    heading = extract_first_heading(raw_html)
    if heading:
        return slugify(heading, f"section-{index}")
    return slugify(node.tag, f"section-{index}")


def describe_element(node: SpanNode) -> str:
    parts = [f"<{node.tag}"]
    if node.attrs.get("id"):
        parts.append(f'#{node.attrs["id"]}')
    if node.attrs.get("class"):
        classes = node.attrs["class"].split()
        preview_cls = " ".join(classes[:6])
        if len(classes) > 6:
            preview_cls += f" (+{len(classes) - 6} more)"
        parts.append(f' class="{preview_cls}"')
    parts.append(">")
    return "".join(parts)


def collect_section_nodes(body_node: SpanNode) -> List[SpanNode]:
    """Identify top-level semantic sections inside <body>."""
    sections: List[SpanNode] = []
    for child in body_node.children:
        if child.kind != "element":
            continue
        if child.tag == "main":
            inner_sections = [
                c for c in child.children
                if c.kind == "element" and c.tag in SECTION_TAGS
            ]
            # If <main> wraps multiple sections, split those; otherwise treat <main> as one section.
            if len(inner_sections) >= 2:
                sections.extend(inner_sections)
            else:
                sections.append(child)
        elif child.tag in SECTION_TAGS:
            sections.append(child)
    return sections


def attach_leading_comments(
    source: str,
    body_children: List[SpanNode],
    section_nodes: List[SpanNode],
) -> List[Tuple[SpanNode, int, int]]:
    """Return (node, span_start, span_end) including immediately preceding comments."""
    # Map node id -> preceding comment start if separated only by whitespace
    flat_comments: List[SpanNode] = []
    def gather_comments(n: SpanNode) -> None:
        for c in n.children:
            if c.kind == "comment":
                flat_comments.append(c)
            elif c.kind == "element" and c.tag == "main":
                gather_comments(c)

    for c in body_children:
        if c.kind == "comment":
            flat_comments.append(c)
        elif c.kind == "element" and c.tag == "main":
            gather_comments(c)

    results: List[Tuple[SpanNode, int, int]] = []
    for sec in section_nodes:
        span_start = sec.start
        # Walk backwards through comments that end right before span_start (only whitespace between)
        for com in reversed(flat_comments):
            if com.end <= span_start and source[com.end:span_start].strip() == "":
                span_start = com.start
        results.append((sec, span_start, sec.end))
    return results


def build_context_html(
    direction: str,  # "prev" | "next"
    neighbor: Optional[dict],
) -> str:
    label = "PREVIOUS SECTION" if direction == "prev" else "NEXT SECTION"
    if neighbor is None:
        edge_msg = "START OF DOCUMENT (No preceding section)" if direction == "prev" else "END OF DOCUMENT (No following section)"
        return (
            f'  <div class="section-context-placeholder is-edge" data-section-context="{direction}" aria-hidden="true">\n'
            f'    <div class="section-context-inner">\n'
            f'      <span class="section-context-badge">{label}</span>\n'
            f'      <div class="section-context-meta">{html.escape(edge_msg)}</div>\n'
            f'    </div>\n'
            f'  </div>\n'
        )

    boundary_text = neighbor["end_boundary"] if direction == "prev" else neighbor["start_boundary"]
    boundary_label = "Closing boundary" if direction == "prev" else "Opening boundary"
    title_part = f' — "{neighbor["title"]}"' if neighbor.get("title") else ""
    return (
        f'  <div class="section-context-placeholder" data-section-context="{direction}" aria-hidden="true">\n'
        f'    <div class="section-context-inner">\n'
        f'      <span class="section-context-badge">{label}: {html.escape(neighbor["id"])} ({html.escape(neighbor["file"])})</span>\n'
        f'      <div class="section-context-meta">Element: <code>{html.escape(neighbor["descriptor"])}</code>{html.escape(title_part)}</div>\n'
        f'      <div class="section-context-boundary">{boundary_label}: {html.escape(boundary_text)}</div>\n'
        f'    </div>\n'
        f'  </div>\n'
    )


def build_boundary_summary(raw_html: str) -> Tuple[Optional[str], str, str]:
    title = extract_first_heading(raw_html)
    snippets = extract_text_snippets(raw_html)
    if not snippets:
        return title, "(no text content)", "(no text content)"
    start_summary = " | ".join(snippets[:3])[:220]
    end_summary = " | ".join(snippets[-3:])[:220]
    return title, start_summary, end_summary


def inject_preview_style(head_html: str) -> str:
    result = head_html
    # Add <base href="../"> so relative assets (e.g. garage-bikes.js, images) resolve from sections/
    open_match = re.search(r"<head\b[^>]*>", result, flags=re.I)
    if open_match:
        idx = open_match.end()
        result = result[:idx] + '\n  <base href="../" data-section-preview="true">' + result[idx:]
    close_idx = result.lower().rfind("</head>")
    if close_idx != -1:
        return result[:close_idx] + PREVIEW_STYLE + result[close_idx:]
    return result + PREVIEW_STYLE


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def cmd_split(args: argparse.Namespace) -> int:
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        return 1

    source = input_path.read_text(encoding="utf-8")
    out_dir = Path(args.output_dir)
    shared_dir = out_dir / "_shared"

    root = parse_html_spans(source)
    head_node = find_first_tag(root, "head")
    body_node = find_first_tag(root, "body")

    if body_node is None:
        print("Error: no <body> element found in HTML.", file=sys.stderr)
        return 1

    # Determine exact head and body boundaries
    if head_node is not None:
        head_start = head_node.start
        head_end = min(head_node.end, body_node.start)
    else:
        head_start, head_end = body_node.start, body_node.start

    body_open_end = body_node.start
    while body_open_end < len(source) and source[body_open_end] != ">":
        body_open_end += 1
    if body_open_end < len(source):
        body_open_end += 1

    # Find </body> tag start
    body_close_start = source.lower().rfind("</body>", body_open_end, body_node.end)
    if body_close_start == -1:
        body_close_start = body_node.end

    doctype_and_html_open = source[:head_start]
    head_html = source[head_start:head_end]
    between_head_and_body = source[head_end:body_node.start]
    body_open_tag = source[body_node.start:body_open_end]
    body_close_and_suffix = source[body_close_start:]

    section_nodes = collect_section_nodes(body_node)
    if not section_nodes:
        print("Error: no semantic sections (<main>, <section>, <header>, <footer>, <article>, <nav>) found.", file=sys.stderr)
        return 1

    section_spans = attach_leading_comments(source, body_node.children, section_nodes)

    # Build ordered segments covering [body_open_end, body_close_start)
    segments = []
    sections_meta = []
    used_ids = set()
    cursor = body_open_end
    raw_idx = 0

    for idx, (sec_node, span_start, span_end) in enumerate(section_spans, 1):
        if span_start > cursor:
            raw_content = source[cursor:span_start]
            raw_file = f"_shared/raw-{raw_idx:02d}.html"
            atomic_write(out_dir / raw_file, raw_content)
            segments.append({"type": "raw", "file": raw_file})
            raw_idx += 1

        slug = derive_section_slug(sec_node, source[span_start:span_end], idx)
        sec_id = f"{idx:02d}-{slug}"
        if sec_id in used_ids:
            sec_id = f"{sec_id}-{idx}"
        used_ids.add(sec_id)

        sec_file = f"{sec_id}.html"
        sec_html = source[span_start:span_end]
        title, start_b, end_b = build_boundary_summary(sec_html)
        meta = {
            "id": sec_id,
            "file": sec_file,
            "tag": sec_node.tag,
            "descriptor": describe_element(sec_node),
            "title": title,
            "start_boundary": start_b,
            "end_boundary": end_b,
            "html": sec_html,
        }
        sections_meta.append(meta)
        segments.append({"type": "section", "id": sec_id, "file": sec_file})
        cursor = span_end

    if cursor < body_close_start:
        raw_content = source[cursor:body_close_start]
        raw_file = f"_shared/raw-{raw_idx:02d}.html"
        atomic_write(out_dir / raw_file, raw_content)
        segments.append({"type": "raw", "file": raw_file})

    # Write shared head
    atomic_write(shared_dir / "head.html", head_html)

    # Collect runtime support fragments (overlays/scripts) for standalone section previews
    preview_head = inject_preview_style(head_html)
    bg_canvas_html = ""
    trailing_runtime_html = ""
    for seg in segments:
        if seg["type"] == "raw":
            raw_text = (out_dir / seg["file"]).read_text(encoding="utf-8")
            if 'id="bg-canvas"' in raw_text and not bg_canvas_html:
                bg_canvas_html = raw_text
            elif any(tok in raw_text for tok in ('id="project-modal"', 'id="toast-message"', "<script")):
                trailing_runtime_html += raw_text

    # Write each standalone section file with prev/next black context placeholders
    for i, meta in enumerate(sections_meta):
        prev_meta = sections_meta[i - 1] if i > 0 else None
        next_meta = sections_meta[i + 1] if i + 1 < len(sections_meta) else None

        prev_box = build_context_html("prev", prev_meta)
        next_box = build_context_html("next", next_meta)

        sec_doc = (
            f"{doctype_and_html_open}"
            f"{preview_head}"
            f"{between_head_and_body}"
            f"{body_open_tag}\n"
            f"{bg_canvas_html}"
            f"{prev_box}\n"
            f'<!-- SECTION_SPLIT:BEGIN id="{meta["id"]}" -->\n'
            f'{meta["html"]}\n'
            f'<!-- SECTION_SPLIT:END id="{meta["id"]}" -->\n\n'
            f"{next_box}"
            f"{trailing_runtime_html}"
            f"{body_close_and_suffix}"
        )
        atomic_write(out_dir / meta["file"], sec_doc)

    manifest = {
        "version": 1,
        "source_file": str(input_path),
        "source_sha256": sha256_text(source),
        "doctype_and_html_open": doctype_and_html_open,
        "head_file": "_shared/head.html",
        "between_head_and_body": between_head_and_body,
        "body_open_tag": body_open_tag,
        "body_close_and_suffix": body_close_and_suffix,
        "segments": segments,
        "sections": [
            {k: v for k, v in m.items() if k != "html"}
            for m in sections_meta
        ],
    }
    atomic_write(out_dir / "manifest.json", json.dumps(manifest, indent=2) + "\n")

    print(f"Split {input_path} into {len(sections_meta)} section(s) in {out_dir}/:")
    for m in sections_meta:
        print(f"  - {out_dir / m['file']} ({m['descriptor']})")
    return 0


def extract_section_body(section_path: Path, expected_id: str) -> str:
    content = section_path.read_text(encoding="utf-8")
    begins = list(BEGIN_MARKER_RE.finditer(content))
    ends = list(END_MARKER_RE.finditer(content))

    matching_begins = [m for m in begins if m.group(1) == expected_id]
    matching_ends = [m for m in ends if m.group(1) == expected_id]

    if len(matching_begins) != 1 or len(matching_ends) != 1:
        raise ValueError(
            f"{section_path}: expected exactly 1 BEGIN and 1 END marker for id='{expected_id}', "
            f"found {len(matching_begins)} BEGIN and {len(matching_ends)} END."
        )

    b_match = matching_begins[0]
    e_match = matching_ends[0]
    if b_match.end() > e_match.start():
        raise ValueError(f"{section_path}: END marker appears before BEGIN marker for id='{expected_id}'.")

    return content[b_match.end():e_match.start()]


def reassemble_from_manifest(manifest_path: Path) -> Tuple[str, dict]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    base_dir = manifest_path.parent

    head_html = (base_dir / manifest["head_file"]).read_text(encoding="utf-8")
    parts = [
        manifest["doctype_and_html_open"],
        head_html,
        manifest["between_head_and_body"],
        manifest["body_open_tag"],
    ]

    seen_sections = set()
    for seg in manifest["segments"]:
        if seg["type"] == "raw":
            parts.append((base_dir / seg["file"]).read_text(encoding="utf-8"))
        elif seg["type"] == "section":
            sec_id = seg["id"]
            if sec_id in seen_sections:
                raise ValueError(f"Duplicate section id in manifest: {sec_id}")
            seen_sections.add(sec_id)
            sec_html = extract_section_body(base_dir / seg["file"], sec_id)
            parts.append(sec_html)
        else:
            raise ValueError(f"Unknown segment type in manifest: {seg['type']}")

    parts.append(manifest["body_close_and_suffix"])
    return "".join(parts), manifest


def cmd_reassemble(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    if not manifest_path.exists():
        print(f"Error: manifest not found: {manifest_path}", file=sys.stderr)
        return 1

    try:
        assembled, manifest = reassemble_from_manifest(manifest_path)
    except Exception as exc:
        print(f"Error during reassembly: {exc}", file=sys.stderr)
        return 1

    output_path = Path(args.output) if args.output else Path(manifest["source_file"])
    if args.check:
        if not output_path.exists():
            print(f"Check failed: {output_path} does not exist.", file=sys.stderr)
            return 1
        current = output_path.read_text(encoding="utf-8")
        if current == assembled:
            print(f"OK: {output_path} matches reassembled sections byte-for-byte.")
            return 0
        print(f"DIFF: {output_path} differs from reassembled sections.")
        return 2

    atomic_write(output_path, assembled)
    print(f"Reassembled {len(manifest['sections'])} section(s) -> {output_path} ({len(assembled)} bytes)")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    if not manifest_path.exists():
        print(f"Error: manifest not found: {manifest_path}", file=sys.stderr)
        return 1

    try:
        assembled, manifest = reassemble_from_manifest(manifest_path)
    except Exception as exc:
        print(f"Verification FAILED: {exc}", file=sys.stderr)
        return 1

    assembled_sha = sha256_text(assembled)
    orig_sha = manifest.get("source_sha256")
    print(f"Sections verified: {len(manifest['sections'])}")
    print(f"Reassembled SHA-256: {assembled_sha}")
    if orig_sha:
        match = "EXACT MATCH" if assembled_sha == orig_sha else "MODIFIED (sections edited since split)"
        print(f"Original SHA-256:    {orig_sha} ({match})")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    if not manifest_path.exists():
        print(f"No manifest found at {manifest_path}. Run 'split' first.")
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    print(f"Source: {manifest['source_file']}")
    print(f"Sections ({len(manifest['sections'])}):")
    for sec in manifest["sections"]:
        title = f' - "{sec["title"]}"' if sec.get("title") else ""
        print(f"  {sec['file']:36s} {sec['descriptor']}{title}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Automatic HTML Section Splitting & Reassembly System"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_split = sub.add_parser("split", help="Split HTML file into section files")
    p_split.add_argument("--input", default="index.html", help="Input HTML file (default: index.html)")
    p_split.add_argument("--output-dir", default="sections", help="Output directory (default: sections)")
    p_split.set_defaults(func=cmd_split)

    p_reasm = sub.add_parser("reassemble", help="Reassemble section files into HTML")
    p_reasm.add_argument("--manifest", default="sections/manifest.json", help="Path to manifest.json")
    p_reasm.add_argument("--output", default=None, help="Output HTML path (default: manifest source_file)")
    p_reasm.add_argument("--check", action="store_true", help="Check if output matches reassembled HTML without writing")
    p_reasm.set_defaults(func=cmd_reassemble)

    p_verify = sub.add_parser("verify", help="Verify section markers and reassembly integrity")
    p_verify.add_argument("--manifest", default="sections/manifest.json", help="Path to manifest.json")
    p_verify.set_defaults(func=cmd_verify)

    p_status = sub.add_parser("status", help="Show split sections status")
    p_status.add_argument("--manifest", default="sections/manifest.json", help="Path to manifest.json")
    p_status.set_defaults(func=cmd_status)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
