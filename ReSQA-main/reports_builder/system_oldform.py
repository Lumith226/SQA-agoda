"""4_SystemTest.xlsx in the ORIGINAL system-test form (same columns, colours and layout as before)."""
import json
from collections import OrderedDict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from defects import CASE_DEFECT, DEFECTS

F = "Times New Roman"
BLACK = Side(style="thin", color="000000")
BOX = Border(left=BLACK, right=BLACK, top=BLACK, bottom=BLACK)
WRAP = Alignment(wrap_text=True, vertical="center", horizontal="left")
CENTER = Alignment(wrap_text=True, vertical="center", horizontal="center")
STATUS = {"PASS": ("C6EFCE", "006100"), "FAIL": ("FFC7CE", "9C0006"), "ERROR": ("FFEB9C", "9C5700"), "PENDING": ("D9D9D9", "404040")}
COLUMNS = [("Test ID", 14), ("Test Objective", 30), ("Test Steps", 42), ("Input Data", 30), ("Expected Results", 44),
           ("Test Status", 12), ("Note (only for FAIL / ERROR / PENDING: what is wrong or why pending)", 50),
           ("Technical Black-Box Technique & Standard Ref", 30)]

FUNCTIONS = OrderedDict([
    ("Hotels", ("SYS-HTL", "F1", "Function 1: Hotel & Room Search, Hotel / Room Detail (agoda-fe)")),
    ("Bookings", ("SYS-BKG", "F2", "Function 2: Booking - room selection, contact details and booking summary")),
    ("Payments", ("SYS-PAY", "F3", "Function 3: Payment - Stripe online / pay at hotel and payment administration")),
    ("Reviews_Promos", ("SYS-RVP", "F4", "Function 4: Customer Reviews and Promotions (client + admin)")),
    ("Authentication", ("SYS-AUTH", "F5", "Function 5: Authentication & User Accounts (login, register, logout, roles)")),
])

PRECONDITION = ("Precondition: agoda-be (localhost:8000), agoda-fe (localhost:3000) and agoda-admin (localhost:5173) are running on the "
                "seed data (python manage.py seed): 10 cities, 30 hotels (3 per city). Example used below: 'Grand Palace Hotel Hà Nội' with "
                "Phòng Tiêu chuẩn 800.000 ₫ (promotion 'Giảm 10% đặt phòng'), Phòng Deluxe 1.400.000 ₫, Phòng Gia đình 2.200.000 ₫. "
                "Accounts: customer, owner, staff, admin, ... - password 123456. Every case runs in a fresh Chromium window (1366x900) "
                "and the database is restored to its pre-test state afterwards. Case-specific preconditions are written as the first step. "
                "Evidence: screenshots/<Test ID>.png (failed cases are also shown in the Evidence sheet).")

SECTIONS = [
    ("I. General Interface (GUI Inspection & Validation — Appendix D: Table D.1 & Table D.2)", lambda t: "Appendix D" in t),
    ("II. Validate Fields' Data, Buttons, Links (EP, BVA & Appendix F)",
     lambda t: any(k in t for k in ("Appendix F", "EP", "BVA", "Equivalence", "Negative"))),
    ("III. Core Functional Business Logic (Use Case, Decision Table, State Transition)",
     lambda t: not any(k in t for k in ("Non-functional", "Security", "Smoke"))),
    ("IV. Non-functional, Security and Smoke checks (McCall Efficiency / Integrity)", lambda t: True),
]


def cell(ws, r, c, value, *, bold=False, italic=False, size=10, color="000000", fill=None, align=WRAP, border=True):
    x = ws.cell(r, c, value)
    x.font = Font(name=F, size=size, bold=bold, italic=italic, color=color)
    x.alignment = align
    if fill:
        x.fill = PatternFill("solid", fgColor=fill)
    if border:
        x.border = BOX
    return x


def band(ws, r, text, fill, *, italic=False, height=22.1, size=11, ncol=8):
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncol)
    for c in range(1, ncol + 1):
        ws.cell(r, c).fill = PatternFill("solid", fgColor=fill)
        ws.cell(r, c).border = BOX
    cell(ws, r, 1, text, bold=True, italic=italic, size=size, fill=fill)
    ws.row_dimensions[r].height = height


