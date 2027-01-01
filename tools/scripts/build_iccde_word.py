"""Convert the English editing source into the official ICCDE Word template.

Dependencies: pandoc (or pypandoc_binary), python-docx, PyMuPDF, lxml.
Run latexmk in paper/3_ICCDE2027/eng first: its aux file supplies exact labels.
The generated DOCX uses editable OMML equations and native Word tables.
"""
from copy import deepcopy
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata
import zipfile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from lxml import etree
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / 'paper/3_ICCDE2027'
ENG = PAPER / 'eng'
BUILD = ROOT / 'runs/iccde-word-build'
TARGET = PAPER / 'submission'


def manuscript_metadata():
    main = (ENG/'main.tex').read_text()
    title = braced(main, re.search(r'\\title(?:\[[^\]]*\])?', main).end())[0]
    authors = []
    source = (PAPER/'frontmatter/authors.tex').read_text()
    for block in re.split(r'(?=\\author\{)', source)[1:]:
        def field(name):
            match = re.search(r'\\' + name + r'\s*\{', block)
            return braced(block, match.end()-1)[0] if match else ''
        affiliation = ', '.join(field(k) for k in ['institution', 'city', 'country'])
        affiliation += '; ' + field('email')
        if field('authornote'):
            affiliation += ' (' + field('authornote').rstrip('.').lower() + ')'
        authors.append((field('author'), affiliation))
    source = (ENG/'sec/00_abstract.tex').read_text()
    keywords = braced(source, re.search(r'\\keywords\s*', source).end())[0]
    return title, authors, keywords


def braced(s, pos):
    while pos < len(s) and s[pos].isspace(): pos += 1
    if s[pos] != '{': raise ValueError(s[pos:pos+80])
    start, depth, pos = pos + 1, 1, pos + 1
    while depth:
        if s[pos] == '\\': pos += 2; continue
        if s[pos] == '{': depth += 1
        if s[pos] == '}': depth -= 1
        pos += 1
    return s[start:pos-1], pos


def command(s, name, arity, function):
    pattern = re.compile(r'\\' + re.escape(name) + r'\b')
    pos, out = 0, []
    while (m := pattern.search(s, pos)):
        out.append(s[pos:m.start()]); end = m.end(); args = []
        for _ in range(arity):
            arg, end = braced(s, end); args.append(arg)
        out.append(function(*args)); pos = end
    return ''.join(out) + s[pos:]


def plain(s):
    s = re.sub(r'\\[a-zA-Z]+\*?', '', s)
    return re.sub(r'\s+', ' ', s.replace('{','').replace('}','').replace('$','')).strip()


