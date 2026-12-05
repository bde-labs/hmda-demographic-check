from typing import Dict, FrozenSet, List, NamedTuple, Tuple

MAX_BYTES = 1000000
MAX_ROWS = 1000
MAX_LIST = 10
MAX_ENTRIES = 5
MAX_TEXT = 100
PURCHASED = 6
NOT_APPLICABLE_AGE = 8888
USAGE = "error: expected encode FORM.json | lar ROWS.json [--json]"
CHANNELS = ("in_person", "video", "mail", "fax", "internet", "telephone")
IN_PERSON = ("in_person", "video")
SIDES = ("applicant", "co-applicant")
KINDS = ("ethnicity", "race", "sex")

ETH_LATER = frozenset([1, 2, 11, 12, 13, 14])
RACE_LATER = frozenset([1, 2, 3, 4, 5, 21, 22, 23, 24, 25, 26, 27, 41, 42, 43, 44])
SEX_OK = frozenset([1, 2, 3, 4, 6])
OBS_OK = frozenset([1, 2, 3])
AGGREGATE_RACE = frozenset([1, 2, 3, 4, 5])


class GroupSpec(NamedTuple):
    first_ok: FrozenSet[int]
    later_ok: FrozenSet[int]
    alone: FrozenSet[int]
    obs1_first: FrozenSet[int]
    obs1_later: FrozenSet[int]
    obs1_blank_from: int
    obs2_first: FrozenSet[int]
    na_code: int
    none_code: int


def group_spec(kind: str, co: bool) -> GroupSpec:
    if kind == "ethnicity":
        extra = frozenset([5]) if co else frozenset()
        return GroupSpec(ETH_LATER | {3, 4} | extra, ETH_LATER, frozenset([3, 4]) | extra,
                         frozenset([1, 2]), frozenset([1, 2]), 2,
                         ETH_LATER | {3}, 4, 5)
    extra = frozenset([8]) if co else frozenset()
    return GroupSpec(RACE_LATER | {6, 7} | extra, RACE_LATER, frozenset([6, 7]) | extra,
                     AGGREGATE_RACE, AGGREGATE_RACE, MAX_LIST,
                     RACE_LATER | {6}, 7, 8)


# Rule ids per side: ethnicity and race are (codes, observation, not applicable, no co-applicant);
# sex is (codes and observation values, observation 1, observation 2, not applicable, no co-applicant).
IDS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "applicant": {
        "ethnicity": ("V628", "V629", "V630", ""),
        "race": ("V635", "V636", "V637", ""),
        "sex": ("V642", "V643", "V644", "V645", ""),
        "age": ("V651",),
    },
    "co-applicant": {
        "ethnicity": ("V631", "V632", "V633", "V634"),
        "race": ("V638", "V639", "V640", "V641"),
        "sex": ("V646", "V647", "V648", "V649", "V650"),
        "age": ("V652",),
    },
}
INCOME_ID = "V655"
CHANNEL_ID = "APPB-11"
ID_ORDER: List[str] = ["V%d" % n for n in range(628, 653)] + [INCOME_ID, CHANNEL_ID]

ETH_NAMES: Dict[str, int] = {
    "Hispanic or Latino": 1, "Mexican": 11, "Puerto Rican": 12, "Cuban": 13,
    "Other Hispanic or Latino": 14, "Not Hispanic or Latino": 2,
}
RACE_NAMES: Dict[str, int] = {
    "American Indian or Alaska Native": 1, "Asian": 2, "Asian Indian": 21, "Chinese": 22,
    "Filipino": 23, "Japanese": 24, "Korean": 25, "Vietnamese": 26, "Other Asian": 27,
    "Black or African American": 3, "Native Hawaiian or Other Pacific Islander": 4,
    "Native Hawaiian": 41, "Guamanian or Chamorro": 42, "Samoan": 43,
    "Other Pacific Islander": 44, "White": 5,
}
SEX_NAMES: Dict[str, int] = {"Male": 1, "Female": 2}
NAMES: Dict[str, Dict[str, int]] = {"ethnicity": ETH_NAMES, "race": RACE_NAMES, "sex": SEX_NAMES}
AGGREGATES: Dict[str, FrozenSet[int]] = {
    "ethnicity": frozenset([1, 2]), "race": AGGREGATE_RACE, "sex": frozenset([1, 2]),
}
NOT_PROVIDED: Dict[str, int] = {"ethnicity": 3, "race": 6, "sex": 3}
NOT_APPLICABLE: Dict[str, int] = {"ethnicity": 4, "race": 7, "sex": 4}
NO_CO_APPLICANT: Dict[str, int] = {"ethnicity": 5, "race": 8, "sex": 5}
# For each kind: the Other code that a typed free-text value belongs to.
TEXT_OTHER: Dict[str, Tuple[int, ...]] = {"ethnicity": (14,), "race": (1, 27, 44), "sex": ()}
CO_APPLICANT_VALUES = ("none", "present", "absent_answered_by_other")