def note_for(cid, r):
    if r.get("status") == "PASS":
        return ""
    d = CASE_DEFECT.get(cid)
    observed = (r.get("text") or r.get("error") or "").split(" | Evidence")[0]
    if d:
        sev, title, cause = DEFECTS[d]
        return f"[FAIL - Defect {d} | {sev}]: {title}. Observed: {observed}. Root cause: {cause}. Evidence: screenshots/{cid}.png"
    return f"[{r.get('status', 'PENDING')}]: {observed}"


def function_sheet(wb, name, prefix, title, results):
    ws = wb.create_sheet(name)
    for i, (label, width) in enumerate(COLUMNS, 1):
        ws.column_dimensions[chr(64 + i)].width = width
        cell(ws, 1, i, label, bold=True, size=11, fill="9BC2E6", align=CENTER)
    ws.row_dimensions[1].height = 31.95
    band(ws, 2, title, "FFFF00", height=26, size=12)
    ws.merge_cells("A3:B3")
    cell(ws, 3, 1, "SUMMARY RESULT", bold=True, size=9, fill="9BC2E6", align=CENTER)
    rng = "$F$13:$F$400"
    rows = [("Total test cases", f'=COUNTIF({rng},"PASS")+COUNTIF({rng},"FAIL")+COUNTIF({rng},"ERROR")+COUNTIF({rng},"PENDING")'),
            ("Tested (executed)", f'=COUNTIF({rng},"PASS")+COUNTIF({rng},"FAIL")+COUNTIF({rng},"ERROR")'),
            ("PASS", f'=COUNTIF({rng},"PASS")'), ("FAIL", f'=COUNTIF({rng},"FAIL")'), ("ERROR", f'=COUNTIF({rng},"ERROR")'),
            ("PENDING", f'=COUNTIF({rng},"PENDING")'), ("Pass rate (%)", "=IF(B5>0,ROUND(B6/B5*100,1),0)")]
    for i, (label, formula) in enumerate(rows):
        cell(ws, 4 + i, 1, label, bold=True, size=9, align=Alignment(horizontal="left", vertical="center"))
        cell(ws, 4 + i, 2, formula, bold=True, size=9, align=CENTER)
    band(ws, 11, PRECONDITION, "C6E0B4", height=78, size=11)
    ws.cell(11, 1).font = Font(name=F, size=11)
    ws.row_dimensions[12].height = 5.95


    cases = [(cid, r) for cid, r in sorted(results.items()) if cid.startswith(prefix + "-")]
    grouped = OrderedDict((s[0], {"client": [], "admin": []}) for s in SECTIONS)
    for cid, r in cases:
        tech = r["technique"]
        sec = next(name for name, test in SECTIONS if test(tech))
        where = "admin" if ("agoda-admin" in r["steps"] or "Admin " in r["steps"] or "admin" in r["title"].lower()) else "client"
        grouped[sec][where].append((cid, r))
    row, sec_no = 13, 0
    for sec_name, parts in grouped.items():
        if not parts["client"] and not parts["admin"]:
            continue
        sec_no += 1
        roman = ["I", "II", "III", "IV"][sec_no - 1]
        band(ws, row, f"{roman}. {sec_name.split('. ', 1)[1]}", "FFE699", italic=True)
        row += 1
        sub_no = 0
        for where, label in (("client", "Client website (agoda-fe)"), ("admin", "Admin portal (agoda-admin)")):
            if not parts[where]:
                continue
            sub_no += 1
            band(ws, row, f"{sec_no}.{sub_no}. {label}", "F8CBAD")
            row += 1
            for cid, r in parts[where]:
                status = r.get("status", "PENDING")
                fill, font_color = STATUS[status]
                cell(ws, row, 1, cid, bold=True, fill="E2EFDA", align=CENTER)
                cell(ws, row, 2, r["title"])
                cell(ws, row, 3, r["steps"])
                cell(ws, row, 4, r["data"])
                cell(ws, row, 5, r["expected"])
                cell(ws, row, 6, status, bold=True, color=font_color, fill=fill, align=CENTER)
                note = note_for(cid, r)
                cell(ws, row, 7, note)
                cell(ws, row, 8, r["technique"], italic=True, size=9, color="1F4E78")
                vals = (cid, r["title"], r["steps"], r["data"], r["expected"], status, note, r["technique"])
                lines = max(
                    sum(max(1, (len(p) + max(1, int(w * 0.82)) - 1) // max(1, int(w * 0.82))) for p in str(v or "").split("\n"))
                    for v, (_, w) in zip(vals, COLUMNS)
                )
                ws.row_dimensions[row].height = max(45, 16 * lines + 10)
                row += 1
    return ws


def conclusion_sheet(wb, results):
    ws = wb.create_sheet("Conclusion")
    for col, w in zip("ABCDEFGHIJ", [12, 30, 26, 15, 15, 14, 18, 32, 20, 20]):
        ws.column_dimensions[col].width = w
    ws.merge_cells("A1:J1")
    cell(ws, 1, 1, "SECTION 5 & 6: SYSTEM TESTING EXECUTION SUMMARY AND CONCLUSION", bold=True, size=14, color="FFFFFF", fill="1F4E78", align=CENTER)
    ws.row_dimensions[1].height = 30
    ws.merge_cells("A2:J2")
    cell(ws, 2, 1, "Application Under Test: Agoda Online Travel Booking (agoda-fe, agoda-admin, agoda-be) | Automated black-box execution "
                    "with Playwright (Chromium) | Test cases: 50 per function, 250 in total", italic=True, fill="EDEDED")
    ws.merge_cells("A4:J4")
    cell(ws, 4, 1, "1. QUANTITATIVE TEST EXECUTION SUMMARY PER FUNCTION / FEATURE", bold=True, size=12, fill="D9E1F2")
    heads = ["Feature ID", "Function / Feature Name (Sheet)", "Scope Status", "Total Planned TCs", "Total Executed (Tested)",
             "Passed (PASS)", "Failed (FAIL)", "Errors / Crashes (ERROR)", "Pending (PENDING)", "Pass Rate (%)"]
    for i, h in enumerate(heads, 1):
        cell(ws, 5, i, h, bold=True, fill="9BC2E6", align=CENTER)
    r = 6
    for n, (sheet, (prefix, fid, title)) in enumerate(FUNCTIONS.items(), 1):
        vals = [fid, f"{title.split(': ', 1)[1]} ({sheet})", f"TESTED ({n}/5)", f"=F{r}+G{r}+H{r}+I{r}", f"=F{r}+G{r}+H{r}"]
        vals += [f'=COUNTIF({sheet}!F13:F400, "{s}")' for s in ("PASS", "FAIL", "ERROR", "PENDING")] + [f"=IF(E{r}>0, F{r}/E{r}, 0)"]
        for i, v in enumerate(vals, 1):
            cell(ws, r, i, v, align=CENTER if i != 2 else WRAP)
        ws.cell(r, 10).number_format = "0.0%"
        r += 1
    for fid, name, status in (("F6", "Flights, Airlines & Airports", "NOT TESTED (1/2)"), ("F7", "Car Rental & Activity Tours", "NOT TESTED (2/2)")):
        for i, v in enumerate([fid, name, status, 0, 0, 0, 0, 0, 0, 0], 1):
            cell(ws, r, i, v, fill="F2F2F2", align=CENTER if i != 2 else WRAP)
        r += 1
    total = [("TOTAL"), "All 5 tested functions", "5/7 Tested", "=SUM(D6:D10)", "=SUM(E6:E10)", "=SUM(F6:F10)", "=SUM(G6:G10)",
             "=SUM(H6:H10)", "=SUM(I6:I10)", "=IF(E13>0, F13/E13, 0)"]
    for i, v in enumerate(total, 1):
        cell(ws, 13, i, v, bold=True, fill="FFF2CC", align=CENTER if i != 2 else WRAP)
    ws.cell(13, 10).number_format = "0.0%"

    ws.merge_cells("A15:J15")
    cell(ws, 15, 1, "2. DETAILED EVALUATION, ROOT-CAUSE ANALYSIS AND QUALITY VERDICT", bold=True, size=12, fill="D9E1F2")
    for i, h in enumerate(["Feature ID", "Function / Feature", "Techniques Applied", "Critical / Blocker Bugs", "Major Bugs",
                           "Minor Bugs", "Quality Verdict", "Detailed Evaluation, Defect Root-Cause Analysis"], 1):
        cell(ws, 16, i, h, bold=True, fill="9BC2E6", align=CENTER)
    ws.merge_cells("H16:J16")
    r, all_defects = 17, set()
    for sheet, (prefix, fid, title) in FUNCTIONS.items():
        cases = {k: v for k, v in results.items() if k.startswith(prefix + "-")}
        fails = [k for k, v in cases.items() if v.get("status") == "FAIL"]
        defs = sorted({CASE_DEFECT[k] for k in fails if k in CASE_DEFECT}, key=lambda d: int(d[4:]))
        all_defects.update(defs)
        sev = {s: sum(1 for d in defs if DEFECTS[d][0] == s) for s in ("Critical", "Major", "Minor")}
        verdict = ("REJECTED\n(Critical defects)" if sev["Critical"] else
                   "NEEDS WORK\n(Conditionally Rejected)" if sev["Major"] else "ACCEPTED\n(minor issues only)")
        techniques = ", ".join(sorted({v["technique"].split(" (")[0].split(" +")[0] for v in cases.values()}))[:180]
        top = [f"{d}: {DEFECTS[d][1]}" for d in defs if DEFECTS[d][0] in ("Critical", "Major")][:5]
        passed = sum(1 for v in cases.values() if v.get("status") == "PASS")
        text = (f"• Quantitative: {len(cases)} executed, {passed} PASS, {len(fails)} FAIL ({passed / len(cases):.0%} pass rate).\n"
                f"• Distinct defects: {len(defs)} ({sev['Critical']} critical, {sev['Major']} major, {sev['Minor']} minor).\n"
                "• Most important: " + ("; ".join(top) if top else "none above Minor") + ".")
        vals = [fid, f"{sheet}\n({title.split(': ', 1)[1][:40]})", techniques, sev["Critical"], sev["Major"], sev["Minor"], verdict, text]
        for i, v in enumerate(vals, 1):
            cell(ws, r, i, v, align=CENTER if i in (1, 4, 5, 6, 7) else WRAP,
                 fill="FFC7CE" if i == 7 and "REJECTED" in verdict or (i == 7 and "NEEDS" in verdict) else None)
        ws.merge_cells(start_row=r, start_column=8, end_row=r, end_column=10)
        ws.row_dimensions[r].height = 120
        r += 1
    vals = ["TOTAL", "Defects across the 5 tested functions", "Black-box + GUI (App. D) + Negative (App. F) + NFR",
            "=SUM(D17:D21)", "=SUM(E17:E21)", "=SUM(F17:F21)", f"{len(all_defects)} distinct defects",
            "Overall: the system is NOT ready for release. The booking flow is blocked in the GUI (DEF-21), access control is missing "
            "(DEF-78, DEF-80), the customer is charged the price before discount (DEF-38). Login, registration validation, contact-form "
            "validation, pay-at-hotel confirmation and promotion display work. Fix Critical/Major defects, then re-run this suite."]
    for i, v in enumerate(vals, 1):
        cell(ws, r, i, v, bold=True, fill="FFF2CC", align=CENTER if i in (1, 4, 5, 6, 7) else WRAP)
    ws.merge_cells(start_row=r, start_column=8, end_row=r, end_column=10)
    ws.row_dimensions[r].height = 90


def defects_and_evidence(wb, results, shots):
    ws = wb.create_sheet("Defects")
    for col, w in zip("ABCDE", [10, 10, 55, 60, 40]):
        ws.column_dimensions[col].width = w
    for i, h in enumerate(["Defect ID", "Severity", "Description", "Root cause (location)", "Failing test cases"], 1):
        cell(ws, 1, i, h, bold=True, size=11, fill="9BC2E6", align=CENTER)
    used = OrderedDict()
    for cid, r in sorted(results.items()):
        if r.get("status") == "FAIL" and cid in CASE_DEFECT:
            used.setdefault(CASE_DEFECT[cid], []).append(cid)
    for n, (d, cases) in enumerate(sorted(used.items(), key=lambda kv: int(kv[0][4:])), 2):
        sev, title, cause = DEFECTS[d]
        for i, v in enumerate([d, sev, title, cause, ", ".join(cases)], 1):
            cell(ws, n, i, v, bold=i == 1, fill="FFC7CE" if i == 2 and sev == "Critical" else None)
    ev = wb.create_sheet("Evidence")
    ev.column_dimensions["A"].width = 14
    ev.column_dimensions["B"].width = 100
    cell(ev, 1, 1, "Test ID", bold=True, fill="9BC2E6", align=CENTER)
    cell(ev, 1, 2, "Screenshot of the failed case (all 250 screenshots: agoda-be/reports/system/screenshots/<ID>.png)",
         bold=True, fill="9BC2E6", align=CENTER)
    row = 2
    for cid, r in sorted(results.items()):
        if r.get("status") == "FAIL" and (shots / f"{cid}.png").exists():
            cell(ev, row, 1, cid, bold=True, fill="E2EFDA", align=CENTER)
            cell(ev, row, 2, (r.get("text") or r.get("error") or "")[:250])
            img = XLImage(str(shots / f"{cid}.png"))
            img.width, img.height = 683, 450
            ev.add_image(img, f"B{row + 1}")
            row += 25


def build(results_path: Path, shots: Path) -> Workbook:
    results = json.loads(results_path.read_text(encoding="utf-8"))
    wb = Workbook()
    wb.remove(wb.active)
    for sheet, (prefix, fid, title) in FUNCTIONS.items():
        function_sheet(wb, sheet, prefix, title, results)
    conclusion_sheet(wb, results)
    defects_and_evidence(wb, results, shots)
    return wb


def generic_sheet(wb, name, title, columns, precondition, rows, status_col):
    """Unit / API module sheet in the same original form (no frozen panes). Returns the summary top row (4)."""
    ws = wb.create_sheet(name)
    n = len(columns)
    for i, (label, width) in enumerate(columns, 1):
        ws.column_dimensions[chr(64 + i)].width = width
        cell(ws, 1, i, label, bold=True, size=11, fill="9BC2E6", align=CENTER)
    ws.row_dimensions[1].height = 31.95
    band(ws, 2, title, "FFFF00", height=26, size=12, ncol=n)
    ws.merge_cells("A3:B3")
    cell(ws, 3, 1, "SUMMARY RESULT", bold=True, size=9, fill="9BC2E6", align=CENTER)
    col = chr(64 + status_col)
    rng = f"${col}$13:${col}$400"
    summary = [("Total test cases", f'=COUNTA($A$13:$A$400)'),
               ("Executed", f'=COUNTIF({rng},"PASS")+COUNTIF({rng},"FAIL")+COUNTIF({rng},"ERROR")'),
               ("PASS", f'=COUNTIF({rng},"PASS")'), ("FAIL", f'=COUNTIF({rng},"FAIL")'), ("ERROR", f'=COUNTIF({rng},"ERROR")'),
               ("NOT RUN", f'=COUNTIF({rng},"NOT RUN")'), ("Pass rate", "=IF(B5=0,0,B6/B5)")]
    for i, (label, formula) in enumerate(summary):
        cell(ws, 4 + i, 1, label, bold=True, size=9, align=Alignment(horizontal="left", vertical="center"))
        cell(ws, 4 + i, 2, formula, bold=True, size=9, align=CENTER)
    ws.cell(10, 2).number_format = "0.0%"
    band(ws, 11, "Precondition: " + precondition, "C6E0B4", height=max(45, 15 * (1 + len(precondition) // 170)), size=11, ncol=n)
    ws.cell(11, 1).font = Font(name=F, size=11)
    ws.row_dimensions[12].height = 5.95
    r = 13
    for values in rows:
        for i, v in enumerate(values, 1):
            if i == 1:
                cell(ws, r, i, v, bold=True, fill="E2EFDA", align=CENTER)
            elif i == status_col:
                fill, color = STATUS.get(v, STATUS["PENDING"])
                cell(ws, r, i, v, bold=True, color=color, fill=fill, align=CENTER)
            elif i == n:
                cell(ws, r, i, v, italic=True, size=9, color="1F4E78")
            else:
                cell(ws, r, i, v)
        longest = max(len(str(v)) for v in values)
        ws.row_dimensions[r].height = min(300, max(40, 13 * (1 + longest // 42)))
        r += 1
    return ws, 4
