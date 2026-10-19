from pathlib import Path
from xml.sax.saxutils import escape
import re
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from docx import Document
from docx.shared import Inches, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import pymupdf as fitz

import json
OUT = Path(__file__).resolve().parent
CONTENT = json.loads((OUT / 'content.json').read_text())
TITLE = CONTENT['title']
PAGES = CONTENT['pages']
REFS = CONTENT['references']

fontdir = Path('/System/Library/Fonts/Supplemental')
pdfmetrics.registerFont(TTFont('TNR', str(fontdir/'Times New Roman.ttf')))
pdfmetrics.registerFont(TTFont('TNRBold', str(fontdir/'Times New Roman Bold.ttf')))
styles = {
 'title': ParagraphStyle('title', fontName='TNRBold', fontSize=16, leading=18, alignment=TA_CENTER, spaceAfter=10),
 'h': ParagraphStyle('h', fontName='TNRBold', fontSize=11, leading=13, spaceBefore=7, spaceAfter=3, keepWithNext=True),
 'p': ParagraphStyle('p', fontName='TNR', fontSize=11, leading=13.5, alignment=TA_JUSTIFY, spaceAfter=4),
 'ref': ParagraphStyle('ref', fontName='TNR', fontSize=9, leading=10.5, spaceAfter=2),
}
def markup(text):
 t=escape(text)
 for i,(_,url) in enumerate(REFS,1):
  t=t.replace(f'[{i}]', f'<link href="{url}" color="#173a63">[{i}]</link>')
 return t
story=[Paragraph(TITLE,styles['title'])]
for i,page in enumerate(PAGES):
 for kind,text in page:story.append(Paragraph(markup(text),styles[kind]))
for i,(text,url) in enumerate(REFS,1):
 story.append(Paragraph(f'[{i}] <link href="{url}" color="#173a63">{escape(text)}</link>',styles['ref']))
def footer(c,doc):
 c.setFont('TNR',9);c.setFillColor(colors.HexColor('#555555'))
 c.drawCentredString(306,29,str(doc.page))
pdf=OUT/'research-proposal.pdf'
SimpleDocTemplate(str(pdf),pagesize=(612,792),leftMargin=50.4,rightMargin=50.4,topMargin=43.2,bottomMargin=43.2,
                  title=TITLE,author='').build(story,onFirstPage=footer,onLaterPages=footer)

doc=Document(); sec=doc.sections[0]
sec.page_width=Inches(8.5);sec.page_height=Inches(11)
sec.left_margin=sec.right_margin=Inches(.7)
sec.top_margin=sec.bottom_margin=Inches(.6)
normal=doc.styles['Normal'];normal.font.name='Times New Roman';normal.font.size=Pt(11)
normal.paragraph_format.line_spacing=Pt(13.5);normal.paragraph_format.space_after=Pt(4)
h=doc.styles['Heading 1'];h.font.name='Times New Roman';h.font.size=Pt(11);h.font.bold=True
h.font.color.rgb=__import__('docx').shared.RGBColor(0,0,0)
h.paragraph_format.space_before=Pt(7);h.paragraph_format.space_after=Pt(3);h.paragraph_format.line_spacing=Pt(13)
h.paragraph_format.keep_with_next=True
p=doc.add_paragraph();p.alignment=1;r=p.add_run(TITLE);r.bold=True;r.font.size=Pt(16)
p.paragraph_format.space_after=Pt(10);p.paragraph_format.line_spacing=Pt(18)
for i,page in enumerate(PAGES):
 for kind,text in page:
  p=doc.add_paragraph(text,style='Heading 1' if kind=='h' else None)
  if kind=='p':p.alignment=3
for i,(text,url) in enumerate(REFS,1):
 p=doc.add_paragraph();p.paragraph_format.space_after=Pt(2);p.paragraph_format.line_spacing=Pt(10.5)
 r=p.add_run(f'[{i}] ');r.font.size=Pt(9)
 link=OxmlElement('w:hyperlink');link.set(qn('r:id'),p.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True))
 run=OxmlElement('w:r');props=OxmlElement('w:rPr');size=OxmlElement('w:sz');size.set(qn('w:val'),'18');props.append(size)
 color=OxmlElement('w:color');color.set(qn('w:val'),'173A63');props.append(color);run.append(props)
 textnode=OxmlElement('w:t');textnode.text=text;run.append(textnode);link.append(run);p._p.append(link)
p=sec.footer.paragraphs[0];p.alignment=1
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');p._p.append(field)
doc.core_properties.title=TITLE;doc.core_properties.author='';doc.save(OUT/'research-proposal.docx')
render=fitz.open(pdf)
print('PDF pages:',len(render))
print('Words:',sum(len(p.get_text().split()) for p in render))
for i,p in enumerate(render):
 print('Page',i+1,'words:',len(p.get_text().split()))
 p.get_pixmap(matrix=fitz.Matrix(1.3,1.3)).save(f'/tmp/agent-proposal-page-{i+1}.png')
assert len(render)==2, 'Adjust layout to fit exactly two pages'
