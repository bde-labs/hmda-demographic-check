import contextlib
import io
import json
import os
import unittest
from typing import Any, Dict, List, Optional, Tuple

from hmda_demographic_check import cli
from hmda_demographic_check.encode import encode_form
from hmda_demographic_check.lar import check_rows
from hmda_demographic_check.loader import load_rows
from hmda_demographic_check.model import InputError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NA_ROW: Dict[str, Any] = {
    "ethnicity": [4], "ethnicity_obs": 3, "race": [7], "race_obs": 3,
    "sex": 4, "sex_obs": 3, "age": 8888, "income": "NA",
}


def base() -> Dict[str, Any]:
    return {
        "row": "t1", "action_taken": 1, "age": 41, "income": 85,
        "ethnicity": [2], "race": [5], "sex": 2,
        "ethnicity_obs": 2, "race_obs": 2, "sex_obs": 2,
        "co_ethnicity": [5], "co_race": [8], "co_sex": 5,
        "co_ethnicity_obs": 4, "co_race_obs": 4, "co_sex_obs": 4, "co_age": 9999,
    }


def ids(over: Dict[str, Any]) -> List[str]:
    row = base()
    row.update(over)
    return [f.rule for f in check_rows(load_rows(json.dumps([row]), "t.json"))]


def enc(form: Dict[str, Any]) -> str:
    return encode_form(json.dumps(form), "f.json")


def run(argv: List[str]) -> Tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


def sample(name: str) -> str:
    return os.path.join(ROOT, "samples", name)


def lines_of(form: Dict[str, Any]) -> List[str]:
    return enc(form).splitlines()


def person(**sel: Any) -> Dict[str, Any]:
    return {"channel": "in_person", "selections": sel}


class LarPassTests(unittest.TestCase):
    def test_pass_base_row(self) -> None:
        self.assertEqual(ids({}), [])

    def test_pass_ethnicity_subcategories(self) -> None:
        self.assertEqual(ids({"ethnicity": [11, 12, 2]}), [])

    def test_pass_race_subcategories(self) -> None:
        self.assertEqual(ids({"race": [5, 21, 41, 3, 1]}), [])

    def test_pass_observation_aggregates(self) -> None:
        self.assertEqual(ids({"ethnicity_obs": 1, "race": [5, 2], "race_obs": 1, "sex_obs": 1}), [])

    def test_pass_both_sexes(self) -> None:
        self.assertEqual(ids({"sex": 6}), [])

    def test_pass_not_provided_by_mail(self) -> None:
        self.assertEqual(ids({"channel": "mail", "ethnicity": [3], "race": [6], "sex": 3}), [])

    def test_pass_non_natural_row(self) -> None:
        self.assertEqual(ids(NA_ROW), [])

    def test_pass_free_text_only(self) -> None:
        self.assertEqual(ids({"ethnicity": [], "ethnicity_text": "Dominican"}), [])

    def test_pass_co_applicant_present(self) -> None:
        over = {"co_ethnicity": [2], "co_race": [5], "co_sex": 1, "co_ethnicity_obs": 2, "co_race_obs": 2, "co_sex_obs": 2}
        self.assertEqual(ids(over), [])

    def test_pass_purchased_loan_not_applicable_pattern(self) -> None:
        self.assertEqual(ids(dict(NA_ROW, action_taken=6, age=52, income=70)), [])


