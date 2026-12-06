from typing import Any, List, Optional, Tuple

from . import rules
from .model import Finding, Person, Row

Hit = Tuple[str, str]


def entries(codes: List[Optional[int]]) -> List[int]:
    return [c for c in codes if c is not None]


def group_hits(side: str, kind: str, codes: List[Optional[int]], texts: List[str], obs: Optional[int]) -> List[Hit]:
    co = side == "co-applicant"
    ids = rules.IDS[side][kind]
    spec = rules.group_spec(kind, co)
    label = "%s %s" % (side, kind)
    hits: List[Hit] = []
    present = entries(codes)
    first = codes[0]
    if len(present) > rules.MAX_ENTRIES:
        hits.append((ids[0], "%s has %d entries, at most %d are allowed" % (label, len(present), rules.MAX_ENTRIES)))
    elif any(c is not None for c in codes[rules.MAX_ENTRIES:]):
        hits.append((ids[0], "%s has an entry past position %d, at most %d are allowed" % (label, rules.MAX_ENTRIES, rules.MAX_ENTRIES)))
    if first is None:
        if not any(t != "" for t in texts):
            hits.append((ids[0], "%s 1 is blank and no free-text value is given" % label))
    elif first not in spec.first_ok:
        hits.append((ids[0], "%s 1 is %d, which is not a valid code" % (label, first)))
    for pos in range(1, len(codes)):
        code = codes[pos]
        if code is not None and code not in spec.later_ok:
            hits.append((ids[0], "%s %d is %d, which is not allowed after the first entry" % (label, pos + 1, code)))
    if len(set(present)) != len(present):
        hits.append((ids[0], "%s repeats a code" % label))
    if first in spec.alone and any(c is not None for c in codes[1:]):
        hits.append((ids[0], "%s 1 is %d, so entries 2 to 5 must be blank" % (label, first)))
    for text in texts:
        if len(text) > rules.MAX_TEXT:
            hits.append((ids[0], "%s free-text value has %d characters, over %d" % (label, len(text), rules.MAX_TEXT)))
    valid_obs = rules.OBS_OK | {4} if co else rules.OBS_OK
    if obs is None:
        hits.append((ids[1], "%s observation is blank" % label))
    elif obs not in valid_obs:
        hits.append((ids[1], "%s observation is %d, which is not a valid code" % (label, obs)))
    elif obs == 1:
        if first is None:
            hits.append((ids[1], "%s 1 is blank, not allowed when observation is 1" % label))
        elif first not in spec.obs1_first:
            hits.append((ids[1], "%s 1 is %d, not allowed when observation is 1" % (label, first)))
        for pos in range(1, len(codes)):
            code = codes[pos]
            if code is not None and (code not in spec.obs1_later or pos >= spec.obs1_blank_from):
                hits.append((ids[1], "%s %d is %d, not allowed when observation is 1" % (label, pos + 1, code)))
    elif obs == 2 and first is not None and first not in spec.obs2_first:
        hits.append((ids[1], "%s 1 is %d, not allowed when observation is 2" % (label, first)))
    if first == spec.na_code and obs != 3:
        hits.append((ids[2], "%s 1 is %d, so observation must be 3" % (label, first)))
    if co and (first == spec.none_code) != (obs == 4):
        hits.append((ids[3], "%s 1 is %d exactly when observation is 4; here it is not" % (label, spec.none_code)))
    return hits


def sex_hits(side: str, sex: Optional[int], obs: Optional[int]) -> List[Hit]:
    co = side == "co-applicant"
    ids = rules.IDS[side]["sex"]
    label = side + " sex"
    valid = rules.SEX_OK | {5} if co else rules.SEX_OK
    valid_obs = rules.OBS_OK | {4} if co else rules.OBS_OK
    hits: List[Hit] = []
    if sex is None:
        hits.append((ids[0], "%s is blank" % label))
    elif sex not in valid:
        hits.append((ids[0], "%s is %d, which is not a valid code" % (label, sex)))
    if obs is None:
        hits.append((ids[0], "%s observation is blank" % label))
    elif obs not in valid_obs:
        hits.append((ids[0], "%s observation is %d, which is not a valid code" % (label, obs)))
    if sex is not None:
        if obs == 1 and sex not in (1, 2):
            hits.append((ids[1], "%s is %d, not allowed when observation is 1" % (label, sex)))
        if (obs == 2 and sex not in (1, 2, 3, 6)) or (sex == 6 and obs not in (2, 3)):
            hits.append((ids[2], "%s is %d, which does not fit observation %s" % (label, sex, obs)))
        if sex == 4 and obs != 3:
            hits.append((ids[3], "%s is 4, so observation must be 3" % label))
        if co and (sex == 5) != (obs == 4):
            hits.append((ids[4], "%s is 5 exactly when observation is 4; here it is not" % label))
    return hits


