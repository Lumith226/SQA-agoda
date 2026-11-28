"""Execute the published scope; verify per-case rollback and restore the suite DB."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request

HERE=Path(__file__).resolve().parent
DB=Path(os.environ.get("SQA_DB_PATH",str(HERE.parent/"agoda-be/db.sqlite3"))).resolve()
REPORTS=HERE/"reports"

def copy_db(source,target):
    with sqlite3.connect(source,timeout=30) as a,sqlite3.connect(target,timeout=30) as b:a.backup(b)

def hashes(path):
    with sqlite3.connect(path) as connection:
        names=[r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return {name:hashlib.sha256(repr(connection.execute('SELECT * FROM "'+name+'" ORDER BY rowid').fetchall()).encode()).hexdigest() for name in names}

def main():
    REPORTS.mkdir(exist_ok=True)
    subprocess.run([sys.executable,str(HERE/"build_collection.py")],cwd=HERE,check=True)
    collection=json.loads((HERE/"Agoda_API_Tests.postman_collection.json").read_text(encoding="utf-8"))
    port=int(os.environ.get("SQA_HELPER_PORT","8765"))
    for variable in collection["variable"]:
        if variable["key"]=="base":variable["value"]=os.environ.get("SQA_API_BASE","http://localhost:8000")
        if variable["key"]=="helper":variable["value"]=f"http://127.0.0.1:{port}"
    staged=REPORTS/"executed_collection.json"
    staged.write_text(json.dumps(collection,ensure_ascii=False,indent=2),encoding="utf-8")
    expected_ids={case["name"].split(" - ",1)[0] for module in collection["item"] if not module["name"].startswith("00 SETUP") for case in module["item"]}
    newman_js=Path(os.environ.get("SQA_NEWMAN_JS",str(HERE/"node_modules/newman/bin/newman.js")))
    if not newman_js.exists():raise RuntimeError("Install dependencies first: cd api-tests && npm ci")
    before=REPORTS/"db_before_run.sqlite3"
    copy_db(DB,before);baseline=hashes(before)
    helper_log=(REPORTS/"helper.log").open("w",encoding="utf-8")
    helper=subprocess.Popen([sys.executable,"-u",str(HERE/"db_helper.py"),str(DB)],cwd=HERE,stdout=helper_log,stderr=subprocess.STDOUT)
    try:
        for attempt in range(60):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/query?sql=SELECT%201",timeout=1).close();break
            except OSError:
                if helper.poll() is not None:raise RuntimeError("DB helper failed; check port and helper.log")
                time.sleep(.2)
        else:raise RuntimeError("DB helper not ready")
        command=[shutil.which("node") or "node",str(newman_js),"run",str(staged),"--reporters","cli,json,junit",
                 "--reporter-json-export",str(REPORTS/"newman.json"),"--reporter-junit-export",str(REPORTS/"newman.xml"),"--timeout-request","15000"]
        with (REPORTS/"execution.log").open("w",encoding="utf-8") as log:
            result=subprocess.run(command,cwd=HERE,stdout=log,stderr=subprocess.STDOUT)
    finally:
        helper.terminate();helper.wait(timeout=10);helper_log.close()
        copy_db(before,DB);restored=hashes(DB)==baseline
        (REPORTS/"suite_rollback.json").write_text(json.dumps({"restored":restored,"tables_compared":len(baseline)}),encoding="utf-8")
    report=json.loads((REPORTS/"newman.json").read_text(encoding="utf-8"));cases={}
    for execution in report["run"]["executions"]:
        match=re.search(r"API-[A-Z]+-\d+",execution["item"]["name"])
        if not match:continue
        case=cases.setdefault(match.group(),{"failures":[],"rollback_ok":None,"requests":[],"assertions":0})
        case["requests"].append({"name":execution["item"]["name"],"status":(execution.get("response") or {}).get("code")})
        if execution.get("requestError"):case["failures"].append({"assertion":"request error","message":str(execution["requestError"])})
        for assertion in execution.get("assertions",[]):
            case["assertions"]+=1
            if assertion.get("error"):case["failures"].append({"assertion":assertion["assertion"],"message":assertion["error"].get("message","")})
            if "ROLLBACK:" in assertion["assertion"]:case["rollback_ok"]=not bool(assertion.get("error"))
        case["status"]="FAIL" if case["failures"] else "PASS"
    if set(cases)!=expected_ids:raise RuntimeError("Executed IDs differ from the published collection")
    if not restored or any(c["rollback_ok"] is not True for c in cases.values()):raise RuntimeError("A rollback was not verified")
    (REPORTS/"case_results.json").write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Executed {len(cases)} cases; per-case and suite rollback verified; log={REPORTS/'execution.log'}")
    return result.returncode

if __name__=="__main__":raise SystemExit(main())
