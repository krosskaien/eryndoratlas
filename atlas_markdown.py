"""Small, dependency-free renderer for the atlas's Markdown reference format.

Supports headings, paragraphs, hard breaks, inline markup, links, lists and
pipe tables. Raw HTML is escaped rather than executed.
"""
from html import escape
import re
import unicodedata
from urllib.parse import urlsplit


def slug(value):
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "section"


INLINE = re.compile(r"(`[^`\n]+`|\[[^\]\n]+\]\([^)\n]+\)|\*\*[^*\n]+\*\*|__[^_\n]+__|\*[^*\n]+\*|(?<!\w)_[^_\n]+_(?!\w)|~~[^~\n]+~~)")


def inline(text):
    chunks = []
    end = 0
    for match in INLINE.finditer(text):
        chunks.append(escape(text[end:match.start()]))
        token = match.group()
        if token.startswith("`"):
            chunks.append(f"<code>{escape(token[1:-1])}</code>")
        elif token.startswith("["):
            label, url = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", token).groups()
            if urlsplit(url).scheme not in ("", "http", "https", "mailto"):
                chunks.append(escape(label))
            else:
                url = re.sub(r"\.md(?=#|$)", ".html", url)
                chunks.append(f'<a href="{escape(url, quote=True)}">{inline(label)}</a>')
        elif token.startswith(("**", "__")):
            chunks.append(f"<strong>{inline(token[2:-2])}</strong>")
        elif token.startswith("~~"):
            chunks.append(f"<s>{inline(token[2:-2])}</s>")
        else:
            chunks.append(f"<em>{inline(token[1:-1])}</em>")
        end = match.end()
    chunks.append(escape(text[end:]))
    return "".join(chunks)


def cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def table_start(lines, i):
    return (i+1 < len(lines) and "|" in lines[i] and "|" in lines[i+1]
            and all(re.fullmatch(r":?-{3,}:?", c) for c in cells(lines[i+1])))


def render(text):
    lines = text.splitlines()
    out, headings, used = [], [], set()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        heading = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading:
            level = min(6, len(heading[1])+ 1)
            title = heading[2].strip()
            base = slug(title)
            anchor = base
            n = 2
            while anchor in used:
                anchor = f"{base}-{n}"
                n += 1
            used.add(anchor)
            headings.append((level, title, anchor))
            out.append(f'<h{level} id="{anchor}">{inline(title)}</h{level}>')
            i += 1
            continue
        if re.fullmatch(r"\s*(?:-{3,}|\*{3,}|_{3,})\s*", line):
            out.append("<hr>")
            i += 1
            continue
        if table_start(lines, i):
            header = cells(line)
            out.append('<div class="table-scroll"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in header) + "</tr></thead><tbody>")
            i += 2
            while i < len(lines) and lines[i].strip() and "|" in lines[i]:
                row = cells(lines[i])
                out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>")
                i += 1
            out.append("</tbody></table></div>")
            continue
        list_item = re.match(r"^\s*([-+*]|\d+\.)\s+(.+)$", line)
        if list_item:
            tag = "ol" if list_item[1][0].isdigit() else "ul"
            out.append(f"<{tag}>")
            while i < len(lines):
                item = re.match(r"^\s*([-+*]|\d+\.)\s+(.+)$", lines[i])
                if not item or (item[1][0].isdigit()) != (tag == "ol"):
                    break
                out.append(f"<li>{inline(item[2])}</li>")
                i += 1
            out.append(f"</{tag}>")
            continue
        paragraph = []
        while i < len(lines) and lines[i].strip():
            if paragraph and (re.match(r"^(#{1,6})\s+|^\s*([-+*]|\d+\.)\s+", lines[i]) or table_start(lines, i) or re.fullmatch(r"\s*(?:-{3,}|\*{3,}|_{3,})\s*", lines[i])):
                break
            paragraph.append(lines[i])
            i += 1
        parts = []
        for j, part in enumerate(paragraph):
            parts.append(inline(part.rstrip()))
            if j < len(paragraph)-1:
                parts.append("<br>" if part.endswith("  ") else " ")
        out.append("<p>" + "".join(parts) + "</p>")
    return "\n".join(out), headings
