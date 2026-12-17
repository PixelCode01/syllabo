## What's new

**Works properly without an API key**
- Topics are read from the syllabus layout: units, weeks, bullet lists and comma-separated lists. The old offline mode added unrelated topics (like "Machine Learning" for a DBMS course) and dropped real ones.
- `quiz --content-file notes.txt` builds fill-in-the-blank questions from your notes. Topic-only quizzes explain that they need a Gemini key instead of showing placeholder questions.
- Offline study notes quote the most informative sentences from your material.
- `notes add --topic ...` keeps your own notes per topic, and `quiz --topic` then builds its questions from them, with or without a key. A few lines of notes are enough. The menu has them under My Notes, and `notes add` also takes a note piped in.

**Command line**
- `analyze --file` / `--text` now run without prompts, and `--search-videos`, `--save`, `--export-format` and `--add-to-review` work.
- `search` works again and saves every export format.
- `history`, `export` and `ai-status` were listed in `--help` but did nothing; they're implemented.
- The in-app Help lists every command, including `notes`, `plan` and `export`.
- The setup wizard no longer blocks piped or scripted runs.

**Study tracking**
- `progress` shows your real quiz scores, study time, reviews from the last week and your daily streak (it used to show fixed sample numbers).
- Goals fill in from your sessions, quizzes and reviews, counted per day, week or month. Goals can be deleted from the menu.
- Reviews keep a history; `review stats --topic` shows recent results, and topic names match without regard to case.
- `review calendar --out reviews.ics` exports review dates for Google Calendar, Outlook and others.
- `review start` goes through the topics due now, asking y or n for each. `--format json` and `csv` on `review list` and `review due` work (they were ignored).
- `plan --exam YYYY-MM-DD` spreads a syllabus over the days before an exam, keeps the last days for revision, and can save it as an .ics file.
- `review add --syllabus-id N` puts every topic of a saved syllabus on the review schedule.
- `session stats` shows past sessions and minutes per topic, not only a running session. The menus ask again when a number is mistyped instead of crashing.
- Without an API key, lines like "Textbook: ..." or "Prerequisites: ..." are no longer taken as topics, and lists in brackets such as "(1NF, 2NF, BCNF)" stay in one topic.
- `session` and `bookmarks` subcommands work, and a session started in one run can be ended in the next.

**Quizzes and parsing**
- `quiz --print` writes the questions and an answer key without prompting. Quizzes stop cleanly when input ends.
- Offline quizzes blank out subject terms and give the same quiz on every run.
- Unit headings pasted on one line are split, and a unit that is just a list ("Unit 1: Paging, segmentation") becomes separate topics. `analyze` lists what each unit covers.
- `platforms --topic` prints Coursera, Khan Academy and edX links instead of asking for the topic again.

**No more made-up results**
- Video, playlist, podcast, article, course and resource searches no longer invent entries when nothing is found. You get real results, a search link, or a clear message.

**Other**
- Unused dependencies and about 1,900 lines of unreachable code removed.
- Docker setup simplified; `docker compose run --rm syllabo` starts the CLI.
- Logs go to stderr and only warnings are shown. The menu exits when input runs out instead of looping.

## Downloads

Unzip the file for your system and run `syllabo` (`syllabo.exe` on Windows). `SHA256SUMS.txt` has checksums.
