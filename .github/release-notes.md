## What's new

**Review and study tracking**
- Fixed `review stats` crashing when the review schedule is empty.
- `review stats --format json` and `csv` now output JSON and CSV instead of the table, and `review help` prints the review commands.
- `review add` no longer adds duplicate topics that only differ in case or extra spaces.
- Fixed `session end` crashing on a 0-minute session and `suggest_next_topic` failing on review items. `session start` now rejects durations under 1 minute, and the session menu warns if one is already running.
- `goals create` now rejects targets under 1, and goals and the database handle bare filenames and missing values.
- Bookmarks added in the same second no longer overwrite each other, negative timestamps are rejected, and deleting bookmarks works from the menu.
- `progress` no longer crashes on incomplete log entries or bad review dates.

**Command line and menus**
- `notes add` rejects blank topics cleanly and handles unreadable files without a traceback. `notes delete --number 0` reports the number properly.
- `notes export --out` and `plan --out` create missing parent folders instead of failing.
- Remaining menu prompts ask again on non-numbers instead of crashing, and multi-line inputs handle EOF cleanly.
- Saved quizzes handle Ctrl+C / EOF cleanly and count toward the progress dashboard and goals.
- Resource discovery now keeps topic coverage, study order and diversity info when combining results.

**Quizzes and parsing**
- Lists inside square brackets and "and" inside brackets stay together when parsing syllabi offline.
- Offline quizzes return nothing when asked for 0 questions and properly blank terms that end in symbols like `+` or `#`.
- PDF loading now handles uppercase `.PDF` extensions and empty pages; trailing bullet lists are no longer dropped.
- Stricter validation for AI-generated quiz questions and JSON arrays, and `quiz` rejects question counts under 1.
- Notes generation keeps leading digits (like `2FA` or `3NF`) when stripping bullet prefixes.

**Exports, network and config**
- HTML exports escape titles, topics and descriptions, and exports handle missing or empty fields and create missing subfolders.
- Desktop notifications no longer pass text through the shell.
- Coursera search URL-encodes topics properly, YouTube requests have timeouts and handle empty results safely, and `search --podcasts` skips requests when max results is under 1.
- Video search no longer adds calculus terms to unrelated topics.
- Config and setup tests now use `gemini-flash-latest` instead of retired models, handle missing trailing newlines in `.env`, and strip whitespace from `GEMINI_API_KEY`.

**Other**
- Same-second syllabi and topics are ordered newest first so `plan` picks the latest one.
- Added regression tests covering these fixes (94 tests passing).

## Downloads

Unzip the file for your system and run `syllabo` (`syllabo.exe` on Windows). `SHA256SUMS.txt` has checksums.
