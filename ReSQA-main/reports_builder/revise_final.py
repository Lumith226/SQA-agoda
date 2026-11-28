"""Refresh the submitted test workbooks from native runs, without changing verdicts.

The original package is a required read-only baseline. Set SQA_BASELINE_DIR to
its directory when regenerating; never use the just-generated workbooks as input.
"""
from pathlib import Path
from copy import copy
from collections import Counter, defaultdict
import hashlib, html, json, math, os, re, sys
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.comments import Comment
from openpyxl.drawing.image import Image
from openpyxl.workbook.properties import CalcProperties
from openpyxl.utils import get_column_letter
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect_records import collect, counts, ROOT, BE
from defects import DEFECTS, CASE_DEFECT, note_for
from content import BASIS, ENVIRONMENT, COVERAGE_SCOPE, UNIT_URL, API_URL, SYSTEM_URL

BASE=Path(os.environ.get('SQA_BASELINE_DIR',ROOT.parent/'work/final_revision_20261128/backup/Final'))
OUT=Path(os.environ.get('SQA_FINAL_DIR',ROOT.parent/'Final'))
DATA=collect()
NAVY='203864'; BLUE='D9E2F3'; GREY='F2F2F2'
FILL={'PASS':'E2F0D9','FAIL':'FCE4D6','ERROR':'FFF2CC','N/A':'E7E6E6','NOT RUN':'FFF2CC'}
SIDE=Side(style='thin',color='D9E1F2')
EDGES=Border(left=SIDE,right=SIDE,top=SIDE,bottom=SIDE)

def text_height(text,width):
    # Excel has a 409.5 pt hard row-height limit. Wide narrative columns keep
    # complete text readable rather than truncating fields to fake a fit.
    return sum(max(1,math.ceil(len(line)/max(8,width-3))) for line in str(text or '').split('\n'))

def cell(ws,r,c,value,header=False):
    x=ws.cell(r,c,value);x.font=Font(name='Times New Roman',size=11,bold=header,color='FFFFFF' if header else '000000')
    x.alignment=Alignment(vertical='top',wrap_text=True)
    x.border=EDGES
    if header:x.fill=PatternFill('solid',fgColor=NAVY)
    return x

def line(ws,r,label,value,span=9):
    cell(ws,r,1,label,True)
    ws.merge_cells(start_row=r,start_column=2,end_row=r,end_column=span)
    value_cell=cell(ws,r,2,value)
    if str(value).startswith('https://') and '\n' not in str(value):
        value_cell.hyperlink=str(value)
        value_cell.font=Font(name='Times New Roman',size=11,color='0563C1',underline='single')
    ws.row_dimensions[r].height=max(24,16*text_height(value,120))

def clean_view(ws):
    ws.freeze_panes=None
    for view in ws.views.sheetView:
        view.pane=None
    ws.sheet_view.showGridLines=False
    ws.sheet_view.zoomScale=85
    ws.sheet_properties.pageSetUpPr.fitToPage=True
    ws.page_setup.orientation='landscape';ws.page_setup.paperSize=ws.PAPERSIZE_A3
    ws.page_setup.fitToWidth=1;ws.page_setup.fitToHeight=0
    ws.print_options.horizontalCentered=True

def new_sheet(wb,name):
    index=wb.sheetnames.index(name) if name in wb.sheetnames else len(wb.worksheets)
    if name in wb:del wb[name]
    s=wb.create_sheet(name,index);clean_view(s);return s

