# hmda-demographic-check

Encode made-up HMDA forms and check demographic row codes against the 2026 filing guide.

[![Checks](https://github.com/bde-labs/hmda-demographic-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/hmda-demographic-check/actions/workflows/checks.yml) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Zero Dependencies](https://img.shields.io/badge/dependencies-none-brightgreen) ![MIT License](https://img.shields.io/badge/license-MIT-green)

## Quickstart

Run directly with `uvx` or install with `pipx` (Python 3.9+, zero dependencies):

```sh
# Run without installing. Pass a file on your machine.
uvx --from git+https://github.com/bde-labs/hmda-demographic-check hmda-demographic-check encode path/to/form.json

# Or install as a CLI command, then pass a local file
pipx install git+https://github.com/bde-labs/hmda-demographic-check
hmda-demographic-check encode path/to/form.json

# Or clone the repository and run on a bundled sample
git clone https://github.com/bde-labs/hmda-demographic-check.git && cd hmda-demographic-check
python3 -B -m hmda_demographic_check encode samples/form-in-person.json
```

`uvx` and `pipx` do not ship the bundled samples. Pass a file that already exists on your machine. After you clone the repository, the bundled sample prints:

```
channel: in_person
applicant ethnicity: 11 (obs 2)
applicant race: 5 21 (obs 2)
applicant sex: 2 (obs 2)
co-applicant ethnicity: 5 (obs 4)
co-applicant race: 8 (obs 4)
co-applicant sex: 5 (obs 4)
```

An offline tool for mortgage data work with made-up data only. It does two things:

1. `encode` reads a made-up collection form (a JSON file) and prints the ethnicity, race and sex codes, with the "collected on the basis of visual observation or surname" code, that Appendix B to 12 CFR Part 1003 says should be reported.
2. `lar` reads made-up rows of a HMDA loan file (a JSON list) and flags demographic fields that break the 2026 HMDA Filing Instructions Guide validity edits V628 to V652 and V655.

It only reads files. It uses no network, writes nothing, and makes no fair-lending, discrimination or compliance judgement. It is not legal advice and it is not a compliance certification. The HMDA Platform and counsel are the authority.

The rule list is dated to the 2026 Filing Instructions Guide (October 2025, version 1.0) and to Appendix B as shown on eCFR on Nov 27, 2026. Python 3.9 or later, standard library only.

## Use

Run from this folder:

    python3 -B -m hmda_demographic_check encode samples/form-in-person.json
    python3 -B -m hmda_demographic_check lar samples/rows-bad.json
    python3 -B -m hmda_demographic_check lar --json samples/rows-bad.json
    bash check

Exit codes: 0 fine, 1 for `lar` when any finding is an `error` (a `warning` alone exits 0), 2 for bad usage, an unreadable, too large (over 1,000,000 bytes), non-UTF-8 or invalid file, or a field of the wrong type. Errors on input name the file and the field, never the value.

## Form file for `encode`

Keys: `channel` (required: `in_person`, `video`, `mail`, `fax`, `internet`, `telephone`; video counts as in person and fax as mail, Appendix B 3); `declined` (per `ethnicity`, `race`, `sex`, true when the applicant ticked "I do not wish to provide this information"); `selections` (`ethnicity`, `race`, `sex` as lists of names from the code table, plus the free-text values `ethnicity_text`, `race_text_ai`, `race_text_asian`, `race_text_pi`); `observation` (what the lender noted, aggregate names only: one for ethnicity and sex, a list for race); `met_in_person_before_complete` (true or false); `natural_person` (default true); `role` (`applicant` or `guarantor`; a guarantor is not encoded); `co_applicant` (`none`, `present` or `absent_answered_by_other`) and, unless `none`, a `co` object with the same person keys.

Output is one line per field, `applicant ethnicity: 11 12 (obs 2)`, then `note:` lines. A line may say `ask again` (Appendix B 12), `pending` (the lender must record observation or surname, Appendix B 10) or show a typed free-text value.

Cases covered: answers given (observation 2); an in-person decline (observation of aggregates only, code 1); a decline by mail, internet or telephone (3, 6, 3 with observation 2, Appendix B 11); partial answers plus a ticked decline box (answers reported, Appendix B 13); a meeting before the application is complete (`ask again`, Appendix B 12); a non-natural person (4, 7, 4, observation 3); a guarantor (not encoded); more than five selections (Appendix B 9); typed free text; no co-applicant (5, 8, 5, observation 4).

## Rows file for `lar`

A JSON list of objects. Row keys: `row` (a name without spaces, default `row-N`), `channel` (optional, same values), `action_taken`, `age`, `co_age`, `income` (a number or `NA`). Applicant keys: `ethnicity` and `race` (lists of up to five codes, null for blank), `ethnicity_text`, `race_text_ai`, `race_text_asian`, `race_text_pi`, `sex`, `ethnicity_obs`, `race_obs`, `sex_obs`. Co-applicant keys are the same with a `co_` prefix.

Output: `ROW RULE SEVERITY: message`, then `rows: N, findings: E errors, W warnings`. With `--json`: one document with `findings` and `summary`, keys sorted. Messages show codes and lengths only, never a free-text value.

## Rules

- Codes (V628 ethnicity, V631 co-applicant ethnicity, V635 race, V638 co-applicant race, V642 sex and observation values, V646 co-applicant sex): valid codes per field; a code appears once; at most five entries; a not provided or not applicable code stands alone; a first entry may be blank only when a free-text value is given; a free-text value over 100 characters is an error.
- Observation (V629, V630, V632 to V634, V636, V637, V639 to V641, V643 to V645, V647 to V650): observation 1 limits ethnicity to 1 or 2 (second entry 1, 2 or blank, entries 3 to 5 blank), race to the aggregates 1 to 5 and sex to 1 or 2; observation 2 excludes the not applicable codes; sex 6 needs observation 2 or 3; the not applicable codes (4, 7, 4) need observation 3; the co-applicant no co-applicant codes (5, 8, 5) pair with observation 4 in both directions.
- Not applicable pattern (V651, V652, V655): ethnicity 4, race 7, sex 4 and action taken not 6 means age 8888 and income NA. V651 also needs a whole number above zero. V655 is applied for the applicant and for the co-applicant, as the guide prints it.
- `APPB-11` (warning, not a FIG edit): a not provided code on a row whose `channel` is in person or video.

## Limits and facts not checked

- The rules were read from the guide and the regulation; the HMDA Platform was not run and no LAR was filed.
- The quality and macro edit lists were not read for demographic rules. Age and income rounding rules beyond V651, V652 and V655 are not checked. The co-applicant age rule (V652) treats a blank co-applicant age as allowed unless the not applicable pattern applies.
- The guide's V655 text names the co-applicant sex field as printed (field 1); it is read here as the co-applicant sex field.
- The input shapes here are this tool's own, not the ULAD or LAR file layout. Layout, entry count, LEI, ULI and dates are out of scope.
- Whether the CFPB changes Regulation C demographic rules for later data years was not determined.
- Samples are invented; no real applicant data is used or needed.

## Contributing

Bug reports and sanitized fixtures are welcome. Open an [issue](https://github.com/bde-labs/hmda-demographic-check/issues) or start a [discussion](https://github.com/bde-labs/hmda-demographic-check/discussions). Run `bash check` from the repository root to verify all tests offline.
