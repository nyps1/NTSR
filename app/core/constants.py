"""
全域常數定義，消除跨檔重複。
"""

EMPTY_RESULT = " -- "

ALLOWED_CP_RESULTS = {
    " -- ",
    "Requires action",
    "Passed",
    "Cancel",
}

RISK_FIELDS = [
    "electrical", 
    "ionizing_radiation", 
    "laser", 
    "lifting",
    "chemical_gas", 
    "thermal", 
    "ergonomics", 
    "mechanical", 
    "work_high_tool"
]

CP_STAGES = [
    "cp_minus1", 
    "cp0", 
    "cp1", 
    "cp2", 
    "cp3"
]
