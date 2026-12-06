#!/usr/bin/env python3
"""Make the translation spreadsheet from the game's English text.

    python3 tools/export-translation.py                 # blank template
    python3 tools/export-translation.py nl "<file>.xlsx"  # filled in from locales/nl.js

The blank template is docs/translators/Immune Quest Text (English).xlsx.
Run it again whenever locales/en.js changes. With a language code, the
Translation column is filled in from that language's file, so the sheet
can be edited and read back with tools/import-translation.py.

What it does for translators:
  - HTML tags become simple marks: **bold**, ↵ line break, ¶ paragraph,
    [link text] (tools/locales.py, to_sheet).
  - Text that appears in several places is one row, translated once; the
    ID cell lists every place it goes.
  - Card names are bolded in sentences automatically on import, so
    translators only add ** for other words.
  - Picture text isn't in the sheet: the cards are redrawn from the card
    names (tools/make-card-text.py).

Needs openpyxl (python3 -m pip install openpyxl).
"""
import math
import re
import sys
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from locales import PLACEHOLDER, ROOT, read_locale, read_sections, to_sheet

TEMPLATE = ROOT / 'docs' / 'translators' / 'Immune Quest Text (English).xlsx'
STATUSES = ['Translated', 'Reviewed', 'Science checked', 'Question']
NAMES = ('Immune Quest', 'Stealth Mission', 'The Infection Game', 'Spike')

# What the game puts in each {placeholder}.
PLACEHOLDERS = {
    'organ': 'an organ name ("Organs and colours" rows)', 'organs': 'a list of organ names',
    'colour': 'a colour name ("Organs and colours" rows)',
    'n': 'a number', 'turns': 'a number of turns, e.g. "2 turns"', 'speed': 'a number',
    'card': 'a card name', 'cards': 'a list of card names', 'name': 'a name',
    'col': 'a column number', 'row': 'a row number', 'state': 'a cell state, e.g. "Healthy"',
    'first': 'the first item of a list', 'last': 'the last item of a list',
    'date': 'a date', 'time': 'a time', 'version': 'the version number', 'icon': 'a small picture',
}


def is_label(english):
    """Short text on a button, tab or small card (not a sentence)."""
    return len(english) <= 30 and not re.search(r'[.!?]\s*$', english) and '\n' not in english


def notes_for(key, english):
    notes = []
    for name in dict.fromkeys(PLACEHOLDER.findall(english)):
        notes.append(f'{name} = {PLACEHOLDERS.get(name[1:-1], "filled in by the game")}.')
    if key.startswith('bio.') or '.bio' in key:
        notes.append('Science text: have it checked.')
    if key.startswith(('organ.', 'colour.')):
        notes.append('Middle of a sentence.' if key.endswith('.mid') else 'Start of a sentence or a label.')
    if key.endswith('[one]'):
        notes.append('Used when the number is 1.')
    elif key.endswith('[other]'):
        notes.append('Used for every other number.')
    if any(name in english for name in NAMES):
        notes.append('Has a name: see "Names" in the guide.')
    return ' '.join(notes)


def rows_from(en, sections, translation):
    """One row per distinct English text: [english, translation, ids, where]."""
    rows, by_text = [], {}
    for key, value in en.items():
        if '<span>' in str(value):  # logos: names stay in English
            continue
        forms = value.items() if isinstance(value, dict) else [(None, value)]
        for form, english in forms:
            rid = f'{key} [{form}]' if form else key
            tr = translation.get(key)
            tr = tr.get(form) if isinstance(tr, dict) else tr
            sheet_en, sheet_tr = to_sheet(english), to_sheet(tr) if tr else None
            row = by_text.get(sheet_en)
            # Same English again: share the row. Keep separate rows when it
            # was translated differently before, and for the plural forms
            # of one text (other languages may need different words there).
            same_key = row and any(i.split(' [')[0] == key for i in row['ids'])
            if row and not same_key and (row['tr'] == sheet_tr or not sheet_tr or not row['tr']):
                row['ids'].append(rid)
                row['tr'] = row['tr'] or sheet_tr
                if sections[key] not in row['where']:
                    row['where'].append(sections[key])
                continue
            row = {'en': sheet_en, 'tr': sheet_tr, 'ids': [rid], 'where': [sections[key]]}
            by_text.setdefault(sheet_en, row)
            rows.append(row)
    return rows


