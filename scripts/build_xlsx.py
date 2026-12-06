import csv, json, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
out=sys.argv[1]
rows=list(csv.DictReader(open('out/labels.csv')))
S=json.load(open('out/summary.json'))
wb=Workbook(); F='Arial'
ws=wb.active; ws.title='Labels'
hdr=list(rows[0].keys())
ws.append(hdr)
for r in rows:
    ws.append([int(r[h]) if h.startswith('n_') else r[h] for h in hdr])
for c in ws[1]:
    c.font=Font(name=F,bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='1F3864'); c.alignment=Alignment(wrap_text=True,vertical='top')
for row in ws.iter_rows(min_row=2):
    for c in row: c.font=Font(name=F,size=10); c.alignment=Alignment(wrap_text=True,vertical='top')
widths={'jd_id':8,'title':20,'company':16,'gold_required':30,'gold_nice_to_have':16,'model_tags':34,'right_exact':30,'right_via_synonym':24,'wrong':28,'missed_required':22,'missed_nice_to_have':16}
for i,h in enumerate(hdr,1): ws.column_dimensions[get_column_letter(i)].width=widths.get(h,9)
ws.freeze_panes='B2'
col={h:get_column_letter(i+1) for i,h in enumerate(hdr)}
n=len(rows)+1
def rng(h): return f"Labels!{col[h]}2:{col[h]}{n}"

s=wb.create_sheet('Summary')
s.append(['Metric','Value','How it is computed'])
lines=[
 ('Job descriptions checked',f'=COUNTA({rng("jd_id")})','All 50, no sampling'),
 ('Tags the model produced',f'=SUM({rng("n_tags")})',''),
 ('Tags judged right (incl. synonyms)',f'=SUM({rng("n_right")})','Skill on list (or unambiguous alias) AND named in the JD as required or nice-to-have'),
 ('  of which exact skill-list name',f'=B4-B6',''),
 ('  of which right only via synonym',f'=SUMPRODUCT((LEN({rng("right_via_synonym")})-LEN(SUBSTITUTE({rng("right_via_synonym")},"->",""))))/2','e.g. Excel -> Microsoft Excel'),
 ('Tags judged wrong',f'=SUM({rng("n_wrong")})','Off the skill list, or on the list but not in the JD'),
 ('Tag precision (lenient)','=B4/B3','right / all tags'),
 ('Tag precision (strict, exact names only)','=B5/B3','what an exact-string matcher sees'),
 ('Required skills in JDs',f'=SUMPRODUCT(LEN({rng("gold_required")})-LEN(SUBSTITUTE({rng("gold_required")},";",""))+1)',''),
 ('Required skills missed',f'=SUM({rng("n_missed_req")})',''),
 ('Required-skill miss rate','=B11/B10',''),
 ('Nice-to-have skills in JDs',f'=COUNTA({rng("gold_nice_to_have")})','exactly one per JD'),
 ('Nice-to-have skills missed',f'=SUM({rng("n_missed_nice")})',''),
 ('Nice-to-have miss rate','=B14/B13',''),
 ('JDs with at least one wrong tag',f'=COUNTIF({rng("n_wrong")},">0")',''),
 ('JDs with at least one required skill missed',f'=COUNTIF({rng("n_missed_req")},">0")',''),
 ('Required missed if matcher needs exact names',S['strict_missed_required'],'Python-computed: 25 true misses + 18 required skills tagged only by an alias'),
]
for l in lines: s.append(list(l))
for r in (8,9,12,15): s[f'B{r}'].number_format='0.0%'
s.append([]); s.append(['Wrong tags by type','Count'])
for k,v in S['wrong_by_type'].items(): s.append([k,v])
s.append([]); s.append(['Required-skill misses by JD phrasing','Missed','Required','Rate'])
for k,v in S['missed_required_by_phrase'].items():
    s.append([k,v['missed'],v['required'],f'=B{s.max_row+1}/C{s.max_row+1}'])
    s[f'D{s.max_row}'].number_format='0.0%'
for row in s.iter_rows():
    for c in row: c.font=Font(name=F,size=10,bold=(c.row==1 or (c.column==1 and str(c.value or '').startswith(('Wrong tags','Required-skill misses')))))
s.column_dimensions['A'].width=44; s.column_dimensions['B'].width=12; s.column_dimensions['C'].width=12; s.column_dimensions['D'].width=10
s['C1'].alignment=Alignment(wrap_text=False)

r=wb.create_sheet('Rules')
txt=[
 ['Rule','Decision'],
 ['Gold skills','Only skills on the provided skill list that the description names. Read from the four required phrasings ("We need someone who knows", "You must be comfortable with", "You will use ... every day", "Required:") and three optional phrasings ("Nice to have:", "Bonus if you have used", "X is a plus, not a must").'],
 ['Right tag','Names a gold skill (required or nice-to-have), either exactly or through an alias that maps to exactly one skill on the list.'],
 ['Wrong tag','Not on the skill list (e.g. Leadership, Teamwork), or on the list but never named in the description (e.g. SAP, Kubernetes).'],
 ['Missed skill','A gold skill with no matching tag. Required and nice-to-have misses are counted separately; the headline miss rate uses required skills.'],
 ['Nice-to-have','Tagging it is right (the JD does ask for it). Missing it is reported separately because it hides less from a student.'],
 ['Communication','Every JD says "Good communication matters"; it is boilerplate and not on the skill list, so it is never gold and a Communication tag is wrong.'],
 ['Synonyms accepted','Alias','Maps to']]
for t in txt: r.append(t)
for a,c in [('Financial Modeling','Financial Modelling'),('Node','Node.js'),('JS','JavaScript'),('Excel','Microsoft Excel'),('Postgres','PostgreSQL'),('ML','Machine Learning'),('API','REST APIs'),('Social Media','Social Media Marketing')]:
    r.append(['',a,c])
r.column_dimensions['A'].width=20; r.column_dimensions['B'].width=90; r.column_dimensions['C'].width=24
for row in r.iter_rows():
    for c in row: c.font=Font(name=F,size=10,bold=(c.row==1)); c.alignment=Alignment(wrap_text=True,vertical='top')
wb.save(out)
