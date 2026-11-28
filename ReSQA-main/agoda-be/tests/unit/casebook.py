"""Data-driven test cases: every row of a test table is one Test Case with its own ID.

    @pytest.mark.parametrize("a,b,expected", [
        tc("UT-HTL-11", "objective", "input text", "expected text", "BVA", 1, 2, 3),
    ])

The metadata is written to reports/unit/cases_meta.json and used by the Excel report.
"""
import pytest

META = {}


def tc(case_id, objective, input_text, expected_text, technique, *values):
    META[case_id] = {"objective": objective, "input": input_text, "expected": expected_text,
                     "technique": technique}
    return pytest.param(*values, id=case_id)