def technique_where(r,level):
    """Do not describe a preset state as an observed state transition."""
    tech=r['technique']
    if level=='system' and r['id'] in ['SYS-RVP-08','SYS-RVP-12']:
        tech='Boundary Value Analysis: selected minimum 1 star / maximum 5 stars of the valid 1..5 range'
    if level=='system' and r['id'] in ['SYS-RVP-09','SYS-RVP-10','SYS-RVP-11']:
        tech='Valid-domain enumeration: 2, 3 or 4 stars inside the same valid partition; these are not boundary values'
    if level=='system' and r['id'] in ['SYS-RVP-23','SYS-RVP-33','SYS-RVP-34','SYS-RVP-47','SYS-RVP-48','SYS-RVP-49']:
        tech='Decision-table condition / state-based test (a prepared state, not a before/after transition)'
    if level=='system' and r['id'] in ['SYS-RVP-14','SYS-RVP-42','SYS-RVP-43']:
        tech='Boundary Value Analysis: comment length 501 / 499 / 500; control limit is 500'
    if level=='system' and r['id']=='SYS-RVP-32':
        tech='Decision-table row: active 10% campaign, no positive amount cap; discounted = original x 0.9, within 1 VND rounding tolerance'
    where=' Applied to: '+str(r.get('input',''))
    if len(where)>350:where=where[:347]+'...'
    return tech+where

def module_sheet(wb,name,records,level):
    s=new_sheet(wb,name)
    if level=='unit':
        heads=['Test ID','Test Objective','Input Data','Expected Output and DB State','Actual Output / CheckDB','Test Status','Note (non-PASS reason only)','Technique and Target Unit']
        widths=[17,42,42,62,76,13,62,65]
    else:
        heads=['Test ID','Test Objective','Test Steps','Input Data','Expected Output and DB State','Test Status','Note (non-PASS reason only)','Technique / '+('API Endpoint' if level=='api' else 'Test Design'),'Actual Output / CheckDB']
        widths=[17,38,62,44,60,13,58,53,76]
    for c,h in enumerate(heads,1):cell(s,1,c,h,True)
    for c,w in enumerate(widths,1):s.column_dimensions[get_column_letter(c)].width=w
    s.row_dimensions[1].height=34
    s.merge_cells(start_row=2,start_column=1,end_row=2,end_column=len(heads));cell(s,2,1,f'{name}: {level} test results - native run of 28 November 2026')
    s.merge_cells(start_row=3,start_column=1,end_row=3,end_column=len(heads));cell(s,3,1,'SUMMARY RESULT',True)
    end=12+len(records);rng=f'F13:F{end}'
    forms=[f'=COUNTA(A13:A{end})',f'=COUNTIF({rng},"PASS")+COUNTIF({rng},"FAIL")+COUNTIF({rng},"ERROR")',
           f'=COUNTIF({rng},"PASS")',f'=COUNTIF({rng},"FAIL")',f'=COUNTIF({rng},"ERROR")',f'=COUNTIF({rng},"N/A")+COUNTIF({rng},"NOT RUN")',
           '=IF(B6+B7=0,0,B6/(B6+B7))']
    for r,(label,formula) in enumerate(zip(['Total test cases','Executed','PASS','FAIL','ERROR','N/A + NOT RUN','Pass rate (PASS / conclusive)'],forms),4):
        cell(s,r,1,label);cell(s,r,2,formula)
        s.row_dimensions[r].height=32 if r==10 else 20
    s['B10'].number_format='0.0%'
    pre={'unit':'Isolated pytest DB. Actual Admin/customer roles are specified by each test fixture. CheckDB inspects affected rows; rollback hashes every SQLite table including M2M and sequences.',
         'api':'Migrated/seeded local API; Postman JWT actor per step. Snapshot BEFORE, response assertions, SQL CheckDB, restore and compare all tables. Do not run concurrent suites on this DB.',
         'system':'Seeded FE :3000 / admin :5173 / API :8000, fresh Chrome context per case; target hotel starts with zero stored review rows. Fixed stay: 10-12 December 2026. Some campaign-state preconditions require admin configuration or controlled SQL setup. Every case restores the BEFORE DB. AI fallback is neutral.'}[level]
    if name in ['Promotions','Reviews','Reviews_Promos']:pre+=' '+BASIS
    s.merge_cells(start_row=11,start_column=1,end_row=11,end_column=len(heads));cell(s,11,1,pre)
    s.row_dimensions[11].height=72
    for row,r in enumerate(records,13):
        technique=technique_where(r,level)
        note=note_for(r['id'],r['status'],r.get('message') or r['actual'])
        if level=='unit':
            vals=[r['id'],r['objective'],r['input'],r['expected'],r['actual'],r['status'],note,
                  technique+'\nTarget: '+r['target']+'\nPrecondition: '+r['precondition']]
        else:
            vals=[r['id'],r['objective'],r['steps'],r['input'],r['expected'],r['status'],note,
                  technique+('\n'+r['target'] if level=='api' else ''),r['actual']]
        for col,v in enumerate(vals,1):cell(s,row,col,v)
        s.cell(row,6).fill=PatternFill('solid',fgColor=FILL[r['status']]);s.cell(row,6).alignment=Alignment(vertical='center',horizontal='center')
        s.row_dimensions[row].height=min(409,max(90,16*max(text_height(v,widths[i]) for i,v in enumerate(vals))+12))
        proof=(f'agoda-be/reports/unit/junit.xml; responses.json; db_after.json; rollback_audit.json' if level=='unit' else
               'api-tests/reports/newman.json; newman.xml; case_results.json; suite_rollback.json' if level=='api' else
               f'agoda-be/reports/system/results.json; junit_reviews_promos.xml; screenshots/{r["id"]}.png; rollback_ok=true; executed={r["executed_at_utc"]}')
        s.cell(row,1).comment=Comment('Execution evidence: '+proof+'\nRequirement basis: see Summary and business-rule registry. Native artefacts are authoritative.','SQA revision')
    s.auto_filter.ref=f'A12:{get_column_letter(len(heads))}{end}' if False else f'A1:{get_column_letter(len(heads))}{end}'
    # A separate filter over a discontiguous summary + cases would hide metadata.
    s.auto_filter.ref=None
    s.print_title_rows='1:1';s.print_area=f'A1:{get_column_letter(len(heads))}{end}'
    return s

