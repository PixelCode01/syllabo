## What's new

**Works properly without an API key**
- Topics are read from the syllabus layout: units, weeks, bullet lists and comma-separated lists. The old offline mode added unrelated topics (like "Machine Learning" for a DBMS course) and dropped real ones.
- `quiz --content-file notes.txt` builds fill-in-the-blank questions from your notes. Topic-only quizzes explain that they need a Gemini key instead of showing placeholder questions.
- Offline study notes quote the most informative sentences from your material.

**Command line**
- `analyze --file` / `--text` now run without prompts, and `--search-videos`, `--save`, `--export-format` and `--add-to-review` work.
- `search` works again and saves every export format.
- `history`, `export` and `ai-status` were listed in `--help` but did nothing; they're implemented.
- The setup wizard no longer blocks piped or scripted runs.

**No more made-up results**
- Video, playlist, podcast, article, course and resource searches no longer invent entries when nothing is found. You get real results, a search link, or a clear message.

**Other**
- Unused dependencies and about 1,900 lines of unreachable code removed.
- Docker setup simplified; `docker compose run --rm syllabo` starts the CLI.

## Downloads

Unzip the file for your system and run `syllabo` (`syllabo.exe` on Windows). `SHA256SUMS.txt` has checksums.
