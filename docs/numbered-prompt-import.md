# Review a numbered prompt

Use `numbered-prompt@1` to inspect one plain-text outline. An outline can name
parts of a report. Decide which items, if any, describe work before assigning
roles, dependencies, approvals, timeouts or completion criteria.

For example, save the following as `cabinet.txt`.

```text
Cabinet card
1) Tray number
2) Colour
Keep the original labels in place.
```

Run the reader on a local file you have permission to process. Keep the
review directory private and outside the publication tree.

```sh
python3 import_record.py cabinet.txt --adapter numbered-prompt@1 --staging ./private-review
```

The two items point to `line:2` and `line:3`. Both are marked
`unclassified-numbered-item`. The omitted context appears under `line:1` and
`line:4` in `losses`. The last line contains a constraint a reviewer needs
to check before using the draft.

## Input limits

- Supply at most 1 MiB of UTF-8 plain text without a byte order mark. Use LF,
  CRLF or CR line endings. Only tabs and line endings are accepted as control
  characters. The serialized import report must also fit in 1 MiB.
- Use one uninterrupted list of 1 to 200 items. Start at column one with
  `1)` or `1.`, then at least one space or tab and visible text. Continue
  with ascending consecutive ASCII numbers and the same punctuation. Each
  item occupies one physical line.
- Put quoted examples inside fences of three or more backticks or tildes.
  Close a fence with the same character at least as many times on its own
  line. The reader ignores surrounding indentation and skips quoted items.
- Multiple or interrupted lists, indented or malformed numbers, empty items
  and unclosed fences require manual review. A line beginning with a digit
  outside fences, even in a preamble, must be a valid item. The reader
  rejects these ambiguities before staging.

## What to review

The intermediate representation keeps the original numbered line in `text`,
excluding the line ending. The draft copies that line into `instruction`.
The `label` removes numbering and surrounding whitespace. `source_pointer`
and `source_end_line` give the same one-based line number. The source version
stays null. The source digest covers all input bytes, including omitted text.

Read the original context alongside the draft. The loss report groups omitted
lines into inclusive ranges such as `line:1-5`, including fences and blank
lines. Scope, examples, requested output and restrictions can all be there.
The reader never expands variables, opens links or follows instructions.

The shared workflow draft leaves dependencies empty and initially lists
all items as completion nodes. These are placeholders for human review.
The result has no catalog record, validation remains false and publication
stays disabled. Repeating the same import reuses the same staging file.