class LarEditTests(unittest.TestCase):
    def test_v628_repeated_ethnicity_code(self) -> None:
        self.assertEqual(ids({"ethnicity": [2, 2]}), ["V628"])

    def test_v629_blank_observation(self) -> None:
        self.assertEqual(ids({"ethnicity_obs": None}), ["V629"])

    def test_v630_not_applicable_needs_observation_3(self) -> None:
        self.assertEqual(ids({"ethnicity": [4], "ethnicity_obs": 2}), ["V629", "V630"])

    def test_v631_co_ethnicity_alone(self) -> None:
        self.assertEqual(ids({"co_ethnicity": [5, 2]}), ["V631"])

    def test_v632_co_blank_observation(self) -> None:
        self.assertEqual(ids({"co_ethnicity_obs": None}), ["V632", "V634"])

    def test_v633_co_not_applicable(self) -> None:
        self.assertEqual(ids({"co_ethnicity": [4], "co_ethnicity_obs": 2}), ["V632", "V633"])

    def test_v634_co_none_pairs_with_observation_4(self) -> None:
        self.assertEqual(ids({"co_ethnicity_obs": 3}), ["V634"])

    def test_v635_repeated_race_code(self) -> None:
        self.assertEqual(ids({"race": [5, 5]}), ["V635"])

    def test_v636_blank_race_observation(self) -> None:
        self.assertEqual(ids({"race_obs": None}), ["V636"])

    def test_v637_race_not_applicable(self) -> None:
        self.assertEqual(ids({"race": [7], "race_obs": 2}), ["V636", "V637"])

    def test_v638_co_race_alone(self) -> None:
        self.assertEqual(ids({"co_race": [8, 5]}), ["V638"])

    def test_v639_co_blank_race_observation(self) -> None:
        self.assertEqual(ids({"co_race_obs": None}), ["V639", "V641"])

    def test_v640_co_race_not_applicable(self) -> None:
        self.assertEqual(ids({"co_race": [7], "co_race_obs": 2}), ["V639", "V640"])

    def test_v641_co_race_none_pairs_with_observation_4(self) -> None:
        self.assertEqual(ids({"co_race_obs": 3}), ["V641"])

    def test_v642_blank_sex(self) -> None:
        self.assertEqual(ids({"sex": None}), ["V642"])

    def test_v643_observation_1_needs_male_or_female(self) -> None:
        self.assertEqual(ids({"sex": 3, "sex_obs": 1}), ["V643"])

    def test_v644_observation_2_sex_values(self) -> None:
        self.assertEqual(ids({"sex": 4, "sex_obs": 2}), ["V644", "V645"])

    def test_v645_sex_not_applicable(self) -> None:
        self.assertEqual(ids({"sex": 4, "sex_obs": 1}), ["V643", "V645"])

    def test_v646_co_blank_sex(self) -> None:
        self.assertEqual(ids({"co_sex": None}), ["V646"])

    def test_v647_co_observation_1_sex(self) -> None:
        self.assertEqual(ids({"co_sex": 3, "co_sex_obs": 1}), ["V647"])

    def test_v648_co_observation_2_sex_values(self) -> None:
        self.assertEqual(ids({"co_sex": 4, "co_sex_obs": 2}), ["V648", "V649"])

    def test_v649_co_sex_not_applicable(self) -> None:
        self.assertEqual(ids({"co_sex": 4, "co_sex_obs": 1}), ["V647", "V649"])

    def test_v650_co_sex_none_pairs_with_observation_4(self) -> None:
        self.assertEqual(ids({"co_sex_obs": 3}), ["V650"])

    def test_v651_blank_age(self) -> None:
        self.assertEqual(ids({"age": None}), ["V651"])

    def test_v651_not_applicable_pattern_needs_age_8888(self) -> None:
        self.assertEqual(ids(dict(NA_ROW, age=52)), ["V651"])

    def test_v652_co_age_zero(self) -> None:
        self.assertEqual(ids({"co_age": 0}), ["V652"])

    def test_v652_co_pattern_needs_age_8888(self) -> None:
        co = {"co_ethnicity": [4], "co_ethnicity_obs": 3, "co_race": [7], "co_race_obs": 3, "co_sex": 4, "co_sex_obs": 3}
        self.assertEqual(ids(dict(co, income="NA")), ["V652"])

    def test_v655_not_applicable_pattern_needs_income_na(self) -> None:
        self.assertEqual(ids(dict(NA_ROW, income=70)), ["V655"])


