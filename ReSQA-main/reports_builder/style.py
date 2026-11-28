"""One visual style shared by 4_UnitTest.xlsx, 4_API_Test.xlsx and 4_SystemTest.xlsx."""
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

FONT = "Times New Roman"
NAVY, BLUE, LIGHT, GREY = "1F3864", "2F5597", "D9E2F3", "F2F2F2"
thin = Side(style="thin", color="8EA9DB")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)

STATUS_FILL = {"PASS": "C6EFCE", "FAIL": "FFC7CE", "ERROR": "FFEB9C", "PENDING": "D9D9D9"}

# Same 10 columns in every module sheet of every workbook
CASE_COLUMNS = [("Test Case ID", 14), ("Test Objective", 30), ("Test Steps", 42),
                ("Input Data", 28), ("Expected Result", 38), ("Actual Result", 40), ("Status", 10),
                ("Note (FAIL / ERROR only)", 40), ("Technique / Reference", 24)]


def title(ws, text, subtitle=None, width=10):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=width)
    c = ws.cell(1, 1, text)
    c.font = Font(name=FONT, size=16, bold=True, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor=NAVY)
    c.alignment = CENTER
    ws.row_dimensions[1].height = 30
    if subtitle:
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=width)
        s = ws.cell(2, 1, subtitle)
        s.font = Font(name=FONT, size=11, italic=True, color=NAVY)
        s.alignment = CENTER
    return 4


def section(ws, row, text, width=10):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=width)
    c = ws.cell(row, 1, text)
    c.font = Font(name=FONT, size=12, bold=True, color="FFFFFF")
    c.fill = PatternFill("solid", fgColor=BLUE)
    c.alignment = Alignment(vertical="center")
    ws.row_dimensions[row].height = 20
    return row + 1


def header_row(ws, row, labels):
    for col, label in enumerate(labels, 1):
        c = ws.cell(row, col, label)
        c.font = Font(name=FONT, size=11, bold=True, color=NAVY)
        c.fill = PatternFill("solid", fgColor=LIGHT)
        c.border = BORDER
        c.alignment = CENTER
    return row + 1


def data_row(ws, row, values, bold_first=False, fill=None):
    for col, value in enumerate(values, 1):
        c = ws.cell(row, col, value)
        c.font = Font(name=FONT, size=11, bold=bold_first and col == 1)
        c.border = BORDER
        c.alignment = WRAP
        if fill:
            c.fill = PatternFill("solid", fgColor=fill)
    return row + 1


def kv_block(ws, row, pairs, key_width=1, span=10):
    """Key / value lines (key in col A, value merged across the rest)."""
    for key, value in pairs:
        k = ws.cell(row, 1, key)
        k.font = Font(name=FONT, size=11, bold=True, color=NAVY)
        k.fill = PatternFill("solid", fgColor=GREY)
        k.border = BORDER
        k.alignment = WRAP
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=span)
        v = ws.cell(row, 2, value)
        v.font = Font(name=FONT, size=11)
        v.alignment = WRAP
        v.border = BORDER
        ws.row_dimensions[row].height = max(18, 15 * (1 + len(str(value)) // 140))
        row += 1
    return row


def widths(ws, cols):
    for i, w in enumerate(cols, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def status_colors(ws, cell_range):
    for status, color in STATUS_FILL.items():
        ws.conditional_formatting.add(cell_range, CellIsRule(operator="equal", formula=[f'"{status}"'],
                                                             fill=PatternFill("solid", fgColor=color),
                                                             font=Font(name=FONT, bold=True)))


def module_sheet(wb, name, heading, scope_note, cases, precondition=""):
    """cases: list of dicts with keys matching CASE_COLUMNS order (id..technique)."""
    ws = wb.create_sheet(name)
    widths(ws, [w for _, w in CASE_COLUMNS])
    row = title(ws, heading, scope_note)
    row = section(ws, row, "SUMMARY RESULT")
    first, last = 0, 0  # filled below
    summary_top = row
    labels = ["Total test cases", "Executed", "PASS", "FAIL", "ERROR", "PENDING", "Pass rate"]
    row += len(labels) + 1
    if precondition:  # one precondition for the whole sheet, written above the table
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=len(CASE_COLUMNS))
        c = ws.cell(row, 1, "Precondition: " + precondition)
        c.font = Font(name=FONT, size=11)
        c.fill = PatternFill("solid", fgColor="C6E0B4")
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[row].height = max(30, 15 * (1 + len(precondition) // 160))
        row += 2
    row = section(ws, row, "TEST CASES")
    row = header_row(ws, row, [c for c, _ in CASE_COLUMNS])
    ws.freeze_panes = ws.cell(row, 2)
    first = row
    for case in cases:
        row = data_row(ws, row, [case["id"], case["objective"], case["steps"], case["input"],
                                 case["expected"], case["actual"], case["status"], case["note"], case["technique"]],
                       bold_first=True)
        ws.cell(row - 1, 7).alignment = CENTER
    last = row - 1
    rng = f"G{first}:G{last}"
    formulas = [f"=COUNTA(A{first}:A{last})", f"=COUNTIF({rng},\"PASS\")+COUNTIF({rng},\"FAIL\")+COUNTIF({rng},\"ERROR\")",
                f"=COUNTIF({rng},\"PASS\")", f"=COUNTIF({rng},\"FAIL\")", f"=COUNTIF({rng},\"ERROR\")",
                f"=COUNTIF({rng},\"PENDING\")", f"=IF(B{summary_top}=0,0,B{summary_top + 2}/B{summary_top})"]
    for i, (label, formula) in enumerate(zip(labels, formulas)):
        r = summary_top + i
        data_row(ws, r, [label, formula], bold_first=True)
        if label == "Pass rate":
            ws.cell(r, 2).number_format = "0.0%"
    status_colors(ws, rng)
    return ws, summary_top


def summary_table(ws, row, modules, sheet_refs):
    """modules: list of names; sheet_refs: {name: summary_top_row}. Builds formulas linking module sheets."""
    row = header_row(ws, row, ["Module / Function", "Total", "Executed", "PASS", "FAIL", "ERROR", "PENDING", "Pass rate"])
    start = row
    for m in modules:
        top = sheet_refs[m]
        ref = lambda k: f"='{m}'!B{top + k}"
        row = data_row(ws, row, [m, ref(0), ref(1), ref(2), ref(3), ref(4), ref(5), f"=IF(B{row}=0,0,D{row}/B{row})"],
                       bold_first=True)
        ws.cell(row - 1, 8).number_format = "0.0%"
    end = row - 1
    row = data_row(ws, row, ["TOTAL"] + [f"=SUM({c}{start}:{c}{end})" for c in "BCDEFG"] + [f"=IF(B{row}=0,0,D{row}/B{row})"],
                   bold_first=True, fill=LIGHT)
    ws.cell(row - 1, 8).number_format = "0.0%"
    return row + 1
