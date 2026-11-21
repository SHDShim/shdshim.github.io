"""Read the full CV's journal articles without writing to the linked repository.

This is a deliberately limited reader for the CV's publication macros, not a TeX
engine. Unsupported macros and conditionals fail visibly instead of losing text.
Book chapters and non-peer-reviewed articles remain outside the website scope.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

from publication_utils import CV_ROOT, normalize_doi, normalize_title


def uncomment(text: str) -> str:
    return re.sub(r"(?<!\\)%[^\n]*", "", text)


def full_cv_branch(text: str) -> str:
    """Select the full-CV branch of the wrapper's shortcv conditionals."""
    active = [True]
    result = []
    for part in re.split(r"(\\ifdefined\\shortcv\b|\\else\b|\\fi\b)", text):
        if part == r"\ifdefined\shortcv":
            active.append(False)
        elif part == r"\else":
            if len(active) == 1:
                raise ValueError("Unexpected CV \\else")
            active[-1] = not active[-1]
        elif part == r"\fi":
            if len(active) == 1:
                raise ValueError("Unexpected CV \\fi")
            active.pop()
        elif all(active):
            if re.search(r"\\if[a-zA-Z]+", part):
                raise ValueError("Unsupported conditional in CV publication input")
            result.append(part)
    if len(active) != 1:
        raise ValueError("Unclosed CV conditional")
    return "".join(result)


def journal_sources(cv_root: Path) -> list[Path]:
    """Follow publication inputs from the full publication CV entry document."""
    sources = []

    def visit(path: Path, stack: tuple[Path, ...] = ()) -> None:
        resolved = path.resolve()
        if not resolved.is_relative_to(cv_root.resolve()):
            raise ValueError(f"CV input escapes the linked repository: {path}")
        if resolved in stack:
            raise ValueError(f"Recursive CV input: {path}")
        text = full_cv_branch(uncomment(path.read_text(encoding="utf-8")))
        inputs = re.findall(r"\\input\s*\{([^}]+)\}", text)
        for name in inputs:
            # The entry also loads software, talks, and layout files.
            if not name.startswith("content/research/publications"):
                continue
            if name.endswith("publications-other.tex"):
                continue
            child = cv_root / name
            if not child.suffix:
                child = child.with_suffix(".tex")
            visit(child, (*stack, resolved))
        if re.search(r"\\item\b", text):
            sources.append(path)

    visit(cv_root / "cv-shim-publist.tex")
    if not sources:
        raise ValueError("No active CV journal-article sources found")
    return sources


def latex_html(text: str) -> str:
    """Render the small set of citation macros used by the linked CV."""
    position = 0

    def group() -> str:
        nonlocal position
        while position < len(text) and text[position].isspace():
            position += 1
        if position >= len(text) or text[position] != "{":
            raise ValueError(f"Expected CV macro argument near {text[position:position + 50]!r}")
        position += 1
        return render(True)

    def render(nested: bool = False) -> str:
        nonlocal position
        output = []
        while position < len(text):
            char = text[position]
            position += 1
            if char == "}":
                if not nested:
                    raise ValueError("Unbalanced CV citation braces")
                return "".join(output)
            if char == "{":
                output.append(render(True))
            elif char == "$":
                continue
            elif char == "~":
                output.append(" ")
            elif char in "_^":
                if position < len(text) and text[position] == "{":
                    value = group()
                else:
                    value = html.escape(text[position:position + 1])
                    position += 1
                tag = "sub" if char == "_" else "sup"
                output.append(f"<{tag}>{value}</{tag}>")
            elif char == "\\":
                match = re.match(r"[a-zA-Z]+", text[position:])
                if not match:
                    escaped = text[position:position + 1]
                    position += 1
                    output.append(" " if escaped in (",", " ", "\\") else html.escape(escaped))
                    continue
                command = match.group()
                position += len(command)
                tags = {"textbf": "strong", "textit": "em", "textsubscript": "sub", "textsuperscript": "sup"}
                if command in tags:
                    value = group().strip()
                    output.append(f"<{tags[command]}>{value}</{tags[command]}>")
                elif command == "marginnote":
                    group()
                elif command == "doi":
                    doi = html.unescape(group())
                    output.append(f'<a class="text-link" href="https://doi.org/{html.escape(doi, quote=True)}" target="_blank" rel="noreferrer">DOI</a>')
                elif command == "newblock":
                    output.append(" ")
                elif command in {"tagPlanet", "tagTechn"}:
                    pass
                elif command in {"prime", "circ", "delta", "tau"}:
                    output.append({"prime": "′", "circ": "°", "delta": "δ", "tau": "τ"}[command])
                else:
                    raise ValueError(f"Unsupported CV citation macro: \\{command}")
            else:
                output.append(html.escape(char))
        if nested:
            raise ValueError("Unclosed CV citation argument")
        return "".join(output)

    return re.sub(r"\s+", " ", render()).strip()


def load_cv_publications(cv_root: Path = CV_ROOT) -> list[dict]:
    records = []
    seen = set()
    for source in journal_sources(cv_root):
        text = full_cv_branch(uncomment(source.read_text(encoding="utf-8")))
        for chunk in re.split(r"\\item\b", text)[1:]:
            # Citation ends at its publication year. Subsequent CV notes and
            # press coverage are not citation metadata.
            end = re.search(r"(?:,\s*|\s+)((?:19|20)\d{2})\s*\.", chunk)
            if not end:
                raise ValueError(f"Missing publication year in {source}: {chunk[:100]}")
            citation = chunk[:end.end()]
            year = int(end.group(1))
            doi_match = re.search(r"\\doi\{([^}]+)\}", citation)
            doi = normalize_doi(doi_match.group(1)) if doi_match else ""
            rendered = latex_html(citation)
            # A title hint for matching DOI-less records against existing HTML.
            blocks = re.split(r"\\newblock\b", citation)
            title = blocks[1].strip().split(". ", 1)[0] if len(blocks) > 1 else citation
            title_norm = normalize_title(latex_html(title))
            key = doi or (year, title_norm)
            if key in seen:
                raise ValueError(f"Duplicate CV publication: {key}")
            seen.add(key)
            records.append({"doi": doi, "year": year, "title": title,
                            "title_norm": title_norm, "entry_html": rendered,
                            "source": str(source.relative_to(cv_root))})
    if not records:
        raise ValueError("CV journal-article list is empty")
    return records


def matches(record: dict, entry: dict) -> bool:
    if record["doi"] and record["doi"] == entry["doi"]:
        return True
    title = record["title_norm"]
    return bool(title and record["year"] == entry["year"] and
                title in normalize_title(entry.get("entry_html", entry.get("title", ""))))