class LarDetailTests(unittest.TestCase):
    def test_v628_invalid_code(self) -> None:
        self.assertEqual(ids({"ethnicity": [9]}), ["V628", "V629"])

    def test_v628_not_provided_must_be_alone(self) -> None:
        self.assertEqual(ids({"ethnicity": [3, 2], "channel": "mail"}), ["V628"])

    def test_v628_more_than_five_entries(self) -> None:
        self.assertEqual(ids({"ethnicity": [1, 2, 11, 12, 13, 14]}), ["V628"])

    def test_v635_populated_code_beyond_fifth_slot(self) -> None:
        self.assertEqual(ids({"race": [5, None, None, None, None, 21]}), ["V635"])

    def test_v636_observation_1_checks_later_entries_when_first_is_blank(self) -> None:
        self.assertEqual(ids({"race": [None, 21], "race_text_ai": "Example", "race_obs": 1}), ["V636", "V636"])

    def test_v629_observation_1_checks_later_ethnicity_when_first_is_blank(self) -> None:
        self.assertEqual(ids({"ethnicity": [None, 11], "ethnicity_text": "Example", "ethnicity_obs": 1}), ["V629", "V629"])

    def test_observation_1_rejects_blank_first_code_with_free_text(self) -> None:
        self.assertEqual(ids({"ethnicity": [None], "ethnicity_text": "Example", "ethnicity_obs": 1}), ["V629"])
        self.assertEqual(ids({"race": [None], "race_text_ai": "Example", "race_obs": 1}), ["V636"])
        self.assertEqual(ids({"co_ethnicity": [None], "co_ethnicity_text": "Example", "co_ethnicity_obs": 1}), ["V632"])
        self.assertEqual(ids({"co_race": [None], "co_race_text_ai": "Example", "co_race_obs": 1}), ["V639"])

    def test_v628_blank_without_free_text(self) -> None:
        self.assertEqual(ids({"ethnicity": []}), ["V628"])

    def test_v635_free_text_over_100_characters(self) -> None:
        self.assertEqual(ids({"race_text_ai": "x" * 101}), ["V635"])

    def test_v629_observation_1_limits_second_entry(self) -> None:
        self.assertEqual(ids({"ethnicity": [2, 11], "ethnicity_obs": 1}), ["V629"])

    def test_v636_observation_1_limits_race_to_aggregates(self) -> None:
        self.assertEqual(ids({"race": [21], "race_obs": 1}), ["V636"])

    def test_appb11_in_person_not_provided_is_a_warning(self) -> None:
        row = dict(base(), channel="in_person", ethnicity=[3])
        found = check_rows(load_rows(json.dumps([row]), "t.json"))
        self.assertEqual([(f.rule, f.severity) for f in found], [("APPB-11", "warning")])

    def test_findings_never_repeat_free_text(self) -> None:
        row = dict(base(), race_text_ai="SECRETWORD" + "x" * 101)
        text = json.dumps([f._asdict() for f in check_rows(load_rows(json.dumps([row]), "t.json"))])
        self.assertNotIn("SECRETWORD", text)

    def test_row_name_default_and_given(self) -> None:
        rows = load_rows(json.dumps([{"age": None}, {"row": "abc"}]), "t.json")
        self.assertEqual([r.name for r in rows], ["row-1", "abc"])


