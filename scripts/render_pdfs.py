#!/usr/bin/env python3
"""Render the policy wordings (Markdown) to booklet-style PDFs: the 'messy source' copies for lecture 6.2.
Usage: python scripts/render_pdfs.py   (needs reportlab; dev-only, not in requirements.txt)"""
import re, pathlib
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, PageBreak, Table, TableStyle, KeepTogether
ROOT=pathlib.Path(__file__).resolve().parent.parent; D=ROOT/"data"/"policies"
ss=getSampleStyleSheet()
H1=ParagraphStyle("h1",parent=ss["Title"],fontSize=26,leading=32,spaceAfter=18)
H2=ParagraphStyle("h2",parent=ss["Heading1"],fontSize=16,leading=20,spaceBefore=6,spaceAfter=10,textColor=colors.HexColor("#1f3a5f"))
H3=ParagraphStyle("h3",parent=ss["Heading2"],fontSize=13,leading=17,spaceBefore=14,spaceAfter=5)
B=ParagraphStyle("b",parent=ss["BodyText"],fontSize=12,leading=19.5,spaceAfter=9)
def esc(t): return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
def build(md, out):
    foot=md.splitlines()[0][2:]
    def deco(c,doc):
        c.saveState(); c.setFont("Helvetica",8); c.setFillColor(colors.grey)
        c.drawString(inch,0.6*inch,foot+" (fictional, for training)"); c.drawRightString(letter[0]-inch,0.6*inch,f"Page {doc.page}"); c.restoreState()
    doc=BaseDocTemplate(str(out),pagesize=letter,leftMargin=1.15*inch,rightMargin=1.15*inch,topMargin=1.1*inch,bottomMargin=1.1*inch,title=foot)
    doc.addPageTemplates([PageTemplate(frames=[Frame(1.15*inch,1.1*inch,letter[0]-2.3*inch,letter[1]-2.2*inch)],onPage=deco)])
    st=[]; lines=md.splitlines(); i=0; first=True
    while i<len(lines):
        l=lines[i]
        if l.startswith("# "): st+= [Spacer(1,2.4*inch),Paragraph(esc(l[2:]),H1),Spacer(1,0.4*inch),Paragraph("Lakeshore Mutual Insurance",H2),Paragraph("Policy wording. Please keep this booklet with your declarations page.",B),PageBreak(),Paragraph("Important notices",H2),Paragraph("This booklet explains what your policy covers, what it does not cover, and what to do after a loss. Please read it carefully. If you have questions, contact us or your broker. If you need this booklet in large print, braille or audio, tell us (see the privacy, complaints and accessibility section).",B),Paragraph("This is a fictional document created for training. It is not a real insurance contract, and the people, addresses and policy numbers in it are not real.",B),PageBreak()]
        elif l.startswith("## Section"):
            st+= [PageBreak() if not first else Spacer(1,0),Paragraph(esc(l[3:]),H2)]; first=False
        elif l.startswith("## "): st+= [Paragraph(esc(l[3:]),H2)]
        elif l.startswith("### "): st.append(Paragraph(esc(l[4:]),H3))
        elif l.startswith("- "):
            st.append(Paragraph("• "+esc(l[2:]),B))
            if i+1<len(lines) and not lines[i+1].startswith("- "): st.append(PageBreak())
        elif l.startswith("|"):
            rows=[]
            while i<len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[-| ]+\|$",lines[i]): rows.append([Paragraph(esc(c.strip()),B) for c in lines[i].strip("|").split("|")])
                i+=1
            t=Table(rows,hAlign="LEFT"); t.setStyle(TableStyle([("GRID",(0,0),(-1,-1),0.4,colors.grey),("BACKGROUND",(0,0),(-1,0),colors.HexColor("#eeeeee")),("VALIGN",(0,0),(-1,-1),"TOP")]))
            st+= [t,Spacer(1,8)]; continue
        elif l.strip(): st.append(Paragraph(esc(l),B))
        i+=1
    doc.build(st); return doc.page
for name in ("auto_policy_wording","home_policy_wording"):
    n=build((D/f"{name}.md").read_text(), D/f"{name}.pdf"); print(name,"pages:",n)
