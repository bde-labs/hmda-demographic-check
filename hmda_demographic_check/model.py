import json
from typing import Any, Dict, List, NamedTuple, Optional


class InputError(Exception):
    pass


class Finding(NamedTuple):
    row: str
    rule: str
    severity: str
    message: str


class Person(NamedTuple):
    ethnicity: List[Optional[int]]
    ethnicity_text: str
    race: List[Optional[int]]
    race_texts: List[str]
    sex: Optional[int]
    ethnicity_obs: Optional[int]
    race_obs: Optional[int]
    sex_obs: Optional[int]


class Row(NamedTuple):
    name: str
    action_taken: Optional[int]
    age: Any
    co_age: Any
    income: Any
    channel: str
    applicant: Person
    co_applicant: Person


def count_errors(findings: List[Finding]) -> int:
    return sum(1 for f in findings if f.severity == "error")


def render_text(findings: List[Finding], rows: int) -> str:
    lines = ["%s %s %s: %s" % (f.row, f.rule, f.severity, f.message) for f in findings]
    errors = count_errors(findings)
    lines.append("rows: %d, findings: %d errors, %d warnings" % (rows, errors, len(findings) - errors))
    return chr(10).join(lines) + chr(10)


def render_json(findings: List[Finding], rows: int) -> str:
    errors = count_errors(findings)
    doc: Dict[str, Any] = {
        "findings": [dict(f._asdict()) for f in findings],
        "summary": {"errors": errors, "rows": rows, "warnings": len(findings) - errors},
    }
    return json.dumps(doc, indent=2, sort_keys=True) + chr(10)
