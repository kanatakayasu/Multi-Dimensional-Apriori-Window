"""Audit the compiled bilingual sources and the rendered official Word paper.

Requires the same Python environment as build_iccde_word.py. Render and visually
inspect the PDF first; this script supplements, rather than replaces, that review.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import zipfile

from docx import Document
from lxml import etree
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper/ICCDE2027'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pdf_record(path):
    with pymupdf.open(path) as pdf:
        return dict(pages=len(pdf), bytes=path.stat().st_size, pdf_sha256=digest(path))


def audit(visual_reviewed=False):
    result = {}
    for lang in ['eng', 'jpn']:
        folder = PAPER / lang / 'out'
        log = (folder / 'main.log').read_text(errors='replace')
        row = pdf_record(folder / 'main.pdf')
        row.update(undefined_references=bool(re.search(r'(?:Reference|Citation).*undefined|undefined references', log)),
                   missing_glyphs='Missing character:' in log,
                   overfull_boxes='Overfull ' in log,
                   final_latex_warnings=re.findall(r'.*Warning:.*', log))
        assert not any(row[k] for k in ['undefined_references', 'missing_glyphs', 'overfull_boxes']), row
        result[lang] = row
    abstract = (PAPER / 'eng/sec/00_abstract.tex').read_text().split(r'\end{abstract}')[0]
    result['english_abstract_whitespace_words'] = len(abstract.replace(r'\begin{abstract}', '').split())
    result['shared_tables'] = {p.name:digest(p) for p in sorted((PAPER/'tables').glob('*.tex'))}
    numbers = ['871,276', '163,900', '315', '3.69', '6.56', '59.6', '124.9', '1.26',
               '1.52', '14.858', '236.0', '1,580', '49,318', '98,636', '332,035',
               '337,456', '967,282', '850,357']
    for lang in ['eng', 'jpn']:
        source = (PAPER / lang / 'sec/05_experiments.tex').read_text()
        assert all(n in source for n in numbers)
    result['checked_numbers_in_both_experiment_sections'] = numbers

    path = PAPER / 'submission/iccde2027_full_paper.docx'
    pdf_path = path.with_suffix('.pdf')
    doc, official = Document(path), Document(PAPER / 'template/acm_template.docx')
    def styles(p):
        with zipfile.ZipFile(p) as z:
            return etree.tostring(etree.fromstring(z.read('word/styles.xml')), method='c14n')
    assert styles(path) == styles(PAPER/'template/acm_template.docx')
    geometry = ['page_width','page_height','top_margin','bottom_margin','left_margin','right_margin']
    assert all(getattr(doc.sections[0], k) == getattr(official.sections[0], k) for k in geometry)
    with pymupdf.open(pdf_path) as pdf:
        text = '\n'.join(page.get_text() for page in pdf)
        assert 9 <= len(pdf) <= 10
        assert all(tuple(page.rect) == (0, 0, 612, 792) for page in pdf)
        assert all(re.search(r'^\(' + str(i) + r'\)$', text, re.M) for i in range(1,5))
        assert not re.search(r'ICCDE(?:ABSTRACT|BODY|APPENDIX|ALG|FIGCAP|TABLECAP|LIST)|\ufffd', text)
        assert all(label in text for label in ['Figure 1.', 'Figure 2.', 'Table 1.', 'Table 2.', 'Table 3.', 'Table 4.'])
        references = text.split('References\n')[-1].split('REPRODUCIBILITY')[0]
        assert set(map(int, re.findall(r'^\[(\d+)\]', references, re.M))) == set(range(1,18))
        compact = re.sub(r'\s+', '', text)
        cells = 0
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    value = re.sub(r'\s+', '', cell.text)
                    if re.search(r'\d', value):
                        assert value in compact, value
                        cells += 1
        for marker in ['iccde-20261130-ex5-v1', 'iccde-20261130-poermh-check-v3', 'experiments/reports/']:
            assert marker in compact
        # Body text and equation numbers must remain inside the page. Figures
        # are separately inspected visually; numeric-cell checks catch clipping.
        for page in pdf:
            assert all(0 <= w[0] < w[2] <= page.rect.width + .5 and
                       0 <= w[1] < w[3] <= page.rect.height + .5 for w in page.get_text('words'))
    assert path.stat().st_size <= 4_000_000 and pdf_path.stat().st_size <= 4_000_000
    result['submission'] = pdf_record(pdf_path) | dict(
        docx_bytes=path.stat().st_size, docx_sha256=digest(path),
        renderer='LibreOffice 26.8.3 ARM, dedicated profile and explicit Fontconfig directories',
        microsoft_word_render_verified=False,
        visual_reviewed_pages=list(range(1,11)) if visual_reviewed else [],
        microsoft_word_attempt=(
            'Word 16.115.2 responded to version. The manuscript, official template, and Pandoc '
            'intermediate could not be confirmed open via AppleScript or LaunchServices; '
            'some opens timed out (-1712). A minimal DOCX probe did open. UI inspection '
            'was unavailable; no native Word PDF was generated. The resumed document-name '
            'query returned missing value. Native pagination remains unverified.'),
        template_styles_unchanged=True, template_page_geometry_unchanged=True,
        geometry_emu={k:getattr(doc.sections[0], k) for k in geometry},
        native_tables=len(doc.tables), numeric_cells_checked=cells,
        editable_math_objects=len(doc.element.body.xpath('.//m:oMath')),
        figures=len(doc.element.body.xpath('.//wp:docPr')), references=17,
        equation_numbers_checked=[1,2,3,4], unresolved_markers=False,
        source_sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(
            list((PAPER/'eng/sec').glob('*.tex')) + list((PAPER/'tables').glob('*.tex')) +
            [PAPER/'eng/main.tex', PAPER/'research/refs.bib', PAPER/'template/acm_template.docx',
             PAPER/'style/association-for-computing-machinery.csl', ROOT/'tools/scripts/build_iccde_word.py'])},
        dependencies={name:importlib.metadata.version(name) for name in
                      ['pypandoc_binary','python-docx','PyMuPDF','lxml']})
    result['scope'] = ('Bilingual final LaTeX logs and source numbers checked; Word XML styles and geometry, '
                       'PDF pages/size, equation/caption/reference numbers and every numeric table cell checked. '
                       'Underfull/BibTeX missing-address and preprint-field notices remain nonfatal.')
    target = PAPER / 'doc/experiment_build_checks.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k:result['submission'][k] for k in ['pages','bytes','docx_bytes','numeric_cells_checked']}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visual-reviewed', action='store_true',
                        help='Record that the current ten-page PDF was visually inspected.')
    audit(parser.parse_args().visual_reviewed)