def write_start_tab(ws, language, n_rows):
    lines = [
        ('Immune Quest: translation sheet', 'title'),
        (f'Language: {language or "______________________"}     Translator(s): ______________________     Reviewer: ______________________', None),
        ('', None),
        ('How to translate', 'head'),
        ('1. Read the Translators’ Guide (docs/translators/translators-guide.md).', None),
        ('2. On the "Game text" tab, type your translation in the yellow column. Leave the other columns as they are.', None),
        ('3. Set the Status as you go: Translated, Reviewed, Science checked. Use Question, and write it in Comments, if you’re stuck.', None),
        ('4. Rows with a Max length sit on buttons and small cards: keep within it.', None),
        ('5. Send the file back to the project lead.', None),
        ('', None),
        ('Marks in the text: keep them, around or next to your matching words', 'head'),
        ('{organ}, {n} …   The game fills in a word or number. Keep it exactly, braces too; you may move it. Notes say what it is.', None),
        ('**words**   Bold. Card names are made bold automatically, so you only need ** for other words.', None),
        ('↵   A line break.        ¶   A new paragraph.        [words]   A link: keep the brackets around the link text.', None),
        ('', None),
        ('Good to know', 'head'),
        ('• Text used in several places is one row: translate it once. If one place needs different words, say so in Comments.', None),
        ('• Card pictures are redrawn from your card names, so there is no separate list of picture text.', None),
        ('• Not in this sheet: The Infection Game (its text is inside the Unity game) and Germ Hide & Seek (a separate website).', None),
        ('', None),
        (f'Made from locales/en.js on {date.today():%-d %B %Y}: {n_rows} rows.', 'small'),
    ]
    styles = {'title': Font(bold=True, size=16), 'head': Font(bold=True, size=12), 'small': Font(italic=True, color='777777')}
    for i, (text, style) in enumerate(lines, 1):
        cell = ws.cell(i, 1, text)
        cell.alignment = Alignment(wrap_text=True, vertical='top')
        if style:
            cell.font = styles[style]
    ws.column_dimensions['A'].width = 130


def write_text_tab(ws, rows):
    headers = ['Where it appears', 'English', 'Translation', 'Max length', 'Notes', 'Status', 'Comments', 'ID (don’t change)']
    widths = [24, 55, 55, 11, 34, 15, 30, 30]
    yellow = PatternFill('solid', fgColor='FFF7CC')
    grey = Font(color='888888', size=9)
    for col, (title, width) in enumerate(zip(headers, widths), 1):
        cell = ws.cell(1, col, title)
        cell.font = Font(bold=True)
        ws.column_dimensions[cell.column_letter].width = width
    top = Alignment(wrap_text=True, vertical='top')
    for r, row in enumerate(rows, 2):
        english = row['en']
        limit = max(len(english) + 4, math.ceil(len(english) * 1.3)) if is_label(english) else None
        values = [', '.join(row['where']), english, row['tr'], limit,
                  notes_for(row['ids'][0], english), None, None, '\n'.join(row['ids'])]
        for col, value in enumerate(values, 1):
            cell = ws.cell(r, col, value)
            cell.alignment = top
        ws.cell(r, 3).fill = yellow
        ws.cell(r, 8).font = grey
    status = DataValidation(type='list', formula1='"' + ','.join(STATUSES) + '"', allow_blank=True)
    ws.add_data_validation(status)
    status.add(f'F2:F{len(rows) + 1}')
    ws.freeze_panes = 'C2'
    ws.auto_filter.ref = f'A1:H{len(rows) + 1}'


def main():
    code = sys.argv[1] if len(sys.argv) > 1 else None
    out = sys.argv[2] if len(sys.argv) > 2 else (
        ROOT / 'docs' / 'translators' / f'immune-quest-text-{code}.xlsx' if code else TEMPLATE)
    en = read_locale('en')
    rows = rows_from(en, read_sections('en'), read_locale(code) if code else {})
    wb = Workbook()
    write_start_tab(wb.active, code, len(rows))
    wb.active.title = 'Start here'
    write_text_tab(wb.create_sheet('Game text'), rows)
    wb.save(out)
    print(f'Wrote {out}: {len(rows)} rows for {sum(len(r["ids"]) for r in rows)} texts.')


if __name__ == '__main__':
    main()