def prepare():
    BUILD.mkdir(parents=True, exist_ok=True); TARGET.mkdir(exist_ok=True)
    labels = dict(re.findall(r'\\newlabel\{([^}]+)\}\{\{([^}]+)\}', (ENG/'out/main.aux').read_text()))
    macros = {}
    for p in (PAPER/'tables').glob('*.tex'):
        s = re.sub(r'(?<!\\)%.*', '', p.read_text())
        m = re.search(r'\\newcommand\{\\(\w+)\}', s)
        if m: macros[m[1]] = braced(s, m.end())[0]

    def expand(path):
        s = re.sub(r'(?<!\\)%.*', '', path.read_text())
        def include(name):
            p = (ENG / (name if name.endswith('.tex') else name + '.tex')).resolve()
            return '' if p.parent.name == 'tables' else expand(p)
        return command(s, 'input', 1, include)

    abstract = expand(ENG/'sec/00_abstract.tex')
    abstract = abstract.replace(r'\begin{abstract}', '').replace(r'\end{abstract}', '')
    abstract = command(abstract, 'keywords', 1, lambda _: '')
    body = '\n'.join(expand(p) for p in sorted((ENG/'sec').glob('0[1-7]_*.tex')))
    appendix = expand(ENG/'sec/09_appendix.tex').replace(r'\appendix', '')
    s = r'\section*{ICCDEABSTRACT}' + '\n' + abstract + '\n' + r'\section*{ICCDEBODY}' + '\n' + body
    s += '\n' + r'\section*{References}' + '\n' + r'\section*{ICCDEAPPENDIX}' + '\n' + appendix
    for name, value in macros.items(): s = re.sub(r'\\'+name+r'\b', lambda _:value, s)
    s = command(s, 'eqref', 1, lambda k:'(' + labels[k] + ')')
    s = command(s, 'ref', 1, lambda k:labels[k])
    figures = []

    def environment(kind, function):
        nonlocal s
        pattern = r'\\begin\{' + kind + r'\}(?:\[[^\]]*\])?(.*?)\\end\{' + kind + r'\}'
        s = re.sub(pattern, lambda m:function(m[1]), s, flags=re.S)

    def caption(content):
        cap = re.search(r'\\caption\s*', content)
        label = re.search(r'\\label\{([^}]+)\}', content)
        return braced(content, cap.end())[0], labels[label[1]]

    section = Document(PAPER/'template/acm_template.docx').sections[0]
    body_width = (section.page_width-section.left_margin-section.right_margin) / Inches(1)

    def figure_image(content, container_fraction=1.0):
        cap, num = caption(content)
        m = re.search(r'\\includegraphics(?:\[([^\]]*)\])?\s*', content)
        width = re.search(r'width=(\d*\.?\d*)\\(?:line|column|text)width', m[1] or '')
        if width is None:
            raise ValueError('Unsupported figure width: ' + str(m[1]))
        fraction = container_fraction * float(width[1] or 1)
        name = braced(content, m.end())[0]
        source = (ENG/name).resolve(); target = BUILD/(source.stem+'.png')
        with pymupdf.open(source) as pdf: pdf[0].get_pixmap(dpi=300, alpha=False).save(target)
        desc = re.search(r'\\Description\s*', content)
        figures.append(dict(number=num, source=str(source.relative_to(ROOT)),
                            path=str(target), width_fraction=fraction,
                            description=plain(braced(content,desc.end())[0]) if desc else plain(cap)))
        return f'\n\\includegraphics[width={body_width*fraction:.4f}in]{{{target}}}\n\nICCDEFIGCAP Figure {num}. {cap}\n\n'

    def figure(content):
        panels = re.findall(r'\\begin\{minipage\}(?:\[[^\]]*\])?\{([\d.]+)\\columnwidth\}(.*?)\\end\{minipage\}', content, re.S)
        if not panels:
            return figure_image(content)
        if len(panels) != 2:
            raise ValueError('Only two-column figure groups are supported')
        gap = re.search(r'\\hspace\{([\d.]+)\\columnwidth\}', content)
        gap_fraction = float(gap[1]) if gap else 0
        widths = [float(panel[0]) for panel in panels]
        return ('\n\nICCDEFIGPAIRBEGIN ' + ' '.join(map(str, [*widths, gap_fraction])) + '\n\n' +
                '\n'.join(figure_image(panel, float(width)) for width, panel in panels) +
                '\n\nICCDEFIGPAIREND\n\n')

    def table(content):
        cap, num = caption(content)
        content = command(content, 'caption', 1, lambda _: '')
        content = command(content, 'label', 1, lambda _: '')
        content = re.sub(r'\\setlength\{[^}]+\}\{[^}]+\}', '', content)
        content = re.sub(r'\\(?:centering|small)\b', '', content)
        # Numeric cells are editable text, not unbreakable equation objects.
        # This also prevents LibreOffice's default math size from clipping SDs.
        content = re.sub(r'\$([0-9., +\-]+)\\pm([0-9., +\-]+)\$',
                         lambda m:m[1].strip() + ' ± ' + m[2].strip(), content)
        return f'\nICCDETABLECAP Table {num}. {cap}\n\n' + content + '\n'

    def theorem(content, kind, title):
        label = re.search(r'\\label\{([^}]+)\}',content)
        # Optional titles are handled by a separate environment regex below.
        num = labels[label[1]] if label else ''
        heading = kind.title() + ' ' + num + (f' ({title})' if title else '') + '.'
        return '\n\\textbf{' + heading + '} ' + content.replace('\\label{' + label[1] + '}', '', 1) + '\n'

    def algorithm(content):
        cap, num = caption(content)
        m = re.search(r'\\begin\{algorithmic\}(?:\[[^\]]*\])?(.*?)\\end\{algorithmic\}', content, re.S)
        content = m[1]
        content = command(content, 'Call', 2, lambda name,args:r'\mathrm{' + name + '}(' + args + ')')
        content = re.sub(r'\\Return\b', r'\\textbf{return}', content)
        chunks = re.split(r'\\(Require|Ensure|State|While|For|If|EndWhile|EndFor|EndIf)\b', content)
        out, depth, line = [f'\nICCDEALGCAP Algorithm {num}. {cap}\n'], 0, 0
        for tag, text in zip(chunks[1::2], chunks[2::2]):
            text = text.strip()
            if tag in ['While','For','If']:
                if text.startswith('{'): text = braced(text,0)[0]
                display = r'\textbf{' + tag.lower() + '} ' + text
            elif tag.startswith('End'):
                depth -= 1; display = r'\textbf{end ' + tag[3:].lower() + '}'
            elif tag in ['Require','Ensure']:
                display = r'\textbf{' + ('Input' if tag == 'Require' else 'Output') + ':} ' + text
            else: display = text
            prefix = ''
            if tag not in ['Require', 'Ensure']:
                line += 1
                prefix = f'{line}. '
            out.append(f'ICCDEALG{depth} {prefix}{display}\n')
            if tag in ['While','For','If']: depth += 1
        return '\n'.join(out) + '\n'

    environment('figure', figure); environment('table', table); environment('algorithm', algorithm)
    environment('enumerate', lambda c:'\n\n' + '\n\n'.join(f'ICCDELIST {i}. {part.strip()}'
        for i,part in enumerate(re.split(r'\\item\b',c)[1:],1)) + '\n\n')
    for kind in ['definition','lemma','theorem']:
        pattern = r'\\begin\{' + kind + r'\}(?:\[([^\]]*)\])?(.*?)\\end\{' + kind + r'\}'
        s = re.sub(pattern, lambda m,k=kind:theorem(m[2],k,m[1]), s, flags=re.S)
    environment('proof', lambda c:'\n\\textit{Proof.} ' + c + r' $\square$' + '\n')
    environment('acks', lambda c:'\n\nICCDEACKHEAD Acknowledgments\n\n' + c + '\n\nICCDEACKEND\n\n')
    def equation(content):
        label = re.search(r'\\label\{([^}]+)\}',content)
        number = labels[label[1]] if label else ''
        return '\n\n\\[' + command(content,'label',1,lambda _: '') + '\\]\n\n' + ('(' + number + ')' if number else '') + '\n\n'
    environment('equation', equation)
    s = s.replace(r'\begin{samepage}', '').replace(r'\end{samepage}', '')
    s = command(s,'label',1,lambda _: '')
    s = command(s,'path',1,lambda x:r'\texttt{' + x + '}')
    s = command(s,'paragraph',1,lambda x:'\n\\textbf{' + x + '} ')
    # Pandoc maps \setminus to an ASCII backslash in OMML. LibreOffice
    # interprets that before a brace as invalid syntax; the mathematical
    # SET MINUS character preserves the operator in both Word and previews.
    s = re.sub(r'\\setminus\b', '∖', s)
    s = '\\documentclass{article}\n\\begin{document}\n' + s + '\n\\end{document}\n'
    (BUILD/'flat.tex').write_text(s)
    return figures