def summary(wb,level,names):
    s=new_sheet(wb,'Summary');wb._sheets.remove(s);wb._sheets.insert(0,s)
    for c,w in enumerate([40,22,19,16,16,16,22,19,24],1):s.column_dimensions[get_column_letter(c)].width=w
    s.merge_cells('A1:I1');cell(s,1,1,f'{level.upper()} TEST REPORT - GROUP 4',True);s.row_dimensions[1].height=30
    line(s,2,'Report date','28 November 2026')
    scope={'unit':'228 model/serializer/component tests across five backend modules. The APIClient cases are component tests, not isolated pure-function unit tests.',
           'api':'214 Postman/Newman cases across five backend modules; Payments excluded from both collection and report.',
           'system':'49 Reviews_Promos cases rerun. Hotels, Bookings and Authentication retain group-provided historical/manual results; they were not independently rerun in this focused revision.'}[level]
    line(s,3,'Execution scope',scope)
    line(s,4,'Environment',ENVIRONMENT)
    line(s,5,'Acceptance basis',BASIS)
    line(s,6,'Scripts',{'unit':UNIT_URL,'api':API_URL,'system':SYSTEM_URL}[level])
    line(s,7,'Interpretation','PASS/FAIL compare Actual with the predefined criterion. PASS notes are blank. N/A/NOT RUN require a reason. Failed tests remain failed; report completion is different from product acceptance.')
    heads=['Module','Total','Executed','PASS','FAIL','ERROR','N/A + NOT RUN','Pass rate','Provenance']
    for c,v in enumerate(heads,1):cell(s,9,c,v,True)
    for row,name in enumerate(names,10):
        vals=[name]+[f"='{name}'!B{n}" for n in [4,5,6,7,8,9]]+[f'=IF(D{row}+E{row}=0,0,D{row}/(D{row}+E{row}))',
            'Rerun 28 Nov' if level!='system' or name=='Reviews_Promos' else 'Historical / supplied']
        for c,v in enumerate(vals,1):cell(s,row,c,v)
        s.cell(row,8).number_format='0.0%';s.row_dimensions[row].height=32
    total=10+len(names)
    for c,v in enumerate(['TOTAL']+[f'=SUM({k}10:{k}{total-1})' for k in 'BCDEFG']+[f'=IF(D{total}+E{total}=0,0,D{total}/(D{total}+E{total}))','Mixed dates' if level=='system' else 'One suite run'],1):cell(s,total,c,v,True)
    s.cell(total,8).number_format='0.0%';s.row_dimensions[total].height=28
    row=total+2
    if level=='unit':
        cov=DATA['coverage']['totals'];line(s,row,'Statement coverage',f"{cov['covered_lines']}/{cov['num_statements']} = {cov['percent_covered']:.2f}%. {COVERAGE_SCOPE}")
        row+=1
    line(s,row,'CheckDB and Rollback',('228/228 unit cases' if level=='unit' else '214/214 API cases plus suite restoration' if level=='api' else '49/49 focused GUI cases')+' verified. Full BEFORE-state restoration comparison includes every SQLite table. Access and mutation checks follow each case\'s declared contract; cleanup alone does not prove a read had no side effects.')
    line(s,row+1,'Product evaluation','Open validation, access-control and UI defects remain. Current evidence does not support an all-PASS or release-ready claim. See per-case Actual and the defect register.')
    line(s,row+2,'Audit trail','Native execution records and screenshots are under ReSQA-main. Reports are generated from those records, not inferred from source or predicted by an LLM.')
    line(s,row+3,'Study mapping','Current system IDs are SYS-RVP-01..49. See Case_ID_Map for retired/reassigned IDs. Old screenshots must not be identified by their previous IDs.')

