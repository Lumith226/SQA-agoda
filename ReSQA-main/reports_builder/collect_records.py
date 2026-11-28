"""Normalize native run artefacts. This module never predicts or changes outcomes."""
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET
import importlib.util
import json
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
BE=ROOT/'agoda-be'
sys.path[:0]=[str(Path(__file__).parent),str(ROOT/'api-tests')]
from unit_meta import UNIT_META
from build_collection import CASES as API_CASES
from defects import DEFECTS, CASE_DEFECT

def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))

def counts(records):
    values=Counter(r['status'] for r in records)
    conclusive=values['PASS']+values['FAIL']
    return {'total':len(records),'pass':values['PASS'],'fail':values['FAIL'],'error':values['ERROR'],'na':values['N/A'],'not_run':values['NOT RUN'],
            'executed':values['PASS']+values['FAIL']+values['ERROR'],'conclusive':conclusive,'pass_rate':values['PASS']/conclusive if conclusive else 0}

def collect():
    unit=[];meta=load(BE/'reports/unit/cases_meta.json');responses=load(BE/'reports/unit/responses.json');observations=load(BE/'reports/unit/db_after.json')
    objectives={}
    for path in (BE/'tests/unit').glob('test_*.py'):
        for cid,objective in re.findall(r'# Test Case ID: (UT-[A-Z]+-\d+)\n\s+# Objective: (.+)',path.read_text(encoding='utf-8')):objectives[cid]=objective
    modules={'HTL':'Hotels','ROM':'Rooms','BKG':'Bookings','PRM':'Promotions','REV':'Reviews'}
    for t in ET.parse(BE/'reports/unit/junit.xml').getroot().iter('testcase'):
        name=t.get('name');match=re.search(r'\[(UT-[A-Z]+-\d+)\]',name)
        if match:cid=match.group(1);key=cid
        else:
            match=re.match(r'test_ut_([a-z]+)_(\d+)',name)
            if not match:raise ValueError('Missing unit case ID: '+name)
            cid=f'UT-{match.group(1).upper()}-{int(match.group(2)):02d}';key=name
        module=modules.get(cid.split('-')[1])
        if not module:continue
        error=t.find('error');failure=t.find('failure');skip=t.find('skipped')
        status='ERROR' if error is not None else 'FAIL' if failure is not None else 'N/A' if skip is not None else 'PASS'
        spec=UNIT_META.get(cid)
        if spec:inp,expected,tech,pre=spec
        else:
            m=meta[cid];inp,expected,tech=m['input'],m['expected'],m['technique'];pre='Isolated pytest DB; fixtures declared by the target test.'
        calls=responses.get(key,[])
        actual='\n'.join(f"{c['request']} -> HTTP {c['status']}; body={json.dumps(c['body'],ensure_ascii=False)[:450]}" for c in calls)
        observed=observations.get(key,{})
        if observed:actual+=("\n" if actual else '')+'DB observation: '+json.dumps(observed,ensure_ascii=False,default=str)[:1300]
        if not actual:actual='The target method/serializer assertions and the declared CheckDB checks completed; see native test and rollback records.'
        message=(error if error is not None else failure).get('message','') if error is not None or failure is not None else ''
        if message:actual+='\nFailed assertion: '+message[:650]
        unit.append({'id':cid,'module':module,'objective':objectives.get(cid,meta.get(cid,{}).get('objective',name)),
                     'input':inp,'expected':expected,'technique':tech,'precondition':pre,'actual':actual,'status':status,
                     'message':message,'target':t.get('classname','').replace('.','/')+'.py::'+name,'method':'model/serializer/component test'})
    api=[];api_results=load(ROOT/'api-tests/reports/case_results.json')
    native=load(ROOT/'api-tests/reports/newman.json')['run']['executions']
    native_bodies={}
    for execution in native:
        name=execution['item']['name'];match=re.search(r'\[(API-[A-Z]+-\d+)\]',name)
        if not match or (' S' not in name and 'CHECKDB' not in name):continue
        stream=execution.get('response',{}).get('stream',{})
        body=bytes(stream.get('data',[])).decode('utf-8',errors='replace') if isinstance(stream,dict) else str(stream)
        # Login/token setup is intentionally excluded from the published observation.
        limit=600 if 'CHECKDB' in name else 220
        body=' '.join(body.split())
        native_bodies.setdefault(match.group(1),[]).append(name.split('] ',1)[-1]+': '+body[:limit]+(' [excerpt; see native Newman JSON]' if len(body)>limit else ''))
    for c in API_CASES:
        r=api_results[c['id']]
        request_text='\n'.join(f"S{n:02d}: {s['method']} {s['url']}; actor={s.get('auth') or 'anonymous'}" for n,s in enumerate(c['steps'],1))
        inputs='\n'.join(json.dumps(s.get('body',{}),ensure_ascii=False) for s in c['steps'] if s.get('body') is not None) or request_text
        actual='; '.join(f"{s['name']} -> HTTP {s['status']}" for s in r['requests'] if ' S' in s['name'])
        actual+=f"\nAssertions={r['assertions']}; CheckDB/rollback={r['rollback_ok']}"
        actual+='\n'+'\n'.join(native_bodies.get(c['id'],[]))
        if r['failures']:actual+='\n'+'\n'.join(f['assertion']+': '+f['message'] for f in r['failures'])
        api.append({'id':c['id'],'module':c['module'],'objective':c['title'],'input':inputs,'expected':c['expected'],'technique':c['technique'],
                    'steps':'BEFORE: snapshot DB\n'+request_text+'\nCHECKDB: '+c['checkdb']['sql']+'\nROLLBACK: restore and compare BEFORE tables',
                    'actual':actual,'status':r['status'],'message':' | '.join(f['message'] for f in r['failures']),
                    'target':'\n'.join(s['method']+' '+s['url'].replace('{{base}}','') for s in c['steps']),'rollback_ok':r['rollback_ok']})
    raw_system=load(BE/'reports/system/results.json')
    system=[{'id':cid,'module':'Reviews_Promos','objective':r['title'],'input':r['data'],'expected':r['expected'],'technique':r['technique'],
             'steps':r['steps'],'actual':r.get('text') or r.get('reason') or r.get('error',''),'status':r['status'],
             'message':r.get('error',''),'rollback_ok':r.get('rollback_ok'),'screenshot':r.get('screenshot',f'screenshots/{cid}.png'),
             'executed_at_utc':r.get('executed_at_utc')} for cid,r in raw_system.items() if cid.startswith('SYS-RVP-')]
    for values in [unit,api,system]:values.sort(key=lambda r:r['id'])
    revised_techniques={'UT-PRM-10':'Decision rule (positive amount caps percent result)',
                        'UT-PRM-20':'EP (invalid negative percent)',
                        'UT-PRM-50':'Decision rule (percent result below amount cap)',
                        'API-PRM-28':'EP (invalid negative percent)'}
    for values in [unit,api]:
        for record in values:
            record['technique']=revised_techniques.get(record['id'],record['technique'])
    coverage=load(BE/'reports/unit/coverage.json')
    rollback=load(BE/'reports/unit/rollback_audit.json')
    result={'unit':unit,'api':api,'system':system,'coverage':coverage,'stats':{k:counts(v) for k,v in [('unit',unit),('api',api),('system',system)]},
            'modules':{},'rollback':{'unit':{'total':len(rollback),'verified':sum(r['rollback_ok'] is True for r in rollback)},
                                   'api':{'total':len(api),'verified':sum(r['rollback_ok'] is True for r in api)},
                                   'system':{'total':len(system),'verified':sum(r['rollback_ok'] is True for r in system)}}}
    for level,values in [('unit',unit),('api',api),('system',system)]:
        result['modules'][level]={m:counts([r for r in values if r['module']==m]) for m in sorted({r['module'] for r in values})}
    if {r['id'] for r in system}!={f'SYS-RVP-{n:02d}' for n in range(1,50)}:raise ValueError('Focused system IDs are not sequential 01–49')
    if len(unit)!=228 or len(api)!=214:raise ValueError('Unexpected published unit/API scope')
    if any(v['verified']!=v['total'] for v in result['rollback'].values()):raise ValueError('Rollback verification incomplete')
    return result

if __name__=='__main__':
    result=collect()
    out=ROOT/'reports_builder/final_records.json'
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'stats':result['stats'],'modules':result['modules'],'rollback':result['rollback']},ensure_ascii=False))
