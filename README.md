# Syllabo

[![Tests](https://github.com/PixelCode01/syllabo/actions/workflows/tests.yml/badge.svg)](https://github.com/PixelCode01/syllabo/actions/workflows/tests.yml)
[![Latest release](https://img.shields.io/github/v/release/PixelCode01/syllabo)](https://github.com/PixelCode01/syllabo/releases/latest)

A terminal app that turns a course syllabus into a study plan. Give it a PDF or a
few lines of text, and it pulls out the topics, finds YouTube videos and other
resources for each one, makes practice quizzes, and schedules reviews with
spaced repetition.

![Analyzing a syllabus, taking a quiz built from notes, and the review schedule](docs/demo.gif)

## What it does

- **Syllabus parsing**: reads PDF or text and splits it into topics and
  subtopics (headings like `Week 3: ...`, `Unit 2 - ...`, numbered sections,
  bullet lists). An LLM is used when available; there's a rule-based parser as a
  fallback so it still works offline.
- **Resource search**: YouTube videos and playlists (parsed from the search
  results page, so no API key is needed). `search --podcasts --papers` adds
  podcast episodes (iTunes search) and arXiv papers.
  Videos are scored on how well the title, description and transcript match
  the topic, along with engagement and comment sentiment.
- **Quizzes**: multiple choice / true-false / short answer generated from a
  topic, a syllabus, or pasted notes. Without a Gemini key it builds
  fill-in-the-blank questions from the notes you give it. Quizzes made from
  saved resources are kept and can be retaken from the menu.
- **Spaced repetition**: Leitner-style intervals (1, 3, 5, 11, 25, 44, 88
  days). Getting a review right moves the topic up one box, getting it wrong
  moves it down one. `review stats --topic` shows the last few results, and
  topic names match without regard to case.
- **Notes per topic**: `notes add/show/list/delete/export`. Topic names match
  without regard to case. `quiz --topic` builds its questions from your notes
  when there are any, so it works without a Gemini key.
- **Study tools**: Pomodoro sessions, goals, bookmarks with timestamps and
  notes, and export to CSV/HTML/Markdown. `progress` shows your quiz scores,
  study time, reviews from the last week and your daily streak, and goals
  (say, 30 minutes a day or 5 topics a week) fill in from what you do.

## Running it

Pre-built binaries for Windows, macOS and Linux are on the
[releases page](https://github.com/PixelCode01/syllabo/releases/latest). Or from
source (Python 3.10+):

```bash
git clone https://github.com/PixelCode01/syllabo.git
cd syllabo
pip install -r requirements.txt
cp .env.example .env      # optional, see below
python main.py            # opens the interactive menu
```

The first run walks you through setup. No keys are required. If you add a
`GEMINI_API_KEY` (free from Google AI Studio) it's used for topic extraction,
quizzes and notes; without one, Syllabo reads the topics from the syllabus layout (units, weeks, bullet lists, comma-separated lists), which
works offline but is less detailed.

The setup wizard only appears when you run Syllabo in a terminal. It's skipped
when input is piped (scripts, CI), when `GEMINI_API_KEY` is already set, or
when `SYLLABO_SKIP_SETUP=1`.

There's also a Docker setup: `docker compose run --rm syllabo`.
See [docs/SETUP.md](docs/SETUP.md) for Docker, building binaries and releases.

## Command line

Everything in the menu is also a subcommand:

```bash
python main.py analyze --file syllabus.pdf --search-videos --add-to-review
python main.py analyze --text "Linear algebra: vectors, matrices, eigenvalues"
python main.py search --topic "dynamic programming" --max-videos 5
python main.py quiz --topic "Operating Systems" --num-questions 10    # needs a Gemini key
python main.py quiz --content-file os_notes.txt --num-questions 5    # works offline
python main.py quiz --content-file os_notes.txt --print > quiz.md   # questions + answer key, no prompts
python main.py plan --exam 2026-05-31 --out plan.ics   # topics spread over the days left
python main.py notes add --topic "Paging" --text "..."   # or --file lecture.pdf, or pipe it in
python main.py quiz --topic "Paging"                # uses your notes, works offline
python main.py review due
python main.py review start                         # answer each due topic: y / n / skip
python main.py review mark --topic "Graphs" --success
python main.py review calendar --out reviews.ics   # import into Google Calendar, Outlook, ...
python main.py session start --topic "Recursion" --duration 25
python main.py goals create --title "Daily study" --type daily --target 30 --unit minutes
python main.py platforms --topic "machine learning"   # Coursera, Khan Academy and edX links
```

Logs go to stderr and only warnings are shown; set `SYLLABO_LOG_LEVEL=INFO` to see more.

`python main.py --help` lists the rest. More examples are in
[docs/USAGE.md](docs/USAGE.md).

## Project layout

```
main.py                    entry point, interactive menu and command handlers
src/cli/commands.py        argument parsing
src/syllabus_parser.py     PDF/text loading; src/outline_parser.py for the offline path
src/ai_client.py           Gemini client and the offline fallback
src/youtube_client.py      YouTube search, video details, transcripts
src/video_analyzer.py      ranks videos for a topic
src/topic_video_search.py  searches every topic of a syllabus, avoiding repeats
src/quiz_generator.py      question generation; src/cloze.py for offline questions
src/podcast_integrator.py  iTunes podcast and arXiv paper search
src/spaced_repetition.py   review scheduling
src/study_plan.py          exam countdown plan
src/database.py            SQLite storage (data/syllabo.db)
tests/                     pytest suite
```

## Development

```bash
pip install -r requirements.txt pytest
pytest
```

The tests cover the syllabus and outline parsers, quizzes, spaced repetition,
exports and the podcast/paper search (with the network mocked). None of them
need network access or API keys.

## License

MIT, see [LICENSE](LICENSE).
