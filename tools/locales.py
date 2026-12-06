"""Read the game's text files (locales/<code>.js) from Python, and turn
game text into the simpler text translators see in the spreadsheet (and
back). Shared by the translation and card tools; standard library only.

    from locales import read_locale, read_sections
    en = read_locale('en')   # {'menu.about': 'About', 'common.turns': {'one': ..., 'other': ...}, ...}
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCALES = ROOT / 'locales'

# One entry per line:  'key': 'value',   or   "key": {"one": "…", "other": "…"},
_ENTRY = re.compile(r'''^\s*(['"])(?P<key>[^'"]+)\1\s*:\s*(?P<value>.+?),?\s*$''')
_QUOTED = r'''(?:'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")'''
_PLURAL_FORM = re.compile(r'''["']?(\w+)["']?\s*:\s*(''' + _QUOTED + ')')
_SECTION = re.compile(r'^\s*// ── (?P<title>.+?)\s*─*\s*$')


def _parse_value(text):
    if text.startswith('{'):
        return {form: ast.literal_eval(q) for form, q in _PLURAL_FORM.findall(text)}
    return ast.literal_eval(text)


def read_locale(code):
    """All strings of one language, in file order."""
    strings = {}
    for line in (LOCALES / f'{code}.js').read_text(encoding='utf-8').splitlines():
        m = _ENTRY.match(line)
        if m:
            strings[m.group('key')] = _parse_value(m.group('value'))
    return strings


def read_sections(code='en'):
    """{key: section title}, from the "// ── Section" comments in the file."""
    sections, current = {}, ''
    for line in (LOCALES / f'{code}.js').read_text(encoding='utf-8').splitlines():
        s = _SECTION.match(line)
        if s:
            current = s.group('title')
            continue
        m = _ENTRY.match(line)
        if m:
            sections[m.group('key')] = current
    return sections


def available_languages():
    return sorted(p.stem for p in LOCALES.glob('*.js'))


# ── Text as translators see it ───────────────────────────────────────
# The game's text has a few HTML tags. The spreadsheet shows simple marks
# instead, so translators never type (or break) HTML:
#     **bold**    ↵ line break    ¶ new paragraph    [link text]
PLACEHOLDER = re.compile(r'\{\w+\}')
_LINK = re.compile(r'<a [^>]*>(.*?)</a>')


def to_sheet(text):
    """Game text -> sheet text."""
    text = re.sub(r'</?b>', '**', text)
    text = text.replace('<br>', '↵').replace('\n\n', ' ¶ ')
    text = _LINK.sub(r'[\1]', text)
    return text.replace('&amp;', '&')


def from_sheet(text, english):
    """Sheet text -> game text, using the English (game text) for the
    link addresses. Returns (text, problems); text is None when the row
    can't be used, so the game shows English there."""
    if re.search(r'<\s*/?\s*[a-zA-Z]', text):
        return None, 'has HTML tags: use ** for bold, ↵ for a line break'
    if text.count('**') % 2:
        return None, 'a ** is missing (bold needs one before and one after)'
    text = re.sub(r'\s*¶\s*', '\n\n', text)
    text = re.sub(r'\s*↵\s*', '<br>', text)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    links = re.findall(r'<a [^>]*>', english)
    if links:
        found = re.findall(r'\[([^\]]+)\]', text)
        if len(found) != len(links):
            return None, f'needs {len(links)} [link text] part(s), like the English'
        for opening in links:
            text = re.sub(r'\[([^\]]+)\]', lambda m: f'{opening}{m.group(1)}</a>', text, count=1)
    problems = []
    if set(PLACEHOLDER.findall(text)) != set(PLACEHOLDER.findall(english)):
        problems.append('the {placeholders} differ from the English')
    return text, '; '.join(problems)
