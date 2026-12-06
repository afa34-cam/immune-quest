#!/usr/bin/env python3
"""Draw the card names onto the blank card art, once per language.

    python3 tools/make-card-text.py ["<folder of blank cards>"]

Reads "Immune - SMALL_<name>.png" from the blank-card folder (by default
games/stealth/assets/cards - no text/, kept in the project so new
languages can be drawn any time) and writes
games/stealth/assets/cards/<lang>/<card id>.png for every language in
locales/. The words come from the card names in locales/<lang>.js, so a
card's name is translated once and the picture always matches it.

After adding a language, run this and add its code to CARD_ART_LANGUAGES
in games/stealth/game-ui.js. After any run, raise CARD_ART_VERSION there
too, so browsers fetch the new pictures.

Font: tools/fonts/Oxanium.ttf, semibold (SIL Open Font Licence), a
smooth stand-in for the original Arcade Rounded. Needs Pillow
(python3 -m pip install pillow).
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from locales import ROOT, available_languages, read_locale

FONT = str(ROOT / 'tools' / 'fonts' / 'Oxanium.ttf')
WEIGHT = 600
OUT = ROOT / 'games' / 'stealth' / 'assets' / 'cards'
BLANKS = OUT.parent / 'cards - no text'

CARD_W, CARD_H = 302, 400  # blank card size in pixels
# Space kept clear between the text and the card's edge, and between the
# text and the art (pixels).
EDGE = 26
ART_GAP = 14

WHITE, BLUE, CYAN, RED, GREEN = '#f5f5f9', '#79d0e7', '#5bcae8', '#ef4e6e', '#73bf43'
ORGAN_COLOUR = {'intestine': '#ca9859', 'liver': '#10854a', 'lung': '#ed4799'}

# Blank file name -> card id in the game, where they differ.
RENAME = {'treg-trait': 'activate-tregs',
          **{f'cytokine-neutralisation-{c}': f'cytokine-neutralise-{c}' for c in ('blue', 'orange', 'red')}}
# Blank cards the game doesn't use (yet).
UNUSED = {'antiviral-resistance', 'treg-intestine', 'treg-liver', 'treg-lung'}

# Where long one-word names may break over two lines (the break gets a
# hyphen). Add words here when a new language has long compounds.
BREAKS = {'Cytokineneutralisatie': 'Cytokine-neutralisatie',
          'Replicatieverlies': 'Replicatie-verlies',
          'Replicatieboost': 'Replicatie-boost',
          'Eiwitvaccin': 'Eiwit-vaccin'}
KEEP_CASE = {'mRNA'}  # words not put in capitals


# ── Wording ──────────────────────────────────────────────────────────
def caps(text):
    return ' '.join(w if w in KEEP_CASE else w.upper() for w in text.split(' '))


def bare_name(name):
    """Card name without the organ/colour the game fills in."""
    return re.sub(r'\s*\(?\{\w+\}\)?\s*', ' ', name).strip(' :')


def _with_break(word):
    """The word with its hyphen from BREAKS, keeping its capitals."""
    for plain, broken in BREAKS.items():
        if word.lower() == plain.lower():
            cut = broken.index('-')
            return word[:cut] + '-' + word[cut:]
    return word


def two_lines(text):
    """Split a name over two lines, as evenly as possible, at a space or
    after a hyphen."""
    text = ' '.join(_with_break(w) for w in text.split(' '))
    best = None
    for i, ch in enumerate(text):
        if ch in ' -':
            first, second = text[:i + 1].rstrip(), text[i + 1:].lstrip()
            score = (max(len(first), len(second)), ch == '-')
            if best is None or score < best[0]:
                best = (score, [first, second])
    return best[1] if best else [text]


# ── Layout of each card ──────────────────────────────────────────────
def L(text, colour=WHITE, style='tall', max_h=None, align='center'):
    """One line. text may be a list of (text, colour) parts.
    style 'tall' = narrow letters stretched upwards, 'wide' = spaced out."""
    parts = text if isinstance(text, list) else [(text, colour)]
    return dict(parts=parts, style=style, max_h=max_h, align=align)


def lines(texts, colours, styles, max_hs=(None, None)):
    return [L(t, c, s, h) for t, c, s, h in zip(texts, colours, styles, max_hs)]


def layout(name, S):
    """[(box, [lines])] for one card in one language. Boxes (x0, y0, x1, y1)
    are kept clear of each blank card's art."""
    # Each layout gives where the art starts (top) or ends (bottom); the
    # text box keeps EDGE from the card's edges and ART_GAP from the art.
    top = lambda art_y: (EDGE, EDGE, CARD_W - EDGE, art_y - ART_GAP)
    bottom = lambda art_y: (EDGE, art_y + ART_GAP, CARD_W - EDGE, CARD_H - EDGE)
    card = lambda key: caps(bare_name(S[f'card.{key}.name']))
    organ_id = name.rsplit('-', 1)[-1]
    organ = caps(S.get(f'organ.{organ_id}', ''))
    colour = ORGAN_COLOUR.get(organ_id)

    if name.startswith('antibody-escape-'):
        return [(top(128), lines(two_lines(card('antibodyEscape')), [colour] * 2, ['wide', 'tall'])),
                (bottom(334), [L(organ, WHITE, 'wide', 52)])]
    if name.startswith('immune-antibody-'):
        return [(top(86), [L(card('antibody'), WHITE, 'tall', 76)]),
                (bottom(316), [L(organ, colour, 'wide', 52)])]
    if name.startswith('immune-tcell-'):
        return [(top(112), [L(card('tCell'), WHITE, 'wide'), L(organ, colour, 'wide')])]
    if name.startswith('mhc1-downreg-'):
        return [(top(112), lines(two_lines(card('tCellEvasion')), [WHITE, colour], ['wide'] * 2)),
                (bottom(334), [L(organ, WHITE, 'wide', 52)])]
    if name == 'mhc1-downreg':
        return [(top(118), lines(two_lines(card('tCellEvasionAny')), [BLUE, RED], ['wide'] * 2))]
    if name.startswith('cytokine-neutralisation-'):
        return [(top(142), lines(two_lines(card('cytokineNeutralise')), [WHITE] * 2, ['tall', 'wide'], (72, 40)))]
    if name.startswith('immune-cytokine-'):
        return [(top(96), [L(card('cytokine'), WHITE, 'tall', 80)])]
    if name == 'immune-nkcell':
        return [(top(160), [L(card('nkCell'), WHITE, 'tall', 130)])]
    if name == 'immune-sensing':
        return [(top(136), lines(two_lines(card('sensing')), [WHITE] * 2, ['tall', 'wide'], (80, 40)))]
    if name == 'immune-antiviral':
        return [(top(118), [L(card('antiviral'), RED, 'tall', 80)])]
    if name == 'antigenic-drift':
        first, second = two_lines(card('antigenicDrift'))
        return [((EDGE, EDGE, 270, 100 - ART_GAP), [L(first, CYAN, 'tall', 70, 'left')]),
                ((150, 316 + ART_GAP, CARD_W - EDGE, CARD_H - EDGE), [L(second, RED, 'tall', 70, 'right')])]
    if name in ('infect-horizontal', 'infect-vertical'):
        key = 'horizontalSpread' if name == 'infect-horizontal' else 'verticalSpread'
        return [(top(142), lines(two_lines(card(key)), [WHITE] * 2, ['tall'] * 2, (66, 66)))]
    if name.endswith('-tropism'):
        organ_id = name.split('-')[0]
        organ, colour = caps(S[f'organ.{organ_id}']), ORGAN_COLOUR[organ_id]
        art = {'intestine': (91, 286), 'liver': (112, 288), 'lung': (100, 294)}[organ_id]
        title, place = [L(card('tropism'), WHITE, 'tall', 80)], [L(organ, colour, 'wide', 70)]
        if S['card.tropism.name'].startswith('{organ}'):  # "Lung Tropism": organ on top
            title, place = place, title
        return [(top(art[0] - 6), title), (bottom(art[1] + 10), place)]
    if name == 'latency':
        return [(top(110), [L(card('latency'), WHITE, 'tall', 90)])]
    if name in ('replication-loss', 'spread-speed-plus'):
        loss = name == 'replication-loss'
        first, second = two_lines(card('replicationLoss' if loss else 'replicationBoost'))
        return [(top(62 if loss else 66), [L(first, WHITE, 'wide')]),
                (bottom(312 if loss else 328), [L(second, BLUE if loss else GREEN, 'wide', 52)])]
    if name == 'vaccine-mrna':
        first, _, rest = card('mrnaVaccine').partition(' ')
        return [(top(100), [L([(first + ' ', RED), (rest, WHITE)], max_h=72)])]
    if name == 'vaccine-protein':
        return [(top(136), lines(two_lines(card('proteinVaccine')), [BLUE, WHITE], ['tall', 'wide'], (62, 56)))]
    if name == 'treg-trait':
        return [(top(132), lines(two_lines(card('activateTregs')), [WHITE] * 2, ['tall'] * 2, (62, 62)))]
    raise KeyError(f'No layout for blank card "{name}"')


