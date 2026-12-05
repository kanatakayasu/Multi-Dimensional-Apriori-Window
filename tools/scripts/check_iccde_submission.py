"""Audit current bilingual TeX and its official-template Word export.

Render and visually inspect the PDF first. Pagination limits are reported
separately from conversion correctness. Requires the Word builder environment.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import unicodedata
import zipfile

from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import pymupdf

from build_iccde_word import BUILD, ENG, PAPER, ROOT, manuscript_metadata


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pdf_record(path):
    with pymupdf.open(path) as pdf:
        return dict(pages=len(pdf), bytes=path.stat().st_size, pdf_sha256=digest(path))


def compact(text):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKD', text)).casefold()


def paragraph_text(node):
    return ''.join(node.xpath('.//w:t/text() | .//m:t/text()'))


def audit(visual_reviewed=False, renderer='LibreOffice', output=None):
    result = dict(checked_at=datetime.now(timezone.utc).isoformat(), experiments_rerun=False)
    for lang in ['eng', 'jpn']:
        folder = PAPER / lang / 'out'
        log = (folder / 'main.log').read_text(errors='replace')
        row = pdf_record(folder / 'main.pdf')
        aux = (folder/'main.aux').read_text()
        row.update(undefined_references=bool(re.search(r'(?:Reference|Citation).*undefined|undefined references', log)),
                   missing_glyphs='Missing character:' in log,
                   overfull_boxes='Overfull ' in log,
                   bibliography_keys=re.findall(r'\\bibcite\{([^}]+)\}', aux),
                   final_latex_warnings=re.findall(r'.*Warning:.*', log))
        assert not any(row[k] for k in ['undefined_references', 'missing_glyphs', 'overfull_boxes']), row
        result[lang] = row
    assert result['eng']['bibliography_keys'] == result['jpn']['bibliography_keys']
    for command in ['label', 'cite']:
        tokens = {}
        for lang in ['eng','jpn']:
            source = '\n'.join(re.sub(r'(?<!\\)%.*', '', p.read_text())
                               for p in sorted((PAPER/lang/'sec').glob('*.tex')))
            tokens[lang] = set(re.findall(r'\\' + command + r'\{([^}]+)\}', source))
        assert tokens['eng'] == tokens['jpn'], (command, tokens)
    result['labels_and_citations_match'] = True

    path = PAPER/'submission/iccde2027_full_paper.docx'
    pdf_path = path.with_suffix('.pdf')
    official_path = PAPER/'template/acm_template.docx'
    doc, official = Document(path), Document(official_path)
    def styles(p):
        with zipfile.ZipFile(p) as archive:
            return etree.tostring(etree.fromstring(archive.read('word/styles.xml')), method='c14n')
    assert styles(path) == styles(official_path)
    geometry = ['page_width','page_height','top_margin','bottom_margin','left_margin','right_margin']
    assert all(getattr(doc.sections[0], key) == getattr(official.sections[0], key) for key in geometry)
    title, authors, keywords = manuscript_metadata()
    assert doc.paragraphs[0].text == title
    text = '\n'.join(paragraph_text(p) for p in doc.element.body.xpath('.//w:p'))
    assert all(name in text and affiliation in text for name, affiliation in authors)
    assert keywords in text
    source = '\n'.join(re.sub(r'(?<!\\)%.*', '', p.read_text())
                       for p in sorted((ENG/'sec').glob('*.tex')))
    set_difference_count = len(re.findall(r'\\setminus\b', source))
    assert ''.join(doc.element.body.xpath('.//m:t/text()')).count('∖') == set_difference_count
    heading_counts = {}
    for level, command in enumerate(['section','subsection','subsubsection'], 1):
        expected = len(re.findall(r'\\' + command + r'\{', source))
        actual = sum(p.style.name == f'Head{level}' for p in doc.paragraphs)
        assert actual == expected, (command, expected, actual)
        heading_counts[command] = actual
    assert not re.search(r'ICCDE(?:ABSTRACT|BODY|APPENDIX|ACK|ALG|FIG|TABLECAP|LIST)', text)
    assert 'Directed Itemset Pairs' not in text and 'EX-4' not in text
    # Check theorem/proof retention against the current source rather than
    # requiring wording from a historical experiment-design-only draft.
    theorem_counts = {}
    for kind in ['definition', 'lemma', 'theorem', 'proof']:
        expected = len(re.findall(r'\\begin\{' + kind + r'\}', source))
        heading = kind.title() + (r'\.' if kind == 'proof' else r' \d+(?:\.\d+)*[ .]')
        actual = sum(bool(re.match(heading, paragraph_text(p).strip()))
                     for p in doc.element.body.xpath('.//w:p'))
        assert actual == expected, (kind, expected, actual)
        theorem_counts[kind] = actual
    acknowledgments = len(re.findall(r'\\begin\{acks\}', source))
    assert sum(p.style.name == 'AckHead' for p in doc.paragraphs) == acknowledgments

    # Every intermediate paragraph must survive restyling, including equations,
    # algorithm lines and captions moved into the two-panel layout table.
    intermediate = Document(BUILD/'converted.docx')
    checked_paragraphs = 0
    for p in intermediate.element.body.xpath('.//w:p'):
        expected = paragraph_text(p).strip()
        if not expected or expected.startswith(('ICCDEABSTRACT','ICCDEBODY','ICCDEAPPENDIX','ICCDEFIGPAIR','ICCDEACKEND')):
            continue
        expected = re.sub(r'^ICCDE(?:ACKHEAD|ALG\d|ALGCAP|FIGCAP|TABLECAP|LIST)\s+', '', expected)
        assert compact(expected) in compact(text), expected
        checked_paragraphs += 1

    aux = (ENG/'out/main.aux').read_text()
    labels = dict(re.findall(r'\\newlabel\{([^}]+)\}\{\{([^}]+)\}', aux))
    equation_numbers = sorted(int(v) for k,v in labels.items() if k.startswith('eq:'))
    figure_numbers = sorted(int(v) for k,v in labels.items() if k.startswith('fig:'))
    algorithm_numbers = sorted(int(v) for k,v in labels.items() if k.startswith('alg:'))
    reference_count = len(result['eng']['bibliography_keys'])
    figures = [{key:value for key,value in item.items() if key != 'path'}
               for item in json.loads((BUILD/'conversion.json').read_text())['figure_sources']]
    drawings = doc.element.body.xpath('.//wp:inline')
    assert len(drawings) == len(figures) == len(figure_numbers)
    body_width = doc.sections[0].page_width-doc.sections[0].left_margin-doc.sections[0].right_margin
    for node, figure in zip(drawings, figures):
        width = int(node.find(qn('wp:extent')).get('cx'))
        assert abs(width/body_width-figure['width_fraction']) < .0001
        assert node.find(qn('wp:docPr')).get('descr') == figure['description']

    with pymupdf.open(pdf_path) as pdf:
        rendered = '\n'.join(page.get_text() for page in pdf)
        assert all(tuple(page.rect) == (0, 0, 612, 792) for page in pdf)
        assert all(re.search(r'^\(' + str(i) + r'\)$', rendered, re.M) for i in equation_numbers)
        assert not re.search(r'ICCDE(?:ABSTRACT|BODY|APPENDIX|ACK|ALG|FIG|TABLECAP|LIST)|\ufffd|¿', rendered)
        assert rendered.count('∖') == set_difference_count
        assert all(f'Figure {i}.' in rendered for i in figure_numbers)
        assert all(f'Algorithm {i}.' in rendered for i in algorithm_numbers)
        references = re.split(r'References\s*\n', rendered)[-1]
        assert set(map(int, re.findall(r'^\[(\d+)\]', references, re.M))) == set(range(1, reference_count+1))
        assert 's.suga@kansai-u.ac.jp' in rendered
        assert 'EX-4' not in rendered
        for prefix, heading in [('lem:', 'Lemma'), ('thm:', 'Theorem')]:
            assert all(f'{heading} {v}' in rendered for k, v in labels.items() if k.startswith(prefix))
        assert len(re.findall(r'\bProof\.', rendered)) == theorem_counts['proof']
        # Long prose runs detect missing or clipped paragraphs after rendering.
        # PDF line breaking may introduce hyphens.
        def prose(s):
            return compact(s).replace('-', '').replace('\u00ad', '')
        checked_runs = 0
        for token in doc.element.body.xpath('.//w:t/text()'):
            if len(token.strip()) >= 50:
                assert prose(token) in prose(rendered), token
                checked_runs += 1
        for page in pdf:
            assert all(0 <= w[0] < w[2] <= page.rect.width+.5 and
                       0 <= w[1] < w[3] <= page.rect.height+.5 for w in page.get_text('words'))
        pages = len(pdf)
    sources = sorted(set(
        list((PAPER/'eng/sec').glob('*.tex')) + list((PAPER/'jpn/sec').glob('*.tex')) +
        list((PAPER/'frontmatter').glob('*.tex')) + [ROOT/f['source'] for f in figures] +
        [PAPER/'eng/main.tex', PAPER/'jpn/main.tex', PAPER/'jpn/refs_additions.bib',
         PAPER/'research/refs.bib', official_path, PAPER/'style/association-for-computing-machinery.csl',
         ROOT/'tools/scripts/build_iccde_word.py', Path(__file__).resolve()]))
    result['submission'] = pdf_record(pdf_path) | dict(
        docx_bytes=path.stat().st_size, docx_sha256=digest(path), renderer=renderer,
        microsoft_word_render_verified=False,
        visual_reviewed_pages=list(range(1,pages+1)) if visual_reviewed else [],
        within_published_page_range=9 <= pages <= 10,
        within_published_size_limit=max(path.stat().st_size,pdf_path.stat().st_size) <= 4_000_000,
        template_styles_unchanged=True, template_page_geometry_unchanged=True,
        geometry_emu={k:getattr(doc.sections[0],k) for k in geometry},
        layout_tables=len(doc.tables), editable_math_objects=len(doc.element.body.xpath('.//m:oMath')),
        set_difference_operators_checked=set_difference_count,
        heading_counts=heading_counts, theorem_counts=theorem_counts,
        acknowledgment_sections=acknowledgments,
        figures=figures, reference_count=reference_count, equation_numbers_checked=equation_numbers,
        algorithm_numbers_checked=algorithm_numbers,
        intermediate_paragraphs_checked=checked_paragraphs, rendered_prose_runs_checked=checked_runs,
        source_sha256={str(p.relative_to(ROOT)):digest(p) for p in sources},
        dependencies={name:importlib.metadata.version(name) for name in
                      ['pypandoc_binary','python-docx','PyMuPDF','lxml']})
    result['experiment_subsections'] = re.findall(
        r'\\subsection\{([^}]+)\}', (ENG/'sec/05_experiments.tex').read_text())
    result['language_policy_after_sync'] = 'Japanese first; English and Word require separate explicit synchronization instructions.'
    result['scope'] = ('Bilingual compilation and label/citation parity; complete intermediate-to-Word text/math retention; '
                       'unchanged official styles and geometry; figure sizes and alternative text; '
                       'rendered prose, equations, captions, algorithms, references and page bounds. '
                       'This is a progress synchronization, not a submission-readiness approval.')
    output = output or PAPER/'doc/word_build_checks.json'
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k:result['submission'][k] for k in
                      ['pages','bytes','docx_bytes','intermediate_paragraphs_checked',
                       'rendered_prose_runs_checked','within_published_page_range']}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visual-reviewed', action='store_true', help='Record visual inspection of every page of the current PDF.')
    parser.add_argument('--renderer', default='LibreOffice', help='Renderer name and version used for this PDF.')
    parser.add_argument('--output', type=Path, help='JSON audit destination (default: doc/word_build_checks.json).')
    args = parser.parse_args()
    audit(args.visual_reviewed, args.renderer, args.output)