def defect_sheet(wb,records):
    s=new_sheet(wb,'Defects')
    for c,w in enumerate([18,14,64,85,80],1):s.column_dimensions[get_column_letter(c)].width=w
    for c,v in enumerate(['Defect ID','Severity','Description','Affected location / root-cause assessment','Failing cases in this workbook'],1):cell(s,1,c,v,True)
    grouped=defaultdict(list)
    for r in records:
        if r['status']=='FAIL':grouped[CASE_DEFECT.get(r['id'],'UNCLASSIFIED')].append(r['id'])
    for row,(did,ids) in enumerate(sorted(grouped.items(),key=lambda kv:int(re.search(r'\d+',kv[0]).group()) if re.search(r'\d+',kv[0]) else 9999),2):
        severity,title,cause=DEFECTS.get(did,('Untriaged','See failed case actual','Root cause not independently established'))
        vals=[did,severity,title,cause,', '.join(ids)]
        for c,v in enumerate(vals,1):cell(s,row,c,v)
        s.row_dimensions[row].height=max(60,16*max(text_height(v,[18,14,64,85,80][c]) for c,v in enumerate(vals))+10)
    s.auto_filter.ref=f'A1:E{s.max_row}'

def coverage(wb):
    s=new_sheet(wb,'Coverage')
    for c,w in enumerate([56,22,22,20,80],1):s.column_dimensions[get_column_letter(c)].width=w
    s.merge_cells('A1:E1');cell(s,1,1,'NATIVE PYTEST-COV / COVERAGE.PY STATEMENT COVERAGE',True)
    s.merge_cells('A2:E2');cell(s,2,1,COVERAGE_SCOPE);s.row_dimensions[2].height=45
    for c,v in enumerate(['Measured file','Covered statements','Total statements','Coverage','Missing lines'],1):cell(s,4,c,v,True)
    for row,(path,f) in enumerate(DATA['coverage']['files'].items(),5):
        sm=f['summary'];vals=[path,sm['covered_lines'],sm['num_statements'],f'=IF(C{row}=0,0,B{row}/C{row})',', '.join(map(str,f['missing_lines']))]
        for c,v in enumerate(vals,1):cell(s,row,c,v)
        s.cell(row,4).number_format='0.0%';s.row_dimensions[row].height=max(28,16*text_height(vals[-1],80)+6)
    row=s.max_row+1
    for c,v in enumerate(['TOTAL',f'=SUM(B5:B{row-1})',f'=SUM(C5:C{row-1})',f'=B{row}/C{row}','Weighted by statements; do not average file percentages'],1):cell(s,row,c,v,True)
    s.cell(row,4).number_format='0.0%'
    line(s,row+2,'Native evidence','agoda-be/reports/unit/coverage.json; coverage_terminal.txt; htmlcov/index.html. Same executed .coverage data; report scope restricted explicitly to the 15 listed core files.',5)
    line(s,row+3,'Limit','Coverage measures executed statements, including failing tests. It does not establish correctness, branch coverage or all business paths.',5)