class EncodeTests(unittest.TestCase):
    def test_encode_in_person_answers(self) -> None:
        out = lines_of(person(ethnicity=["Mexican"], race=["White"], sex=["Female"]))
        self.assertEqual(out[1:4], ["applicant ethnicity: 11 (obs 2)", "applicant race: 5 (obs 2)", "applicant sex: 2 (obs 2)"])

    def test_encode_video_counts_as_in_person(self) -> None:
        form = {"channel": "video", "declined": {"sex": True}, "observation": {"sex": "Male"}}
        out = lines_of(form)
        self.assertEqual(out[0], "channel: video, treated as in person (Appendix B 3)")
        self.assertIn("applicant sex: 1 (obs 1)", out)

    def test_encode_fax_counts_as_mail(self) -> None:
        out = lines_of({"channel": "fax", "declined": {"ethnicity": True, "race": True, "sex": True}})
        self.assertEqual(out[0], "channel: fax, treated as mail (Appendix B 3)")
        self.assertEqual(out[1:4], ["applicant ethnicity: 3 (obs 2)", "applicant race: 6 (obs 2)", "applicant sex: 3 (obs 2)"])

    def test_encode_in_person_decline_uses_observation_aggregates(self) -> None:
        form = {"channel": "in_person", "declined": {"race": True}, "observation": {"race": ["White", "Asian"]}}
        self.assertIn("applicant race: 2 5 (obs 1)", lines_of(form))

    def test_encode_in_person_decline_without_observation_is_pending(self) -> None:
        out = lines_of({"channel": "in_person", "declined": {"ethnicity": True}})
        self.assertIn("applicant ethnicity: pending, the lender must record observation or surname (Appendix B 10)", out)

    def test_encode_mail_decline(self) -> None:
        out = lines_of({"channel": "mail", "declined": {"ethnicity": True, "race": True, "sex": True}})
        self.assertEqual(out[1:4], ["applicant ethnicity: 3 (obs 2)", "applicant race: 6 (obs 2)", "applicant sex: 3 (obs 2)"])

    def test_encode_internet_decline(self) -> None:
        out = lines_of({"channel": "internet", "declined": {"race": True}})
        self.assertIn("applicant race: 6 (obs 2)", out)

    def test_encode_telephone_decline(self) -> None:
        out = lines_of({"channel": "telephone", "declined": {"sex": True}})
        self.assertIn("applicant sex: 3 (obs 2)", out)

    def test_encode_partial_answers_and_decline_box_report_answers(self) -> None:
        form = {"channel": "mail", "declined": {"ethnicity": True, "race": True, "sex": True}, "selections": {"race": ["Samoan"]}}
        out = lines_of(form)
        self.assertIn("applicant race: 43 (obs 2)", out)
        self.assertIn("applicant ethnicity: 3 (obs 2)", out)
        self.assertTrue(any("decline box is not (Appendix B 13)" in line for line in out))

    def test_encode_remote_meeting_before_complete_asks_again(self) -> None:
        form = {"channel": "internet", "met_in_person_before_complete": True}
        out = lines_of(form)
        self.assertEqual(out[1:3], ["applicant ethnicity: ask again (Appendix B 12)", "applicant ethnicity: if still unanswered: pending, the lender must record observation or surname (Appendix B 10)"])

    def test_encode_remote_meeting_then_observation(self) -> None:
        form = {"channel": "mail", "met_in_person_before_complete": True, "observation": {"ethnicity": "Hispanic or Latino"}}
        self.assertIn("applicant ethnicity: if still unanswered: 1 (obs 1)", lines_of(form))

    def test_encode_meeting_only_at_closing_has_no_requirement(self) -> None:
        out = enc({"channel": "internet", "met_in_person_before_complete": False})
        self.assertNotIn("ask again", out)
        self.assertIn("applicant sex: 3 (obs 2)", out)

    def test_encode_decline_box_ticked_means_no_ask_again(self) -> None:
        form = {"channel": "internet", "met_in_person_before_complete": True, "declined": {"sex": True}}
        out = enc(form)
        self.assertIn("applicant sex: 3 (obs 2)", out)
        self.assertEqual(out.count("ask again"), 2)

    def test_encode_trust_as_applicant(self) -> None:
        out = lines_of({"channel": "mail", "natural_person": False})
        self.assertEqual(out[1:4], ["applicant ethnicity: 4 (obs 3)", "applicant race: 7 (obs 3)", "applicant sex: 4 (obs 3)"])

    def test_encode_guarantor_is_not_encoded(self) -> None:
        out = lines_of({"channel": "mail", "role": "guarantor"})
        self.assertEqual(out, ["channel: mail", "applicant: not encoded, a guarantor is not reported"])

    def test_encode_more_than_five_selections_trims_subcategories(self) -> None:
        names = ["White", "Asian", "Chinese", "Korean", "Vietnamese", "Samoan", "Native Hawaiian"]
        out = lines_of(person(race=names))
        self.assertIn("applicant race: 2 5 22 25 26 (obs 2)", out)
        self.assertTrue(any("the trimmed set is the lender's option (Appendix B 9)" in line for line in out))

    def test_encode_free_text_only(self) -> None:
        out = lines_of(person(ethnicity_text="Dominican"))
        self.assertIn("applicant ethnicity: text " + chr(34) + "Dominican" + chr(34) + " (obs 2)", out)
        self.assertTrue(any("Other code may be added but need not be" in line for line in out))

    def test_encode_other_code_and_text_count_as_one(self) -> None:
        out = lines_of(person(ethnicity=["Other Hispanic or Latino"], ethnicity_text="Dominican"))
        self.assertIn("applicant ethnicity: 14 text " + chr(34) + "Dominican" + chr(34) + " (obs 2)", out)
        self.assertFalse(any("Other code may be added" in line for line in out))

    def test_encode_five_selection_limit_counts_free_text(self) -> None:
        names = ["Hispanic or Latino", "Not Hispanic or Latino", "Mexican", "Puerto Rican", "Cuban"]
        out = lines_of(person(ethnicity=names, ethnicity_text="Dominican"))
        self.assertIn("applicant ethnicity: 1 2 11 12 13 (obs 2)", out)
        self.assertTrue(any("more than five selections" in line for line in out))
        self.assertFalse(any("Other code may be added" in line for line in out))

        paired_five = ["Hispanic or Latino", "Not Hispanic or Latino", "Mexican", "Puerto Rican", "Other Hispanic or Latino"]
        out_paired = lines_of(person(ethnicity=paired_five, ethnicity_text="Dominican"))
        self.assertIn("applicant ethnicity: 1 2 11 12 14 text " + chr(34) + "Dominican" + chr(34) + " (obs 2)", out_paired)
        self.assertFalse(any("more than five selections" in line for line in out_paired))

        race_five = ["Asian", "Chinese", "Filipino", "Japanese", "Korean"]
        out_race = lines_of(person(race=race_five, race_text_asian="Thai"))
        self.assertIn("applicant race: 2 22 23 24 25 (obs 2)", out_race)
        self.assertTrue(any("more than five selections" in line for line in out_race))

        race_ai = ["Asian", "Black or African American", "Native Hawaiian or Other Pacific Islander", "White", "Chinese"]
        out_ai = lines_of(person(race=race_ai, race_text_ai="Navajo"))
        self.assertIn("applicant race: 2 3 4 5 text " + chr(34) + "Navajo" + chr(34) + " (obs 2)", out_ai)
        self.assertTrue(any("more than five selections" in line for line in out_ai))
        self.assertTrue(any("Other code may be added" in line for line in out_ai))

        race_ai_paired = ["American Indian or Alaska Native", "Asian", "Black or African American", "Native Hawaiian or Other Pacific Islander", "White"]
        out_ai_paired = lines_of(person(race=race_ai_paired, race_text_ai="Navajo"))
        self.assertIn("applicant race: 1 2 3 4 5 text " + chr(34) + "Navajo" + chr(34) + " (obs 2)", out_ai_paired)
        self.assertFalse(any("more than five selections" in line for line in out_ai_paired))

    def test_encode_both_sexes_is_code_6(self) -> None:
        self.assertIn("applicant sex: 6 (obs 2)", lines_of(person(sex=["Male", "Female"])))
        self.assertIn("applicant sex: 6 (obs 2)", lines_of(person(sex=["Female", "Male"])))
        form = {"channel": "mail", "co_applicant": "present", "co": {"selections": {"sex": ["Female", "Male"]}}}
        self.assertIn("co-applicant sex: 6 (obs 2)", lines_of(form))

    def test_encode_co_applicant_none(self) -> None:
        out = lines_of({"channel": "mail"})
        self.assertEqual(out[-3:], ["co-applicant ethnicity: 5 (obs 4)", "co-applicant race: 8 (obs 4)", "co-applicant sex: 5 (obs 4)"])

    def test_encode_co_applicant_present_and_answered_by_other(self) -> None:
        form = {"channel": "mail", "co_applicant": "absent_answered_by_other", "co": {"selections": {"sex": ["Male"]}}}
        out = lines_of(form)
        self.assertIn("co-applicant sex: 1 (obs 2)", out)
        self.assertIn("note: co-applicant: the answers were given by another applicant for the absent co-applicant", out)

    def test_encode_absent_co_applicant_in_person_uses_not_provided(self) -> None:
        form = {
            "channel": "in_person",
            "co_applicant": "absent_answered_by_other",
            "co": {"selections": {"sex": ["Male"]}},
        }
        out = lines_of(form)
        self.assertIn("co-applicant ethnicity: 3 (obs 2)", out)
        self.assertIn("co-applicant race: 6 (obs 2)", out)
        self.assertIn("co-applicant sex: 1 (obs 2)", out)
        self.assertFalse(any(line.startswith("co-applicant ") and "pending" in line for line in out))

        with_obs = {
            "channel": "in_person",
            "co_applicant": "absent_answered_by_other",
            "co": {
                "selections": {"sex": ["Male"]},
                "observation": {"ethnicity": "Hispanic or Latino", "race": ["White"]},
            },
        }
        out_obs = lines_of(with_obs)
        self.assertIn("co-applicant ethnicity: 3 (obs 2)", out_obs)
        self.assertIn("co-applicant race: 6 (obs 2)", out_obs)

        remote_met = {
            "channel": "internet",
            "met_in_person_before_complete": True,
            "co_applicant": "absent_answered_by_other",
            "co": {"selections": {"sex": ["Male"]}},
        }
        out_met = lines_of(remote_met)
        self.assertIn("co-applicant ethnicity: 3 (obs 2)", out_met)
        self.assertIn("co-applicant race: 6 (obs 2)", out_met)
        self.assertFalse(any(line.startswith("co-applicant ") and "ask again" in line for line in out_met))

    def test_encode_rejects_subcategory_observation(self) -> None:
        with self.assertRaises(InputError):
            enc({"channel": "in_person", "observation": {"race": ["Chinese"]}})

    def test_encode_rejects_unknown_name_and_channel(self) -> None:
        with self.assertRaises(InputError):
            enc(person(race=["Martian"]))
        with self.assertRaises(InputError):
            enc({"channel": "carrier_pigeon"})


