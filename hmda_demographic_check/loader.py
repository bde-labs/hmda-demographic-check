import json
from typing import Any, Dict, List, Optional

from . import rules
from .model import InputError, Person, Row


def base_name(path: str) -> str:
    return path.replace(chr(92), "/").split("/")[-1]


def read_text(path: str) -> str:
    name = base_name(path)
    try:
        with open(path, "rb") as fh:
            blob = fh.read(rules.MAX_BYTES + 1)
    except OSError:
        raise InputError("%s: cannot read the file" % name)
    if len(blob) > rules.MAX_BYTES:
        raise InputError("%s: the file is too large (limit is %d bytes)" % (name, rules.MAX_BYTES))
    try:
        return blob.decode("utf-8")
    except UnicodeDecodeError:
        raise InputError("%s: the file is not UTF-8 text" % name)


def parse_json(text: str, name: str) -> Any:
    try:
        return json.loads(text)
    except ValueError:
        raise InputError("%s: the file is not valid JSON" % name)


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def bad(where: str, key: str, want: str) -> InputError:
    return InputError("%s: %s must be %s" % (where, key, want))


def code_list(obj: Dict[str, Any], key: str, where: str) -> List[Optional[int]]:
    value = obj.get(key)
    if value is None:
        value = []
    if not isinstance(value, list) or len(value) > rules.MAX_LIST:
        raise bad(where, key, "a list of at most %d codes" % rules.MAX_LIST)
    if any(not (v is None or is_int(v)) for v in value):
        raise bad(where, key, "a list of whole numbers or null")
    padded: List[Optional[int]] = list(value)
    while len(padded) < rules.MAX_ENTRIES:
        padded.append(None)
    return padded


def code_or_none(obj: Dict[str, Any], key: str, where: str) -> Optional[int]:
    value = obj.get(key)
    if value is not None and not is_int(value):
        raise bad(where, key, "a whole number or null")
    return value


def text_value(obj: Dict[str, Any], key: str, where: str) -> str:
    value = obj.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise bad(where, key, "text or null")
    return value


def loose_value(obj: Dict[str, Any], key: str, where: str) -> Any:
    value = obj.get(key)
    if value is not None and not (isinstance(value, str) or is_int(value)):
        raise bad(where, key, "text, a whole number or null")
    return value


def person_from(obj: Dict[str, Any], prefix: str, where: str) -> Person:
    return Person(
        code_list(obj, prefix + "ethnicity", where),
        text_value(obj, prefix + "ethnicity_text", where),
        code_list(obj, prefix + "race", where),
        [text_value(obj, prefix + k, where) for k in ("race_text_ai", "race_text_asian", "race_text_pi")],
        code_or_none(obj, prefix + "sex", where),
        code_or_none(obj, prefix + "ethnicity_obs", where),
        code_or_none(obj, prefix + "race_obs", where),
        code_or_none(obj, prefix + "sex_obs", where),
    )


def load_rows(text: str, name: str) -> List[Row]:
    data = parse_json(text, name)
    if not isinstance(data, list) or not data or len(data) > rules.MAX_ROWS:
        raise InputError("%s: expected a list of 1 to %d row objects" % (name, rules.MAX_ROWS))
    rows: List[Row] = []
    for index, obj in enumerate(data, 1):
        where = "%s: row %d" % (name, index)
        if not isinstance(obj, dict):
            raise InputError("%s: expected an object" % where)
        label = obj.get("row")
        if label is not None and not (isinstance(label, str) and label != "" and " " not in label):
            raise bad(where, "row", "text without spaces")
        channel = text_value(obj, "channel", where)
        if channel != "" and channel not in rules.CHANNELS:
            raise bad(where, "channel", "one of " + ", ".join(rules.CHANNELS))
        rows.append(Row(
            label if label is not None else "row-%d" % index,
            code_or_none(obj, "action_taken", where),
            loose_value(obj, "age", where),
            loose_value(obj, "co_age", where),
            loose_value(obj, "income", where),
            channel,
            person_from(obj, "", where),
            person_from(obj, "co_", where),
        ))
    return rows