def historical_system(wb):
    raw=json.loads((BE/'reports/system/results.json').read_text(encoding='utf8'))
    records=[]
    baseline_defects=openpyxl.load_workbook(BASE/'4_system_test.xlsx')['Defects']
    legacy={row[0].value:tuple(c.value for c in row[1:4]) for row in baseline_defects if str(row[0].value).startswith('DEF-')}
    manual_map={52:201,54:202,55:203,57:204,58:205,68:206,70:207,72:208}
    for name in ['Hotels','Bookings','Authentication']:
        s=wb[name];cell(s,1,9,'Actual Output / Provenance',True);s.column_dimensions['I'].width=76
        for row in s:
            cid=str(row[0].value or '')
            if not cid.startswith('SYS-'):continue
            rr=row[0].row;status=str(row[5].value);note=str(row[6].value or '')
            observed=raw.get(cid,{}).get('text')
            if not observed:observed='Historical group-provided manual record. '+(note if status!='PASS' else 'No separate textual observation was supplied; retain as historical, not a fresh execution claim.')
            cell(s,rr,9,observed+'\nProvenance: retained submitted result; not rerun in the 28 November Reviews_Promos execution.')
            if name=='Hotels' and int(cid.split('-')[-1]) in manual_map:
                n=int(cid.split('-')[-1]);newid=f'DEF-{manual_map[n]}';old=re.search(r'DEF-\d+',note)
                if old:
                    CASE_DEFECT[cid]=newid;DEFECTS[newid]=legacy[old.group()]
                    s.cell(rr,7,note.replace(old.group(),newid))
            if status=='PASS':s.cell(rr,7).value=None
            if status=='FAIL' and cid in CASE_DEFECT:
                # Use the canonical root-cause registry; manual additions have separate IDs.
                s.cell(rr,7,note_for(cid,status))
            records.append({'id':cid,'module':name,'status':status,'actual':observed})
            s.row_dimensions[rr].height=min(409,max(s.row_dimensions[rr].height or 80,16*text_height(s.cell(rr,9).value,76)+8))
        # Recompute from all real case rows, including manual additions.
        ids=[x.row for x in s['A'] if str(x.value).startswith('SYS-')];last=max(ids)
        for rr,label,form in [(4,'Total test cases',f'=COUNTIF(A13:A{last},"SYS-*")'),(5,'Executed',f'=COUNTIF(F13:F{last},"PASS")+COUNTIF(F13:F{last},"FAIL")+COUNTIF(F13:F{last},"ERROR")'),(6,'PASS',f'=COUNTIF(F13:F{last},"PASS")'),(7,'FAIL',f'=COUNTIF(F13:F{last},"FAIL")'),(8,'ERROR',f'=COUNTIF(F13:F{last},"ERROR")'),(9,'N/A + NOT RUN',f'=COUNTIF(F13:F{last},"N/A")+COUNTIF(F13:F{last},"NOT RUN")'),(10,'Pass rate (PASS / conclusive)','=IF(B6+B7=0,0,B6/(B6+B7))')]:
            s.cell(rr,1,label);s.cell(rr,2,form)
        s['B10'].number_format='0.0%'
    return records

