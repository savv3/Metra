"""Minutes uploaded as a file, for example written in Word before or during
the meeting, instead of (or as well as) the minutes written item by item.

The file is kept as it was uploaded, and its text is read out where the
format allows it, so the minutes can be read on the meeting's page, in the
minutes PDF and by the checkers without opening the file. Nothing is run or
converted: only the text is taken out.
"""

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from django.core.exceptions import ValidationError
from django.template.defaultfilters import filesizeformat
from django.utils.translation import gettext as _

# What may be uploaded, by extension, and the type the file is served with.
TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".doc": "application/msword",
    ".odt": "application/vnd.oasis.opendocument.text",
    ".rtf": "application/rtf",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
}
ACCEPT = ",".join(TYPES)
MAX_BYTES = 25 * 1024 * 1024
# The most text read out of a file, and the most read from inside a .docx or
# .odt (which are zip files), so a crafted file cannot fill the memory.
MAX_TEXT = 500_000
MAX_XML_BYTES = 50 * 1024 * 1024
# Opened in the browser; the other kinds are downloaded.
INLINE = {".pdf", ".txt"}


def extension(name):
    return Path(name).suffix.lower()


def content_type(name):
    return TYPES.get(extension(name), "application/octet-stream")


def validate(upload):
    if extension(upload.name) not in TYPES:
        raise ValidationError(
            _("%(name)s: this kind of file cannot be uploaded. Use %(types)s.")
            % {"name": upload.name, "types": ", ".join(TYPES)}
        )
    if upload.size > MAX_BYTES:
        raise ValidationError(
            _("%(name)s is larger than %(limit)s.")
            % {"name": upload.name, "limit": filesizeformat(MAX_BYTES)}
        )


def extract_text(upload):
    """The text of the file, or "" when the format gives none (PDF, old Word
    files) or the file cannot be read."""
    reader = READERS.get(extension(upload.name))
    if reader is None:
        return ""
    upload.seek(0)
    try:
        text = reader(upload)
    except (zipfile.BadZipFile, ElementTree.ParseError, KeyError, ValueError, OSError):
        text = ""
    finally:
        upload.seek(0)
    return _tidy(text)[:MAX_TEXT]


def _tidy(text):
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    # At most one empty line in a row.
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _decode(data):
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    for encoding in ("utf-8", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("latin-1")


def _plain(upload):
    return _decode(upload.read(MAX_TEXT * 4))


def _zip_xml(upload, member):
    with zipfile.ZipFile(upload) as archive:
        info = archive.getinfo(member)
        if info.file_size > MAX_XML_BYTES:
            raise ValueError("too large")
        with archive.open(info) as xml:
            return ElementTree.parse(xml).getroot()


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _docx(upload):
    """Paragraphs (and table cells) of a Word document, one per line."""
    body = _zip_xml(upload, "word/document.xml")
    lines = []
    for paragraph in body.iter(f"{W}p"):
        parts = []
        for node in paragraph.iter():
            if node.tag == f"{W}t" and node.text:
                parts.append(node.text)
            elif node.tag == f"{W}tab":
                parts.append("\t")
            elif node.tag in (f"{W}br", f"{W}cr"):
                parts.append("\n")
        lines.append("".join(parts))
    return "\n".join(lines)


TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"


def _odt_text(node):
    parts = [node.text or ""]
    for child in node:
        if child.tag == f"{TEXT}tab":
            parts.append("\t")
        elif child.tag == f"{TEXT}line-break":
            parts.append("\n")
        elif child.tag == f"{TEXT}s":
            # A crafted count must not fill the memory.
            parts.append(" " * min(int(child.get(f"{TEXT}c", "1")), 100))
        else:
            parts.append(_odt_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def _odt(upload):
    """Headings and paragraphs of an OpenDocument text, one per line."""
    content = _zip_xml(upload, "content.xml")
    return "\n".join(
        _odt_text(node) for node in content.iter() if node.tag in (f"{TEXT}p", f"{TEXT}h")
    )


# Groups whose text is not part of the document (fonts, styles, pictures).
_RTF_SKIP = {"fonttbl", "colortbl", "stylesheet", "info", "pict", "header", "footer", "*"}
_RTF_TOKEN = re.compile(
    rb"\\([a-z]+)(-?\d+)? ?|\\'([0-9a-f]{2})|\\(.)|([{}])|[\r\n]+|(.)", re.I | re.S
)


def _rtf(upload):
    """The text of an RTF file, without its formatting."""
    data = upload.read(MAX_XML_BYTES)
    out = []
    stack, skip, fallback = [], False, 0
    for word, arg, hexcode, symbol, brace, char in _RTF_TOKEN.findall(data):
        if brace == b"{":
            stack.append(skip)
        elif brace == b"}":
            skip = stack.pop() if stack else False
        elif skip:
            continue
        elif fallback and (hexcode or char):
            # The plain stand-in written after a \u character.
            fallback -= 1
        elif word:
            name = word.decode().lower()
            fallback = 0
            if name in _RTF_SKIP:
                skip = True
            elif name in ("par", "line"):
                out.append("\n")
            elif name == "tab":
                out.append("\t")
            elif name == "u" and arg:
                out.append(chr(int(arg) % 65536))
                fallback = 1
        elif hexcode:
            out.append(bytes([int(hexcode, 16)]).decode("cp1252", errors="replace"))
        elif symbol == b"*":
            skip = True
        elif symbol:
            out.append(symbol.decode("latin-1"))
        elif char:
            out.append(char.decode("cp1252", errors="replace"))
    return "".join(out)


READERS = {".txt": _plain, ".md": _plain, ".docx": _docx, ".odt": _odt, ".rtf": _rtf}
