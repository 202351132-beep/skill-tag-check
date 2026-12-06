import sys
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
FS=float(sys.argv[2]) if len(sys.argv)>2 else 10
B=ParagraphStyle('b',fontName='Helvetica',fontSize=FS,leading=FS*1.25,spaceAfter=2)
H=ParagraphStyle('h',parent=B,fontName='Helvetica-Bold',fontSize=FS+1.5,spaceBefore=5,spaceAfter=2)
T=ParagraphStyle('t',parent=B,fontName='Helvetica-Bold',fontSize=FS+4,spaceAfter=4)
L=ParagraphStyle('l',parent=B,leftIndent=9,bulletIndent=0)
P=lambda t,s=B:Paragraph(t,s)
x=[P('How often are the skill tags right? A check of 50 tagged job descriptions',T),
P('1. The check',H),
P('<b>Gold skills</b> are skills on the provided list that the description names. A rule-based parser reads the four required phrasings ("We need someone who knows", "You must be comfortable with", "You will use … every day", "Required:") and the three optional ones ("Nice to have:", "Bonus if you have used", "… is a plus, not a must"). I then read the flagged rows by hand.'),
P('<b>Right tag:</b> names a gold skill, required or nice-to-have. <b>Wrong tag:</b> off the skill list (Leadership), or on it but never named in the JD (SAP). <b>Missed skill:</b> a gold skill with no tag. <b>Synonyms</b> count as right only if they map to exactly one listed skill (Excel→Microsoft Excel, Node→Node.js, Financial Modeling→Financial Modelling, 8 aliases in all). Because a matcher comparing exact strings would not see them, I also report a strict score. <b>Nice-to-haves:</b> a tag for one is right, since the JD asks for it, but misses are reported separately from required misses because they hide less. <b>"Good communication matters"</b> is in every JD and Communication is not on the list, so it is never gold.'),
P('2. Results (all 50 JDs, no sampling)',H)]
data=[['Measure','Count','Rate'],
['Tags right (154 exact name + 18 synonym)','172 of 200','86.0%'],
['Tags right with exact skill-list name only','154 of 200','77.0%'],
['Tags wrong','28 of 200','14.0%'],
['Required skills missed','25 of 177','14.1%'],
['Required skills missed if matcher needs exact names','43 of 177','24.3%'],
['Nice-to-have skills missed','30 of 50','60.0%'],
['JDs fully right (no wrong, missed or non-standard tag)','2 of 50','4.0%']]
t=Table(data,colWidths=[105*mm,28*mm,20*mm])
t.setStyle(TableStyle([('FONT',(0,0),(-1,-1),'Helvetica',FS-0.5),('FONT',(0,0),(-1,0),'Helvetica-Bold',FS-0.5),
 ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E7ECF5')),('GRID',(0,0),(-1,-1),0.4,colors.grey),
 ('ALIGN',(1,0),(-1,-1),'RIGHT'),('TOPPADDING',(0,0),(-1,-1),1.5),('BOTTOMPADDING',(0,0),(-1,-1),1.5)]))
x+=[t,P('3. Three ways it fails',H),
P('<b>A. Skills the JD never mentions (28 tags, 25 JDs).</b> 16 are soft skills that are not on the list, mostly Leadership ×7 (JD003, JD026, JD040). 12 are listed skills from another field: SAP in content-writing roles (JD004, JD044), Kubernetes in finance and marketing (JD007, JD025), Blockchain in ML and HR (JD018, JD030). These send students to roles they cannot do.',L),
P('<b>B. Required skills dropped (25 misses, 20 JDs).</b> JD010 keeps Recruiting but drops Interviewing and HR Operations. JD043 tags Git, which is only nice-to-have, while dropping REST APIs and PostgreSQL. JD049 loses Customer Support and Excel. Eight JDs tagged the optional skill and dropped a required one, so the model seems not to separate required from optional. The miss rate is 18.8% (13/69) for "You will use … every day" against 11.1% (12/108) for the other phrasings; that is a lead to check, since the sample is small.',L),
P('<b>C. Right skill, wrong name (18 tags, 16 JDs).</b> Examples are Excel (JD020, JD030, JD047), Node (JD003, JD013) and Financial Modeling (JD007, JD017). The meaning is right, but an exact-name matcher would treat these 18 required skills as missing, which raises the required miss rate from 14% to 24%.',L),
P('4. Fix first: a validation step after the model',H),
P('Map each tag to its canonical list name using the alias table. Then drop any tag that is not on the list, and any tag whose name or alias does not appear in the description. <b>Why first:</b> it is deterministic and cheap, needs no retraining, and targets the most harmful error, wrong tags. It also clears failure C. Simulated on these 50 JDs, it removes all 28 wrong tags, removes no right tag, and fixes all 18 names. Precision rises from 86% to 100%, and the strict required miss rate falls from 24% to 14%. It does not fix the 25 true misses. For those, the next step is a prompt that includes the closed skill list and asks for a required/optional label on each skill.'),
P('<b>How I would check it worked:</b> (1) rerun the script on these 50 JDs; wrong tags should be 0 with recall unchanged. (2) Hand-label a fresh set of about 50 JDs written in other styles and confirm that wrong tags stay near 0 and that no right tag is dropped. A string check can over-drop when a JD paraphrases ("spreadsheets") and can over-keep on substrings ("Research" inside "User Research", or the one-letter skill "R"). (3) After launch, log every dropped tag and review a sample each week.'),
P('<b>Tool use:</b> Claude (an AI assistant) wrote the parsing and scoring script and drafted this write-up and the label sheet. I reviewed every rule in the check and the three failure patterns, and checked five rows of the label sheet by hand against their descriptions (JD010, JD025, JD034, JD043, JD047); all five matched. Files: labels.xlsx (per-JD right / wrong / missed, with summary and rules), evaluate_tags.py, summary.json.',B)]
doc=SimpleDocTemplate(sys.argv[1],pagesize=A4,leftMargin=16*mm,rightMargin=16*mm,topMargin=13*mm,bottomMargin=12*mm)
doc.build(x)
