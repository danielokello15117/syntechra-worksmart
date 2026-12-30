"""Deterministic, server-side PDF report generation. No AI calls."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from src.analytics import totals

NAVY=colors.HexColor('#142D46')
TEAL=colors.HexColor('#087F83')

def generate_report(view, *, title='Financial Activity Report', period='Selected period', issue_count=0, excluded_count=0, flagged_count=None, excluded_union=None, filtered_out=0, narrative=None):
    """Accept only a filtered, validated financial_view DataFrame; return PDF bytes."""
    required={'transaction_type','amount_ugx','month','category','currency'}
    if not required.issubset(view.columns): raise ValueError('Report requires validated financial_view data')
    if not view.empty and (set(view['currency'].dropna())!={'UGX'} or view['amount_ugx'].isna().any() or not set(view['transaction_type']).issubset({'income','expense'}) or (view['amount_ugx']<0).any()):
        raise ValueError('Only complete UGX records can be reported')
    buf=BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=44,leftMargin=44,topMargin=45,bottomMargin=45)
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BrandTitle',parent=styles['Title'],textColor=NAVY,fontSize=20,leading=25,spaceAfter=10))
    styles.add(ParagraphStyle(name='SectionX',parent=styles['Heading2'],textColor=TEAL,spaceBefore=14,spaceAfter=8))
    styles.add(ParagraphStyle(name='SmallX',parent=styles['BodyText'],fontSize=9,leading=13))
    story=[Paragraph(escape(title),styles['BrandTitle']),Paragraph('SYNTECHRA WorkSmart | Exploratory report',styles['SmallX']),Spacer(1,10),Paragraph('Reporting period: '+escape(period),styles['BodyText'])]
    m=totals(view)
    story.extend([Paragraph('Financial overview',styles['SectionX'])])
    data=[['Metric','Value'],['Income','UGX {:,.0f}'.format(m['income'])],['Expenses','UGX {:,.0f}'.format(m['expenses'])],['Net cash movement','UGX {:,.0f}'.format(m['net'])],['Included transactions',str(m['count'])]]
    story.append(_table(data,[240,270]))
    story.append(Paragraph('Monthly activity',styles['SectionX']))
    if view.empty:
        story.append(Paragraph('No eligible transactions matched the selected filters.',styles['SmallX']))
    else:
        grouped=view.groupby(['month','transaction_type'])['amount_ugx'].sum().unstack(fill_value=0)
        rows=[['Month','Income (UGX)','Expenses (UGX)','Net (UGX)']]
        for month,row in grouped.sort_index().iterrows():
            inc=float(row.get('income',0));exp=float(row.get('expense',0))
            rows.append([str(month),f'{inc:,.0f}',f'{exp:,.0f}',f'{inc-exp:,.0f}'])
        story.append(_table(rows,[95,135,135,145]))
        expense=view[view['transaction_type']=='expense'].groupby('category')['amount_ugx'].sum().sort_values(ascending=False).head(8)
        story.append(Paragraph('Largest expense categories',styles['SectionX']))
        if expense.empty: story.append(Paragraph('No expenses in this selection.',styles['SmallX']))
        else: story.append(_table([['Category','Expenses (UGX)']]+[[str(k),f'{v:,.0f}'] for k,v in expense.items()],[255,255]))
    story.append(Paragraph('Data quality and methodology',styles['SectionX']))
    story.append(Paragraph(f'Unresolved issue entries: {int(issue_count)}. Explicitly excluded rows: {int(excluded_count)}. All flagged or excluded rows are omitted from these totals. Income and expenses are positive transaction magnitudes; net movement equals income minus expenses. No currency conversion is performed.',styles['SmallX']))
    if flagged_count is not None:
        story.append(Paragraph(f'Flagged rows: {int(flagged_count)}. Total unique omitted: {int(excluded_union or 0)}. Eligible rows outside filters: {int(filtered_out)}.',styles['SmallX']))
    if narrative:
        story.append(Paragraph('User-reviewed narrative (not independently verified)',styles['SectionX']))
        for line in str(narrative).splitlines():
            if line.strip(): story.append(Paragraph(escape(line.strip()),styles['SmallX']))
    story.append(Spacer(1,14))
    story.append(Paragraph('Synthetic/demo data may be used. This is not an audited financial statement. Review source records and accounting treatment before making decisions.',styles['SmallX']))
    def footer(canvas,document):
        canvas.setFont('Helvetica',8);canvas.setFillColor(colors.grey)
        canvas.drawString(44,28,'SYNTECHRA WorkSmart | Prototype')
        canvas.drawRightString(A4[0]-44,28,f'Page {document.page}')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return buf.getvalue()

def _table(rows,widths):
    t=Table(rows,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTSIZE',(0,0),(-1,-1),9),('BOTTOMPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),8),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F1F6F7')]),('LINEBELOW',(0,-1),(-1,-1),0.4,colors.lightgrey)]))
    return t
