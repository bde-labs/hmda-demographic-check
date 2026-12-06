from typing import Any, Dict, List, Optional, Tuple

from . import rules
from .loader import base_name, is_int, parse_json
from .model import InputError

Obs = Optional[List[str]]


def names_of(value: Any, where: str, key: str) -> List[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return list(value)
    raise InputError("%s: %s must be a name, a list of names or null" % (where, key))


def flag(obj: Dict[str, Any], key: str, where: str, default: bool) -> bool:
    value = obj.get(key, default)
    if not isinstance(value, bool):
        raise InputError("%s: %s must be true or false" % (where, key))
    return value


def codes_for(kind: str, names: List[str], where: str, key: str) -> List[int]:
    table = rules.NAMES[kind]
    out: List[int] = []
    for name in names:
        if name not in table:
            raise InputError("%s: %s has a name that is not in the code table" % (where, key))
        if table[name] not in out:
            out.append(table[name])
    return out


TEXT_CODES: Dict[str, Tuple[Tuple[str, int], ...]] = {
    "ethnicity": (("ethnicity_text", 14),),
    "race": (("race_text_ai", 1), ("race_text_asian", 27), ("race_text_pi", 44)),
    "sex": (),
}


def pick(codes: List[int], text_groups: List[Tuple[int, List[str]]], kind: str) -> Tuple[List[int], List[str], bool, bool]:
    aggs = rules.AGGREGATES[kind]
    by_code: Dict[int, List[str]] = {code: list(values) for code, values in text_groups if values}
    items: List[Tuple[int, int, int, Optional[int], Optional[str]]] = []
    for code in codes:
        rank = 0 if code in aggs else 1
        attached = by_code.pop(code, [])
        if attached:
            items.append((rank, code, 0, code, attached[0]))
            for idx, extra in enumerate(attached[1:], 1):
                items.append((1, code, idx, None, extra))
        else:
            items.append((rank, code, 0, code, None))
    for code, values in by_code.items():
        first_rank = 0 if code in aggs else 1
        for idx, value in enumerate(values):
            items.append((first_rank if idx == 0 else 1, code, idx + 1, None, value))
    items.sort(key=lambda item: (item[0], item[1], item[2]))
    kept = items[: rules.MAX_ENTRIES]
    kept_codes = [item[3] for item in kept if item[3] is not None]
    kept_texts = [item[4] for item in kept if item[4] is not None]
    unpaired_text = any(item[3] is None and item[4] is not None and item[1] not in kept_codes for item in kept)
    return kept_codes, kept_texts, len(items) > rules.MAX_ENTRIES, unpaired_text


def show(codes: List[int], texts: List[str], obs: int) -> str:
    parts = [" ".join(str(c) for c in codes)] if codes else []
    parts += ["text %s" % chr(34) + t + chr(34) for t in texts]
    return "%s (obs %d)" % (" ".join(parts), obs)


def encode_kind(kind: str, who: str, person: Dict[str, Any], in_person: bool, met_before: bool, where: str) -> Tuple[List[str], List[str]]:
    sel = person.get("selections") or {}
    obs_in = person.get("observation") or {}
    if not isinstance(sel, dict) or not isinstance(obs_in, dict):
        raise InputError("%s: selections and observation must be objects" % where)
    names = names_of(sel.get(kind), where, "selections." + kind)
    text_groups = [
        (code, [t for t in names_of(sel.get(k), where, "selections." + k) if t.strip() != ""])
        for k, code in TEXT_CODES[kind]
    ]
    has_text = any(values for _, values in text_groups)
    declined_in = person.get("declined") or {}
    if not isinstance(declined_in, dict):
        raise InputError("%s: declined must be an object" % where)
    declined = flag(declined_in, kind, where, False)
    seen = codes_for(kind, names, where, "selections." + kind)
    if kind == "sex" and set(seen) == {1, 2}:
        seen = [6]
    observed = sorted(codes_for(kind, names_of(obs_in.get(kind), where, "observation." + kind), where, "observation." + kind))
    if any(c not in rules.AGGREGATES[kind] for c in observed) or (kind != "race" and len(observed) > 1):
        raise InputError("%s: observation.%s must hold aggregate names only (one for ethnicity and sex)" % (where, kind))
    head = "%s %s: " % (who, kind)
    notes: List[str] = []
    if names or has_text:
        codes, texts, trimmed, unpaired_text = pick(seen, text_groups, kind)
        if trimmed:
            notes.append("%s %s: more than five selections; aggregates first, then subcategories, the trimmed set is the lender's option (Appendix B 9)" % (who, kind))
        if unpaired_text:
            notes.append("%s %s: a typed value alone is reported as typed; its Other code may be added but need not be (Appendix B 9)" % (who, kind))
        if declined:
            notes.append("%s %s: answers were given, so they are reported and the decline box is not (Appendix B 13)" % (who, kind))
        return [head + show(codes, texts, 2)], notes
    if in_person or (met_before and not declined):
        lines: List[str] = []
        pending = "if still unanswered: " if not in_person else ""
        if not in_person:
            lines.append(head + "ask again (Appendix B 12)")
        if observed:
            lines.append(head + pending + show(observed, [], 1))
        else:
            lines.append(head + pending + "pending, the lender must record observation or surname (Appendix B 10)")
        return lines, notes
    return [head + show([rules.NOT_PROVIDED[kind]], [], 2)], notes


def encode_person(who: str, person: Dict[str, Any], in_person: bool, met_before: bool, where: str) -> Tuple[List[str], List[str]]:
    if person.get("role", "applicant") == "guarantor":
        return ["%s: not encoded, a guarantor is not reported" % who], []
    if not flag(person, "natural_person", where, True):
        lines = ["%s %s: %d (obs 3)" % (who, k, rules.NOT_APPLICABLE[k]) for k in rules.KINDS]
        return lines, ["%s: not a natural person, so the not applicable codes are reported" % who]
    lines, notes = [], []
    for kind in rules.KINDS:
        more, extra = encode_kind(kind, who, person, in_person, met_before, where)
        lines += more
        notes += extra
    return lines, notes


def encode_form(text: str, path: str) -> str:
    where = base_name(path)
    form = parse_json(text, where)
    if not isinstance(form, dict):
        raise InputError("%s: expected an object" % where)
    channel = form.get("channel")
    if channel not in rules.CHANNELS:
        raise InputError("%s: channel must be one of %s" % (where, ", ".join(rules.CHANNELS)))
    in_person = channel in rules.IN_PERSON
    met_before = flag(form, "met_in_person_before_complete", where, False)
    kind_note = ""
    if channel == "video":
        kind_note = ", treated as in person (Appendix B 3)"
    elif channel == "fax":
        kind_note = ", treated as mail (Appendix B 3)"
    out = ["channel: %s%s" % (channel, kind_note)]
    lines, notes = encode_person("applicant", form, in_person, met_before, where)
    out += lines
    co = form.get("co_applicant", "none")
    if co not in rules.CO_APPLICANT_VALUES:
        raise InputError("%s: co_applicant must be one of %s" % (where, ", ".join(rules.CO_APPLICANT_VALUES)))
    if form.get("role", "applicant") != "guarantor":
        if co == "none":
            out += ["co-applicant %s: %d (obs 4)" % (k, rules.NO_CO_APPLICANT[k]) for k in rules.KINDS]
        else:
            person = form.get("co")
            if not isinstance(person, dict):
                raise InputError("%s: co must be an object when co_applicant is %s" % (where, co))
            co_in_person = in_person and co != "absent_answered_by_other"
            co_met_before = met_before and co != "absent_answered_by_other"
            more, extra = encode_person("co-applicant", person, co_in_person, co_met_before, where)
            out += more
            notes += extra
            if co == "absent_answered_by_other":
                notes.append("co-applicant: the answers were given by another applicant for the absent co-applicant")
    out += ["note: " + n for n in notes]
    return chr(10).join(out) + chr(10)
