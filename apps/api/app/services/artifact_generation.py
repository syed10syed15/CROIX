from __future__ import annotations

import io
import json
import os
import re
from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.util import Inches, Pt
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak


def _extract_json(text: str) -> dict[str, Any] | None:
    raw=(text or '').strip()
    if raw.startswith('```'):
        raw=re.sub(r'^```(?:json)?\s*','',raw,flags=re.I)
        raw=re.sub(r'\s*```$','',raw)
    candidates=[raw]
    start=raw.find('{'); end=raw.rfind('}')
    if start>=0 and end>start: candidates.append(raw[start:end+1])
    for item in candidates:
        try:
            data=json.loads(item)
            if isinstance(data,dict): return data
        except Exception:
            pass
    return None


def outline_from_model_text(text: str, fallback_prompt: str, fallback_title: str | None = None) -> dict[str, Any]:
    data=_extract_json(text) or {}
    title=str(data.get('title') or fallback_title or 'XENO Learning Note')[:160]
    sections=[]
    for sec in data.get('sections') or []:
        if not isinstance(sec,dict): continue
        heading=str(sec.get('heading') or 'Section')[:160]
        body=sec.get('body') or sec.get('bullets') or ''
        if isinstance(body,list): body='\n'.join(f'• {x}' for x in body)
        body=str(body)[:7000]
        sections.append({'heading':heading,'body':body})
    if not sections:
        sections=[{'heading':'Content','body':fallback_prompt[:7000]}]
    return {'title':title,'sections':sections[:12]}


def _register_unicode_font() -> str:
    candidates=[
        r'C:\\Windows\\Fonts\\arial.ttf',
        r'C:\\Windows\\Fonts\\segoeui.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        'C:/Windows/Fonts/Nirmala.ttf',
        'C:/Windows/Fonts/arialuni.ttf',
        '/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf',
        '/usr/share/fonts/opentype/noto/NotoSans-Regular.ttf',
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                pdfmetrics.registerFont(TTFont('XenoUnicode',path))
                return 'XenoUnicode'
            except Exception:
                pass
    return 'Helvetica'


def build_pdf(outline: dict[str, Any]) -> bytes:
    buf=io.BytesIO(); font=_register_unicode_font(); styles=getSampleStyleSheet()
    title_style=ParagraphStyle('XenoTitle',parent=styles['Title'],fontName=font,fontSize=22,leading=28,spaceAfter=16,alignment=TA_CENTER)
    h_style=ParagraphStyle('XenoHeading',parent=styles['Heading2'],fontName=font,fontSize=14,leading=18,spaceBefore=10,spaceAfter=7)
    b_style=ParagraphStyle('XenoBody',parent=styles['BodyText'],fontName=font,fontSize=10.5,leading=16,spaceAfter=8)
    doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=18*mm,bottomMargin=18*mm,title=outline['title'])
    story=[Paragraph(_escape(outline['title']),title_style)]
    for i,sec in enumerate(outline['sections']):
        if i and i%5==0: story.append(PageBreak())
        story.append(Paragraph(_escape(sec['heading']),h_style))
        for para in str(sec['body']).split('\n'):
            if para.strip(): story.append(Paragraph(_escape(para.strip()),b_style)); story.append(Spacer(1,2))
    doc.build(story)
    return buf.getvalue()


def _escape(value: str) -> str:
    return (str(value).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'))


def build_slides(outline: dict[str, Any]) -> bytes:
    prs=Presentation(); prs.slide_width=Inches(13.333); prs.slide_height=Inches(7.5)
    slide=prs.slides.add_slide(prs.slide_layouts[0]); slide.shapes.title.text=outline['title']; slide.placeholders[1].text='Created with XENO'
    for sec in outline['sections'][:10]:
        slide=prs.slides.add_slide(prs.slide_layouts[1]); slide.shapes.title.text=sec['heading']
        tf=slide.placeholders[1].text_frame; tf.clear()
        lines=[x.strip().lstrip('•-* ').strip() for x in str(sec['body']).split('\n') if x.strip()]
        if not lines: lines=[sec['body']]
        for idx,line in enumerate(lines[:8]):
            p=tf.paragraphs[0] if idx==0 else tf.add_paragraph(); p.text=line[:500]; p.font.size=Pt(22 if len(lines)<=4 else 18)
    buf=io.BytesIO(); prs.save(buf); return buf.getvalue()