def not_applicable_pattern(p: Person, action: Optional[int]) -> bool:
    return p.ethnicity[0] == 4 and p.race[0] == 7 and p.sex == 4 and action != rules.PURCHASED


def whole_above_zero(value: Any) -> Optional[int]:
    if isinstance(value, int):
        number = value
    elif isinstance(value, str) and value.strip().isdigit():
        number = int(value.strip())
    else:
        return None
    return number if number > 0 else None


def blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def age_hits(row: Row) -> List[Hit]:
    hits: List[Hit] = []
    age = whole_above_zero(row.age)
    if age is None:
        hits.append((rules.IDS["applicant"]["age"][0], "age is blank or not a whole number above zero"))
    elif not_applicable_pattern(row.applicant, row.action_taken) and age != rules.NOT_APPLICABLE_AGE:
        hits.append((rules.IDS["applicant"]["age"][0], "applicant is ethnicity 4, race 7, sex 4, so age must be 8888"))
    co_id = rules.IDS["co-applicant"]["age"][0]
    co_age = whole_above_zero(row.co_age)
    co_pattern = not_applicable_pattern(row.co_applicant, row.action_taken)
    if blank(row.co_age):
        if co_pattern:
            hits.append((co_id, "co-applicant is ethnicity 4, race 7, sex 4, so co-applicant age must be 8888"))
    elif co_age is None:
        hits.append((co_id, "co-applicant age is not a whole number above zero"))
    elif co_pattern and co_age != rules.NOT_APPLICABLE_AGE:
        hits.append((co_id, "co-applicant is ethnicity 4, race 7, sex 4, so co-applicant age must be 8888"))
    return hits


def income_hits(row: Row) -> List[Hit]:
    hits: List[Hit] = []
    income = "" if row.income is None else str(row.income).strip()
    for side, person in (("applicant", row.applicant), ("co-applicant", row.co_applicant)):
        if not_applicable_pattern(person, row.action_taken) and income != "NA":
            hits.append((rules.INCOME_ID, "%s is ethnicity 4, race 7, sex 4, so income must be NA" % side))
    return hits


def channel_hits(row: Row) -> List[Hit]:
    hits: List[Hit] = []
    if row.channel in rules.IN_PERSON:
        for side, p in (("applicant", row.applicant), ("co-applicant", row.co_applicant)):
            if p.ethnicity[0] == 3 or p.race[0] == 6 or p.sex == 3:
                hits.append((rules.CHANNEL_ID, "%s has a not-provided code, which Appendix B 11 limits to mail, internet or telephone applications" % side))
    return hits


def check_row(row: Row) -> List[Finding]:
    hits: List[Hit] = []
    for side, p in (("applicant", row.applicant), ("co-applicant", row.co_applicant)):
        hits += group_hits(side, "ethnicity", p.ethnicity, [p.ethnicity_text], p.ethnicity_obs)
        hits += group_hits(side, "race", p.race, p.race_texts, p.race_obs)
        hits += sex_hits(side, p.sex, p.sex_obs)
    hits += age_hits(row) + income_hits(row) + channel_hits(row)
    hits.sort(key=lambda h: rules.ID_ORDER.index(h[0]))
    return [Finding(row.name, rule, "warning" if rule == rules.CHANNEL_ID else "error", msg) for rule, msg in hits]


def check_rows(rows: List[Row]) -> List[Finding]:
    found: List[Finding] = []
    for row in rows:
        found += check_row(row)
    return found