class CliTests(unittest.TestCase):
    def test_cli_usage_errors(self) -> None:
        for argv in ([], ["--bogus"], ["encode"], ["lar"], ["lar", "a", "b"], ["lar", "--json", "--json", "a"], ["encode", ""], ["encode", "-x"]):
            code, out, err = run(argv)
            self.assertEqual((code, out, err), (2, "", "error: expected encode FORM.json | lar ROWS.json [--json]" + chr(10)))

    def test_cli_missing_file(self) -> None:
        code, out, err = run(["lar", sample("missing.json")])
        self.assertEqual((code, out, err), (2, "", "error: missing.json: cannot read the file" + chr(10)))

    def test_cli_broken_json(self) -> None:
        code, out, err = run(["lar", sample("rows-broken.json")])
        self.assertEqual((code, out, err), (2, "", "error: rows-broken.json: the file is not valid JSON" + chr(10)))

    def test_cli_wrong_field_type(self) -> None:
        with self.assertRaises(InputError):
            load_rows(json.dumps([{"ethnicity": ["x"]}]), "t.json")
        with self.assertRaises(InputError):
            load_rows(json.dumps([{"channel": "pigeon"}]), "t.json")
        with self.assertRaises(InputError):
            load_rows(json.dumps({"a": 1}), "t.json")

    def test_cli_lar_ok_sample(self) -> None:
        code, out, _ = run(["lar", sample("rows-ok.json")])
        self.assertEqual((code, out), (0, "rows: 2, findings: 0 errors, 0 warnings" + chr(10)))

    def test_cli_lar_bad_sample_exits_1(self) -> None:
        code, out, _ = run(["lar", sample("rows-bad.json")])
        self.assertEqual(code, 1)
        self.assertIn("loan-101 V628 error:", out)
        self.assertTrue(out.endswith("rows: 2, findings: 10 errors, 1 warnings" + chr(10)))

    def test_cli_lar_json_output(self) -> None:
        code, out, _ = run(["lar", "--json", sample("rows-bad.json")])
        doc = json.loads(out)
        self.assertEqual((code, doc["summary"]), (1, {"errors": 10, "rows": 2, "warnings": 1}))
        self.assertEqual(sorted(doc["findings"][0]), ["message", "row", "rule", "severity"])

    def test_cli_encode_samples(self) -> None:
        for name, want in (("form-in-person.json", "applicant race: 5 21 (obs 2)"), ("form-mail-decline.json", "co-applicant sex: 1 (obs 2)"),
                           ("form-remote-meeting.json", "applicant race: ask again (Appendix B 12)"), ("form-trust.json", "applicant sex: 4 (obs 3)")):
            code, out, _ = run(["encode", sample(name)])
            self.assertEqual(code, 0)
            self.assertIn(want, out)


if __name__ == "__main__":
    unittest.main()