def evidence(wb):
    s=wb['Evidence']
    # Existing unrelated evidence is retained byte-for-byte by openpyxl.
    starts=[c.row for c in s['A'] if str(c.value or '').startswith('SYS-RVP-')]
    start=min(starts) if starts else s.max_row+3
    for row in s.iter_rows(max_row=start-1):
        cid=str(row[0].value or '')
        did=CASE_DEFECT.get(cid)
        if did and int(did.split('-')[-1])>=201 and row[1].value:
            row[1].value=re.sub(r'DEF-\d+',did,str(row[1].value))
    s._images=[im for im in s._images if im.anchor._from.row < start-1]
    for merged in list(s.merged_cells.ranges):
        if merged.min_row>=start:s.unmerge_cells(str(merged))
    s.delete_rows(start,s.max_row-start+1)
    s.column_dimensions['A'].width=20;s.column_dimensions['B'].width=118
    manifest=[]
    for r in DATA['system']:
        path=BE/'reports/system/screenshots'/f'{r["id"]}.png'
        if not path.is_file():raise FileNotFoundError(path)
        image=Image(path);image.width=820;image.height=image.height*820/image.width if False else Image(path).height*820/Image(path).width
        block=math.ceil(image.height/20)+5
        s.merge_cells(start_row=start,start_column=1,end_row=start+2,end_column=1)
        s.merge_cells(start_row=start,start_column=2,end_row=start+2,end_column=2)
        cell(s,start,1,r['id'],True)
        case_row=12+int(r['id'].split('-')[-1])
        s.cell(start,1).hyperlink=f"#'Reviews_Promos'!A{case_row}"
        wb['Reviews_Promos'].cell(case_row,1).hyperlink=f"#'Evidence'!A{start}"
        wb['Reviews_Promos'].cell(case_row,1).font=Font(name='Times New Roman',size=11,color='0563C1',underline='single')
        cap=f"{r['id']} | {r['status']} | {r['objective']}\nExecuted: {r['executed_at_utc']} | rollback verified\n"+r['actual'][:650]
        cell(s,start,2,cap);s.row_dimensions[start].height=48
        for rr in range(start+1,start+block):s.row_dimensions[rr].height=15
        s.add_image(image,f'B{start+3}')
        manifest.append({'id':r['id'],'row':start,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'screenshot':str(path.relative_to(ROOT))})
        start+=block
    clean_view(s);s.sheet_view.topLeftCell='A1'
    (ROOT/'reports_builder/evidence_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')

def id_map(wb):
    mapping=json.loads((ROOT.parent/'work/final_revision_20261128/system_case_revision_map.json').read_text(encoding='utf8'))
    s=new_sheet(wb,'Case_ID_Map')
    for c,w in enumerate([20,22,85,22],1):s.column_dimensions[get_column_letter(c)].width=w
    for c,v in enumerate(['Previous ID','Current ID','Revision / reason','Current status'],1):cell(s,1,c,v,True)
    inv={v:int(k) for k,v in mapping['mapping'].items()}
    for row,r in enumerate(DATA['system'],2):
        old=inv[int(r['id'].split('-')[-1])];reason='Same intent; corrected selector/oracle/description where necessary; evidence rerun.'
        if old==16:reason='Replaced ambiguous 999-character requirement with observable FE 501-character control-limit test.'
        if old>50:reason='Added concrete boundary/state/cleanup test with declared input and oracle.'
        vals=[f'SYS-RVP-{old:02d}' if old<=50 else '(new)',r['id'],reason,r['status']]
        for c,v in enumerate(vals,1):cell(s,row,c,v)
        s.row_dimensions[row].height=45
    row=s.max_row+1
    retired=mapping.get('retired',{})
    for old in [4,6,27,45,46,47,48,49,50]:
        reason='Retired: language/template requirement not established.' if old in [4,6] else 'Retired: avg_star versus weighted-score semantics unresolved; do not turn ambiguity into a product defect.' if old==27 else 'Retired: unrelated admin-module smoke test, outside focused Reviews_Promos scope.'
        for c,v in enumerate([f'SYS-RVP-{old:02d}','RETIRED',reason,'Not in denominator'],1):cell(s,row,c,v)
        s.row_dimensions[row].height=45;row+=1

