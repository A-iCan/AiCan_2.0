
import re
PATTERNS = [
    (re.compile(r"CC_TO_CD"), "RESPONSE"),
    (re.compile(r"CD_TO_CC"), "COMMAND"),
    (re.compile(r"H0M_"), "H0M"),
    (re.compile(r"OUTCOME"), "OUTCOME")
]
def classify(name):
    for p, l in PATTERNS:
        if p.search(name): return l
    return "UNKNOWN"
