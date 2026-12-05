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


def pick(codes: List[int], kind: str) -> Tuple[List[int], bool]:
    aggregates = sorted(c for c in codes if c in rules.AGGREGATES[kind])
    subs = sorted(c for c in codes if c not in rules.AGGREGATES[kind])
    ordered = aggregates + subs
    return ordered[: rules.MAX_ENTRIES], len(ordered) > rules.MAX_ENTRIES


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
    text_keys = {"ethnicity": ["ethnicity_text"], "race": ["race_text_ai", "race_text_asian", "race_text_pi"], "sex": []}[kind]
    texts = [t for k in text_keys for t in names_of(sel.get(k), where, "selections." + k)]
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
    if names or texts:
        codes, trimmed = pick(seen, kind)
        if trimmed:
            notes.append("%s %s: more than five selections; aggregates first, then subcategories, the trimmed set is the lender's option (Appendix B 9)" % (who, kind))
        if texts and not any(c in rules.TEXT_OTHER[kind] for c in codes):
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
            more, extra = encode_person("co-applicant", person, in_person, met_before, where)
            out += more
            notes += extra
            if co == "absent_answered_by_other":
                notes.append("co-applicant: the answers were given by another applicant for the absent co-applicant")
    out += ["note: " + n for n in notes]
    return chr(10).join(out) + chr(10)
