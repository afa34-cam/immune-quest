#!/usr/bin/env python3
"""Turn a filled-in translation spreadsheet into locales/<code>.js.

    python3 tools/import-translation.py "<sheet>.xlsx" nl

Reads the "Game text" tab (made by tools/export-translation.py):
  - The Translation of each row goes to every ID in its ID cell.
  - Marks become the game's HTML: **bold**, ↵ line break, ¶ paragraph,
    [link text] (tools/locales.py, from_sheet). A row with HTML tags in it
    is skipped, so translators can't break the page.
  - Card names and other short labels the sheet translates are made bold
    in sentences where the English has them bold, unless the translator
    has added ** marks themselves.
  - Rows left empty or skipped fall back to English in the game.
Then fix the wording in the spreadsheet and run this again: locales/<code>.js
is generated, not edited by hand. Needs only the Python standard library.
"""
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from locales import ROOT, from_sheet, read_locale

NS = {
    'm': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'pr': 'http://schemas.openxmlformats.org/package/2006/relationships',
}
SHEET = 'Game text'


# ── Reading the .xlsx (it's a zip of XML files) ──────────────────────
def col_index(ref):
    n = 0
    for ch in re.match(r'[A-Z]+', ref).group():
        n = n * 26 + ord(ch) - 64
    return n - 1


def read_rows(path, sheet_name):
    z = zipfile.ZipFile(path)
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS):
            shared.append(''.join(t.text or '' for t in si.iter(f'{{{NS["m"]}}}t')))
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    targets = {r.get('Id'): r.get('Target') for r in rels.findall('pr:Relationship', NS)}
    sheet = next(s for s in wb.find('m:sheets', NS) if s.get('name') == sheet_name)
    target = targets[sheet.get(f'{{{NS["r"]}}}id')].lstrip('/')
    if not target.startswith('xl/'):
        target = 'xl/' + target
    rows = []
    for row in ET.fromstring(z.read(target)).iter(f'{{{NS["m"]}}}row'):
        cells = {}
        for c in row.findall('m:c', NS):
            kind, v = c.get('t'), c.find('m:v', NS)
            if kind == 's' and v is not None:
                val = shared[int(v.text)]
            elif kind == 'inlineStr':
                val = ''.join(t.text or '' for t in c.iter(f'{{{NS["m"]}}}t'))
            else:
                val = v.text if v is not None else None
            cells[col_index(c.get('r'))] = val
        rows.append([cells.get(i) for i in range(max(cells, default=-1) + 1)])
    return rows


def column(header, name):
    return next(i for i, h in enumerate(header) if h and h.startswith(name))


# ── Bold card names automatically ────────────────────────────────────
def bare(text):
    """'Antibody Escape: {organ}' -> 'Antibody Escape'."""
    return re.sub(r'\s*\(?\{\w+\}\)?\s*', ' ', text).strip(' :')


def known_terms(data, en):
    """{english term (lower case): translation} from the sheet's short rows
    (card names and other labels). Names with {organ} or {colour} are
    also added filled in ("Antibody Escape: Lung"), and "+1"/"-1" names
    also without the number ("Replication Boost")."""
    translated = {i: t for ids, _, t in data for i in ids if t}
    fills = {f'{{{kind}}}': [(en[f'{kind}.{x}'], translated.get(f'{kind}.{x}')) for x in names]
             for kind, names in (('organ', ('lung', 'liver', 'intestine')), ('colour', ('blue', 'orange', 'red')))}
    terms = {}

    def add(english, translation):
        terms.setdefault(english.strip(' :').lower(), translation.strip(' :'))

    for _, english, translation in data:
        if not translation or len(english) > 40 or '**' in english or english.endswith('.'):
            continue
        add(bare(english), bare(translation))
        number = re.search(r'\s[+-]\d$', english)
        if number and translation.endswith(number.group().strip()):
            add(english[:number.start()], translation[:-len(number.group().strip())])
        for mark, words in fills.items():
            if mark in english and mark in translation:
                for en_word, tr_word in words:
                    if tr_word:
                        add(english.replace(mark, en_word), translation.replace(mark, tr_word))
    return terms


def add_bold(translation, english_html, terms):
    """Bold the translated terms that are bold in the English. Returns
    (text, English terms it couldn't find)."""
    missing = []
    for term in re.findall(r'<b>(.*?)</b>', english_html):
        found = terms.get(term.strip(' .!:').lower())
        hit = found and re.search(re.escape(found), translation, re.I)
        if hit:
            translation = f'{translation[:hit.start()]}**{hit.group()}**{translation[hit.end():]}'
        else:
            missing.append(term)
    return translation, missing


def english_for(en, rid):
    m = re.match(r'^(\S+) \[(\w+)\]$', rid)
    value = en.get(m.group(1) if m else rid)
    if isinstance(value, dict):
        return value.get(m.group(2)) if m else None
    return value


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    path, code = sys.argv[1], sys.argv[2]
    en = read_locale('en')
    rows = read_rows(path, SHEET)
    header = rows[0]
    id_col, en_col, tr_col = column(header, 'ID'), column(header, 'English'), column(header, 'Translation')
    cell = lambda row, i: (row[i] if i < len(row) else None) or ''
    # One row: (its IDs, one per line in the ID cell; English; translation).
    data = [([i.strip() for i in cell(r, id_col).splitlines() if i.strip()], cell(r, en_col), cell(r, tr_col))
            for r in rows[1:] if cell(r, id_col)]
    terms = known_terms(data, en)

    strings, untranslated, problems, no_bold = {}, [], [], []
    for ids, _, translation in data:
        for rid in ids:
            english = english_for(en, rid)
            if english is None:
                problems.append(f'{rid}: not in locales/en.js (left out)')
                continue
            if not translation.strip():
                untranslated.append(rid)
                continue
            text = translation
            if '<b>' in english and '**' not in text:
                text, missing = add_bold(text, english, terms)
                no_bold += [f'{rid}: {m}' for m in missing]
            value, problem = from_sheet(text.strip(), english)
            if problem:
                problems.append(f'{rid}: {problem}')
            if value is None:
                continue
            if english.endswith(' '):
                value += ' '
            m = re.match(r'^(\S+) \[(\w+)\]$', rid)
            if m:
                strings.setdefault(m.group(1), {})[m.group(2)] = value
            else:
                strings[rid] = value

    out = [
        '// ═══════════════════════════════════════════════════════════════════',
        f'//  IMMUNE QUEST — {code} text. GENERATED by tools/import-translation.py',
        f'//  from {Path(path).name}: edit the spreadsheet, not this file.',
        '//  Keys left out fall back to English (locales/en.js).',
        '// ═══════════════════════════════════════════════════════════════════',
        '',
        f'IQ_STRINGS.{code} = {{',
    ]
    for key in en:  # same order as the English file
        if key in strings:
            out.append(f'  {json.dumps(key, ensure_ascii=False)}: {json.dumps(strings[key], ensure_ascii=False)},')
    out.append('};')
    dest = ROOT / 'locales' / f'{code}.js'
    dest.write_text('\n'.join(out) + '\n', encoding='utf-8')

    print(f'Wrote {dest.relative_to(ROOT)}: {len(strings)} texts.')
    for title, items in [('Not translated yet (English shown)', untranslated),
                         ('Check these rows', problems),
                         ('Bold English words not found in the translation (add ** yourself if needed)', no_bold)]:
        if items:
            print(f'\n{title}:')
            for item in items:
                print('  ', item)


if __name__ == '__main__':
    main()