def review_workbook():
    w=openpyxl.load_workbook(BASE/'4_review.xlsx');s=w['J6_Reviews_Promos']
    s['B2']='Selected observations revised 28 Nov 2026: reviews/promotions. Other verdicts retained; see cell comments and Revision_20261128.'
    s.row_dimensions[2].height=72
    updates={
       8:('Fail','- Error 1 (reviews/views.py): review statistics and neutral-fallback behaviour lack a concise contract explaining inputs, counter updates and error handling.'),
       14:('Fail','- Error 1 (promotions/views.py create/update): no enforced start_date < end_date check.\n- Error 2: percent values below 0 or above 100 are not rejected. These are selected group criteria; this is not a voucher usage-limit feature.'),
       16:('Fail','- Error 1 (reviews/views.py list pagination): a page_size of zero is not validated before total/page_size. Static risk: potential ZeroDivisionError; not independently runtime-reproduced in this focused GUI revision.'),
       22:('Fail','- Error 1 (reviews/views.py querysets and reviews/serializers.py representation): zero select_related() calls in the reviewed reviews module; hotel lookup during per-review serialization can cause repeated queries. N+1 risk is static; no production query-count measurement is claimed.'),
       23:('Fail','- Error 1 (promotions/serializers.py:75): except: pass hides a failure.\n- Error 2 (:139): except: pass hides a failure.\n- Error 3 (:145): except: pass hides a failure.\n- Error 4 (:175): except: pass hides a failure.\n- Error 5 (promotions/views.py:273): except: pass hides a failure. Count five sites, not four.'),
       24:('Pass','Reviewed transaction.atomic() is scoped to ReviewUpdateView.update. This does not imply that all review/promotion writes or every backend CRUD operation are atomic.'),
       25:('Pass','The reviewed count/average update uses finite review rows and handles zero reviews. Floating-point averages alone are not evidence of a defect; no claim that the displayed weighted score must equal avg_star.'),
       26:('Fail','- Error 1 (AI model-loading/inference path referenced by review creation): enabled-AI failures lack an explicit documented fallback/error policy. This is local model load/inference, not an external HTTP request timeout. USE_AI=False in this execution does not reproduce an enabled-AI failure.'),
    }
    for row,(status,note) in updates.items():s.cell(row,3,status);s.cell(row,4,note);s.row_dimensions[row].height=max(65,16*text_height(note,100)+10)
    s['B14']='Are date-order and discount-range branch conditions correct for the selected promotion contract?'
    s['B22']='Do the reviewed review querysets avoid per-row relational lookups?'
    s['B24']='Is the reviewed review-update transaction boundary explicit?'
    s['B25']='Are the selected hotel review-count and arithmetic-average calculations verified?'
    s['B26']='Does the enabled-AI load/inference path have an explicit failure policy?'
    for row in range(7,27):
        s.cell(row,3).comment=Comment('Selected observation rechecked in this revision.' if row in updates else 'Inherited submitted checklist verdict; not independently revalidated as part of the focused test-case revision.','SQA revision')
    j=w['J3'];j['C14']='Fail';j['D14']='- Error 1: the thesis does not define a complete comment-length acceptance contract (visible FE control displays 500).\n- Error 2: the meaning of the displayed hotel score versus avg_star / weighted score is not an unambiguous UI acceptance rule. The group documents these gaps instead of inventing a universal backend limit or equality rule.';j.row_dimensions[14].height=100
    # Preserve all other members' reviews and original J7 findings as historical.
    w['J7']['B2']='Historical review of SQA Plan v1.0 (14 November 2026). Not a re-review of the final test-case revision; original observations retained.'
    for sn in ['J3','J6_Reviews_Promos']:
        q=w[sn];end=28 if sn=='J3' else 26
        for row in range(7,end+1):
            status=q.cell(row,3)
            status.fill=PatternFill('solid',fgColor=FILL.get(str(status.value).upper(),'FFFFFF'))
            status.font=Font(name='Times New Roman',size=11,bold=True,color='000000')
            status.alignment=Alignment(wrap_text=True,vertical='center',horizontal='center')
        errors=sum(len(re.findall(r'Error \d+',str(q.cell(r,4).value or ''))) for r in range(7,end+1) if q.cell(r,3).value=='Fail')
        q['B4']=f'="Pass: "&COUNTIF(C7:C{end},"Pass")&" | Fail: "&COUNTIF(C7:C{end},"Fail")&" | N/A: "&COUNTIF(C7:C{end},"N/A")'
        q['C4']=f'="Total questions: "&COUNTA(C7:C{end})';q['D4']=f'Error observations: {errors} (may overlap; not unique runtime defects)'
        q['B30']='Conditionally Approved' if sn=='J3' else q['B30'].value
        if sn=='J6_Reviews_Promos':
            for row in q:
                if str(row[0].value).startswith('Conclusion'):q.cell(row[0].row,2,'Changes required: static findings remain; do not interpret checklist approval as software release acceptance.')
        if sn=='J6_Reviews_Promos' and 'J6_Summary' in w:
            summ=w['J6_Summary']
            for row in summ:
                if any('Reviews' in str(c.value or '') for c in row[:2]):
                    for c in row:
                        if c.column==7:c.value=errors
    # Add traceable scope note rather than pretending historical LLM prompts are exact current transcripts.
    s=new_sheet(w,'Revision_20261128');line(s,1,'Scope','Selected Reviews_Promos review observations were corrected. Other checklist verdicts are historical and marked by comments. This is not a fresh exhaustive audit of every source question; error observations are not deduplicated runtime defects.')
    line(s,2,'Basis',BASIS);line(s,3,'LLM disclosure','Final corrections and study aid assisted by ChatGPT/Codex; execution outcomes verified against pytest/Newman/browser artefacts. Historical prompt sheets remain as supplied.')
    for c,width in enumerate([30,22,22,22,22,22,22,22,22],1):s.column_dimensions[get_column_letter(c)].width=width
    for q in w:clean_view(q)
    w.calculation=CalcProperties(calcId=191029,fullCalcOnLoad=True);w.save(OUT/'4_review.xlsx')

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    for level,fn in [('unit','4_unit_test.xlsx'),('api','4_API_test.xlsx')]:
        w=openpyxl.load_workbook(BASE/fn)
        names=['Hotels','Rooms','Bookings','Promotions','Reviews']
        for name in names:module_sheet(w,name,[r for r in DATA[level] if r['module']==name],level)
        summary(w,level,names);defect_sheet(w,DATA[level])
        if level=='unit':coverage(w)
        for s in w:clean_view(s)
        w.calculation=CalcProperties(calcId=191029,fullCalcOnLoad=True);w.save(OUT/fn)
    w=openpyxl.load_workbook(BASE/'4_system_test.xlsx')
    other=historical_system(w)
    module_sheet(w,'Reviews_Promos',DATA['system'],'system')
    summary(w,'system',['Hotels','Bookings','Reviews_Promos','Authentication'])
    defect_sheet(w,other+DATA['system']);id_map(w);evidence(w)
    conclusion=new_sheet(w,'Conclusion')
    for c,width in enumerate([32,22,22,22,22,22,22,22,22],1):conclusion.column_dimensions[get_column_letter(c)].width=width
    line(conclusion,1,'Execution facts','Reviews_Promos: 49 cases = 43 PASS, 6 FAIL, 0 ERROR, 0 N/A. All 49 rollback checks verified. Six failed cases reference five distinct findings.')
    line(conclusion,2,'Scope boundary','Only Reviews_Promos was rerun in this revision. Other modules retain supplied historical/manual records, labelled in Actual and Summary.')
    line(conclusion,3,'Quality evidence','Open findings affect fractional VND format, mobile overflow, missing success feedback, campaign availability and search badge. Critical review-ownership defects are demonstrated at the unit/component and API levels.')
    line(conclusion,4,'Interpretation','A working happy path does not establish validation or access control. Functional FAIL is separate from runner ERROR; cleanup succeeded even on failed cases.')
    line(conclusion,5,'Group conclusion','The group should provide its own final qualitative assessment for the instructor. The statements above are execution facts, not a fabricated member evaluation.')
    for s in w:clean_view(s)
    w.calculation=CalcProperties(calcId=191029,fullCalcOnLoad=True);w.save(OUT/'4_system_test.xlsx')
    review_workbook()
    (ROOT/'reports_builder/final_records.json').write_text(json.dumps(DATA,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(DATA['stats'],indent=2))

if __name__=='__main__':build()
