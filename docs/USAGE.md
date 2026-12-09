# Command reference

Run `python main.py` with no arguments for the interactive menu. Everything in
the menu is also available as a subcommand; add `--help` to any of them for the
full list of options.

```bash
# topics from a PDF, with videos for each and added to the review schedule
python main.py analyze --file syllabus.pdf --search-videos --add-to-review

# quizzes (a topic needs a Gemini key; a file of notes works offline)
python main.py quiz --topic "Machine Learning" --num-questions 10
python main.py quiz --content-file notes.txt --num-questions 5
python main.py quiz --content-file notes.txt --print > quiz.md
python main.py quiz                      # asks what to quiz you on

# videos, podcast episodes and arXiv papers for one topic
python main.py search --topic "page replacement" --podcasts --papers

# a day-by-day plan up to an exam; the last two days are kept for revision
python main.py plan --exam 2026-05-31
python main.py plan --exam 2026-05-31 --syllabus-id 3 --revision-days 3 --out plan.ics

python main.py progress

python main.py goals create --title "Study 30 min daily" --type daily --target 30 --unit minutes
python main.py goals list

python main.py bookmarks add --video-id "abc123" --video-title "ML Tutorial" --timestamp "15:30" --note "Key concept explanation" --topic "Machine Learning" --tags ml tutorial --importance 4
python main.py bookmarks search --query "neural networks"
python main.py bookmarks export --format markdown

# Pomodoro sessions
python main.py session start --topic "Neural Networks" --duration 25
python main.py session break --break-type short
python main.py session end --notes "Completed backpropagation review"
python main.py session stats              # the running session, plus minutes per topic so far
```

## Spaced repetition

Topics added with `--add-to-review` (or `review add`) start in the first box
and are due the next day. Each successful review moves a topic up one box,
a failed one moves it down one:

| Box | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | - | - | - | - | - | - | - |
| Days until next review | 1 | 3 | 5 | 11 | 25 | 44 | 88 |

```bash
python main.py review add --topic "Backpropagation" --description "forward and backward pass"
python main.py review add --syllabus-id 3                         # every topic of a saved syllabus
python main.py review due                                         # add --format json or csv for scripts
python main.py review start                                       # go through what's due, y or n for each
python main.py review mark --topic "Backpropagation" --success   # or --failure
python main.py review stats --topic "Backpropagation"
python main.py review remove --topic "Backpropagation"
```

Review state is stored in `data/spaced_repetition.json`. Delete it to reset.