# ── Drawing ──────────────────────────────────────────────────────────
def render_line(line, size=160):
    """A line drawn large, cropped to its ink width and capital height."""
    font = ImageFont.truetype(FONT, size)
    font.set_variation_by_axes([WEIGHT])
    tracking = size * (0.14 if line['style'] == 'wide' else 0.04)
    cap_top, baseline = font.getbbox('H')[1], font.getbbox('H')[3]
    canvas = Image.new('RGBA', (size * 30, size * 2), (0, 0, 0, 0))
    pen = ImageDraw.Draw(canvas)
    x = 10
    for text, colour in line['parts']:
        for ch in text:
            pen.text((x, 0), ch, font=font, fill=colour)
            x += font.getlength(ch) + tracking
    ink = canvas.getbbox()
    return canvas.crop((ink[0], min(cap_top, ink[1]), ink[2], max(baseline, ink[3])))


def draw(card, boxes, gap=6):
    for (x0, y0, x1, y1), box_lines in boxes:
        width, height = x1 - x0, y1 - y0
        weights = [1.25 if l['style'] == 'tall' else 1.0 for l in box_lines]
        free = height - gap * (len(box_lines) - 1)
        placed = []
        for line, weight in zip(box_lines, weights):
            img = render_line(line)
            h = min(free * weight / sum(weights), line['max_h'] or height)
            stretch = 0.62 if line['style'] == 'tall' else 1.0
            w = img.width * (h / img.height) * stretch
            if w > width:
                if w * 0.72 > width:  # too long even squeezed: a smaller line
                    h = width / (img.width / img.height * stretch * 0.72)
                w = width
            placed.append((img.resize((max(1, round(w)), max(1, round(h))), Image.LANCZOS), line))
        y = y0 + (height - sum(img.height for img, _ in placed) - gap * (len(placed) - 1)) / 2
        for img, line in placed:
            x = {'left': x0, 'right': x1 - img.width}.get(line['align'], x0 + (width - img.width) / 2)
            card.alpha_composite(img, (round(x), round(y)))
            y += img.height + gap
    return card


def main():
    if len(sys.argv) > 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1]) if len(sys.argv) == 2 else BLANKS
    blanks = sorted(folder.glob('Immune - SMALL_*.png'))
    if not blanks:
        sys.exit(f'No "Immune - SMALL_*.png" blank cards in {folder}')
    english = read_locale('en')
    for lang in available_languages():
        strings = {**english, **read_locale(lang)}  # English where a name isn't translated
        (OUT / lang).mkdir(parents=True, exist_ok=True)
        for blank in blanks:
            name = blank.stem.replace('Immune - SMALL_', '')
            if name in UNUSED:
                continue
            card = draw(Image.open(blank).convert('RGBA'), layout(name, strings))
            card.save(OUT / lang / f'{RENAME.get(name, name)}.png', optimize=True)
        print(f'{lang}: {len(list((OUT / lang).glob("*.png")))} cards in {(OUT / lang).relative_to(ROOT)}')


if __name__ == '__main__':
    main()
