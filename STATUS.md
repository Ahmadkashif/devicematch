# Status

**State:** done.

**Tests:** `uv run pytest`: `25 passed`

**Demo:** `uv run devicematch demo` (offline, under a second, writes `demo/index.html`)

| Criterion | Evidence |
|---|---|
| 1. Numbers in any form | `test_numbers_match_however_they_are_written`, `test_a_number_with_an_extra_letter_in_front_is_still_found`, `test_finds_the_device_from_a_messy_line` |
| 2. Same number, two makers | `test_hard_the_same_number_at_two_makers_is_settled_by_the_words` |
| 3. Better than the lookup | `study/results.json`: 86.5% against 74.3% on 2,000 later devices; `test_a_device_seen_earlier_is_never_a_test_device`, `test_saved_study_beats_the_lookup` |
| 4. Honest confidence | `study/results.json`: 98.6% right where it says 90% or more |
| 5. Doubt is shown | `test_hard_two_listings_that_look_the_same_are_never_a_sure_match`, `test_a_line_without_a_number_never_gets_a_sure_match` |
| 6. Restricted data not read | `test_company_names_in_the_list_are_not_read` |
| 7. Errors and offline demo | `test_command_line_errors`, `test_strange_input_is_only_text`, `test_demo_is_offline_and_self_contained` |

## Known gaps

- Tested on FDA reports, not on real purchase orders, which are not public.
- Without a catalogue number only 23.2% of lines get the exact device first.
- 6,040 of 23,649 identifiers in the reports are not in the list as main identifiers, and are left out of the test.
- No unit of measure.