def convert():
    figures = prepare()
    pandoc = shutil.which('pandoc')
    if not pandoc:
        import pypandoc
        pandoc = pypandoc.get_pandoc_path()
    # Place citeproc output at the References marker, before the appendix.
    filt = BUILD/'references.lua'
    filt.write_text('function Header(el)\n if pandoc.utils.stringify(el.content) == "References" then\n return {el, pandoc.Div({}, pandoc.Attr("refs"))}\n end\nend\n')
    subprocess.run([pandoc, BUILD/'flat.tex', '-f', 'latex', '-t', 'docx', '-o', BUILD/'converted.docx',
        '--reference-doc', PAPER/'template/acm_template.docx', '--lua-filter', filt, '--citeproc',
        '--bibliography', PAPER/'research/refs.bib', '--csl', PAPER/'style/association-for-computing-machinery.csl'], check=True)
    source = Document(BUILD/'converted.docx')
    template = Document(PAPER/'template/acm_template.docx')
    for node in list(template.element.body):
        if node.tag != qn('w:sectPr'): template.element.body.remove(node)
    # The template prose explicitly says no headers/footers in a submission.
    for section in template.sections:
        for node in list(section._sectPr):
            if node.tag in [qn('w:headerReference'),qn('w:footerReference')]: section._sectPr.remove(node)
    keep_parts = {'styles','stylesWithEffects','settings','webSettings','fontTable','theme','numbering'}
    for rid, rel in list(template.part.rels.items()):
        if rel.reltype.rsplit('/',1)[-1] not in keep_parts: del template.part.rels[rid]
    title, authors, keywords = manuscript_metadata()
    template.add_paragraph(title, style='Title_document')
    for name, affiliation in authors:
        template.add_paragraph(name, style='Authors'); template.add_paragraph(affiliation, style='Affiliation')
    # Copy body relationships with new IDs; never retain template sample media.
    relationships = {}
    referenced_ids = {
        descendant.get(attribute)
        for descendant in source.element.body.iter()
        for attribute in [qn('r:id'), qn('r:embed'), qn('r:link')]
        if descendant.get(attribute)
    }
    for rel in source.part.rels.values():
        if rel.rId not in referenced_ids:
            continue
        if rel.reltype.endswith('/image'):
            relationships[rel.rId] = template.part.get_or_add_image(io.BytesIO(rel.target_part.blob))[0]
        elif rel.is_external:
            relationships[rel.rId] = template.part.relate_to(rel.target_ref, rel.reltype, is_external=True)
    for node in source.element.body:
        if node.tag == qn('w:sectPr'): continue
        node = deepcopy(node)
        for descendant in node.iter():
            for attribute in [qn('r:id'),qn('r:embed'),qn('r:link')]:
                if descendant.get(attribute) in relationships:
                    descendant.set(attribute, relationships[descendant.get(attribute)])
        template.element.body.insert(len(template.element.body)-1,node)
    section, previous_heading, in_references, appendix = 'front', False, False, False
    remove = []
    def strip_prefix(p, prefix):
        remaining = len(prefix)
        for node in p._p.iter(qn('w:t')):
            n = min(len(node.text or ''),remaining)
            node.text = (node.text or '')[n:]; remaining -= n
            if not remaining: break
    for p in template.paragraphs[1+2*len(authors):]:
        text = p.text.strip(); old = p.style.name
        # Pandoc emits Heading3 even when that built-in style is absent from the
        # reference document; python-docx then reports Normal. Read its raw ID.
        style_node = p._p.find('w:pPr/w:pStyle', p._p.nsmap)
        if style_node is not None and re.fullmatch(r'Heading\d+', style_node.get(qn('w:val'))):
            old = 'Heading ' + re.search(r'\d+', style_node.get(qn('w:val')))[0]
        if text in ['ICCDEABSTRACT','ICCDEBODY','ICCDEAPPENDIX']:
            section = text; appendix = text == 'ICCDEAPPENDIX'; in_references = False
            if text == 'ICCDEBODY':
                p.insert_paragraph_before('CCS CONCEPTS • Information systems → Data mining.', style='CCSDescription')
                p.insert_paragraph_before('Additional Keywords and Phrases: ' + keywords, style='KeyWords')
            remove.append(p._p); continue
        if text.startswith('ICCDEACKHEAD '):
            strip_prefix(p, 'ICCDEACKHEAD ')
            p.style = template.styles['AckHead']; section = 'acks'; continue
        if text == 'ICCDEACKEND':
            section = 'ICCDEBODY'; remove.append(p._p); continue
        if section == 'acks': p.style = template.styles['AckPara']; continue
        if section == 'ICCDEABSTRACT': p.style = template.styles['Abstract']; continue
        if old.startswith('Heading') or old.startswith('heading'):
            if text == 'References':
                p.style = template.styles['ReferenceHead']; in_references = True
            else:
                level = int(old.split()[-1])
                p.style = template.styles[('AppendixH' if appendix else 'Head') + str(min(level,3))]
            previous_heading = True; continue
        if p._p.xpath('.//w:drawing'):
            p.style = template.styles['Image']; previous_heading = False; continue
        marker = re.match(r'ICCDE(ALG\d|ALGCAP|FIGCAP|TABLECAP|LIST)\s+', text)
        if marker:
            token = marker[1]; strip_prefix(p,marker[0])
            name = {'ALGCAP':'AlgorithmCaption','FIGCAP':'FigureCaption','TABLECAP':'TableCaption','LIST':'List Paragraph'}.get(token,'Algorithm')
            p.style = template.styles[name]
            if re.fullmatch('ALG[0-9]',token):
                p.paragraph_format.left_indent = Inches(.12*int(token[-1]))
                p.paragraph_format.keep_with_next = True
            previous_heading = False; continue
        if in_references:
            p.style = template.styles['Bib_entry']
            num = OxmlElement('w:numPr'); ident = OxmlElement('w:numId'); ident.set(qn('w:val'),'0'); num.append(ident)
            p._p.get_or_add_pPr().append(num)
        elif p._p.xpath('.//m:oMathPara'):
            p.style = template.styles['DisplayFormula']; previous_heading = False
        else:
            p.style = template.styles['PostHeadPara' if previous_heading else 'Para']; previous_heading = False
            if re.match(r'^(?:Definition|Lemma|Theorem) \d+(?:\.\d+)*[ .]', text):
                p.paragraph_format.keep_with_next = True
    for node in remove: node.getparent().remove(node)
    # Preserve numbering for template section styles; list paragraphs carry
    # explicit numbers so generated numIds cannot collide with template lists.
    for p in template.paragraphs:
        num = p._p.find('w:pPr/w:numPr', p._p.nsmap)
        if num is not None and p.style.name not in ['Bib_entry']:
            if not p.style.name.startswith(('Head','Appendix')):
                p._p.get_or_add_pPr().remove(num)
    for table in template.tables:
        table.autofit = True
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs: p.style = template.styles['TableCell']
    # Keep paired images in a normal paragraph: LibreOffice clips inline images
    # in narrow Word table cells. A borderless table aligns their native captions.
    pair = None
    for p in list(template.paragraphs):
        if p.text.startswith('ICCDEFIGPAIRBEGIN '):
            pair = (p, list(map(float, p.text.split()[1:])), [])
        elif p.text == 'ICCDEFIGPAIREND':
            start, (left, right, gap), paragraphs = pair
            assert len(paragraphs) == 4, 'Each panel needs an image and a caption'
            sec = template.sections[0]
            width = sec.page_width-sec.left_margin-sec.right_margin
            table = template.add_table(rows=1, cols=3)
            table.autofit = False
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            properties = table._tbl.tblPr
            preferred = properties.find(qn('w:tblW'))
            preferred.set(qn('w:type'), 'dxa')
            preferred.set(qn('w:w'), str(round(width*(left+gap+right)/635)))
            table.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
            borders = OxmlElement('w:tblBorders')
            for edge in ['top','left','bottom','right','insideH','insideV']:
                item = OxmlElement('w:' + edge); item.set(qn('w:val'), 'nil'); borders.append(item)
            properties.append(borders)
            margins = OxmlElement('w:tblCellMar')
            for edge in ['top','left','bottom','right']:
                item = OxmlElement('w:' + edge); item.set(qn('w:w'), '0'); item.set(qn('w:type'), 'dxa'); margins.append(item)
            properties.append(margins)
            for col, fraction in zip(table.columns, [left, gap, right]):
                col.width = int(width*fraction)
                col.cells[0].width = col.width
                cell_margins = deepcopy(margins)
                cell_margins.tag = qn('w:tcMar')
                col.cells[0]._tc.get_or_add_tcPr().append(cell_margins)
            paired_images = paragraphs[0]
            paired_images.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paired_images.paragraph_format.keep_with_next = True
            # Keep a small visual gap without another drawing object. The exact
            # spacing depends on the Word renderer's whitespace metrics.
            paired_images.add_run(' ' * max(1, round(width*gap/Inches(1)*72/4.5)))
            for child in list(paragraphs[2]._p):
                if child.tag != qn('w:pPr'):
                    paired_images._p.append(child)
            paragraphs[2]._p.getparent().remove(paragraphs[2]._p)
            start._p.addprevious(paired_images._p)
            for cell, node in zip([table.cell(0,0), table.cell(0,2)], [paragraphs[1],paragraphs[3]]):
                cell._tc.remove(cell.paragraphs[0]._p)
                node.paragraph_format.left_indent = 0
                node.paragraph_format.right_indent = 0
                node.paragraph_format.first_line_indent = 0
                cell._tc.append(node._p)
            start._p.addprevious(table._tbl)
            start._p.getparent().remove(start._p)
            p._p.getparent().remove(p._p)
            pair = None
        elif pair is not None:
            pair[2].append(p)
    assert pair is None
    # Encode script alphabet glyphs explicitly: LibreOffice's OMML importer
    # otherwise drops m:scr. Normal text also preserves upright operator names.
    for run in template.element.body.xpath('.//m:r'):
        prop = run.find(qn('m:rPr'))
        token = run.find(qn('m:t'))
        if prop is None or token is None:
            continue
        script = prop.find(qn('m:scr'))
        if script is not None and script.get(qn('m:val')) == 'script':
            def script_letter(char):
                if char.isascii() and char.isalpha():
                    try:
                        return unicodedata.lookup('MATHEMATICAL SCRIPT ' +
                            ('CAPITAL ' if char.isupper() else 'SMALL ') + char.upper())
                    except KeyError:
                        return unicodedata.lookup('SCRIPT ' +
                            ('CAPITAL ' if char.isupper() else 'SMALL ') + char.upper())
                return char
            token.text = ''.join(script_letter(c) for c in token.text)
            prop.remove(script)
        upright = prop.find(qn('m:sty'))
        if upright is not None and upright.get(qn('m:val')) == 'p' and any(c.isalpha() for c in token.text):
            normal = OxmlElement('m:nor')
            prop.insert(0, normal)
    # OMML has its own run properties. Explicitly use the template's 9-pt math
    # size so a renderer does not substitute its default 12-pt equation size.
    for run in template.element.body.xpath('.//m:r'):
        prop = run.find(qn('w:rPr'))
        if prop is None:
            prop = OxmlElement('w:rPr')
            math_prop = run.find(qn('m:rPr'))
            run.insert(1 if math_prop is not None else 0, prop)
        size = prop.find(qn('w:sz'))
        if size is None: size = OxmlElement('w:sz'); prop.append(size)
        size.set(qn('w:val'),'18')
    paragraphs = template.paragraphs
    for i,p in enumerate(paragraphs[:-1]):
        equations = p._p.xpath('./m:oMathPara')
        if not equations or not re.fullmatch(r'\(\d+\)', paragraphs[i+1].text.strip()): continue
        number = paragraphs[i+1].text.strip()
        width = template.sections[0].page_width-template.sections[0].left_margin-template.sections[0].right_margin
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.tab_stops.add_tab_stop(int(width/2), WD_TAB_ALIGNMENT.CENTER)
        p.paragraph_format.tab_stops.add_tab_stop(width, WD_TAB_ALIGNMENT.RIGHT)
        leading = OxmlElement('w:r'); leading.append(OxmlElement('w:tab')); p._p.insert(1,leading)
        for eq in equations:
            position = p._p.index(eq)
            for child in list(eq):
                if child.tag == qn('m:oMath'): p._p.insert(position,child); position += 1
            p._p.remove(eq)
        p.add_run('\t' + number)
        paragraphs[i+1]._p.getparent().remove(paragraphs[i+1]._p)
    for node, figure in zip(template.element.body.xpath('.//wp:docPr'),figures):
        node.set('descr',figure['description'])
    algorithm_paragraph = None
    for p in template.paragraphs:
        if p.style.name != 'Algorithm':
            algorithm_paragraph = None
            continue
        indent = p.paragraph_format.left_indent
        depth = round(indent.inches / .12) if indent else 0
        if algorithm_paragraph is None:
            algorithm_paragraph = p
            p.paragraph_format.keep_together = True
            p.paragraph_format.keep_with_next = False
        else:
            algorithm_paragraph.add_run().add_break()
            algorithm_paragraph.add_run('    ' * depth)
            for child in list(p._p):
                if child.tag != qn('w:pPr'):
                    algorithm_paragraph._p.append(child)
            p._p.getparent().remove(p._p)
    template.core_properties.title = title
    template.core_properties.author = '; '.join(a[0] for a in authors)
    template.core_properties.language = 'en-US'
    template.core_properties.comments = re.search(r'\\begin\{CCSXML\}(.*?)\\end\{CCSXML\}',
        (PAPER/'frontmatter/ccs.tex').read_text(), re.S)[1].strip()
    target = TARGET/'iccde2027_full_paper.docx'; template.save(target)
    # Verify original style definitions and geometry, rather than merely names.
    def xml_bytes(doc, member):
        with zipfile.ZipFile(doc) as z: return z.read(member)
    official = PAPER/'template/acm_template.docx'
    assert etree.tostring(etree.fromstring(xml_bytes(official,'word/styles.xml')), method='c14n') == etree.tostring(etree.fromstring(xml_bytes(target,'word/styles.xml')),method='c14n')
    doc = Document(target)
    for key in ['page_width','page_height','top_margin','bottom_margin','left_margin','right_margin']:
        assert getattr(doc.sections[0],key) == getattr(Document(official).sections[0],key)
    (BUILD/'conversion.json').write_text(json.dumps(dict(target=str(target), tables=len(doc.tables),
        inline_equations=len(doc.element.body.xpath('.//m:oMath')), figures=len(figures), figure_sources=figures,
        template_styles_unchanged=True, template_page_geometry_unchanged=True),indent=2))
    print((BUILD/'conversion.json').read_text())


if __name__ == '__main__': convert()
