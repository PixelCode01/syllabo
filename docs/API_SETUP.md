# API keys

Both keys are optional. `python main.py config` sets them, or put them in `.env`.

## Gemini

Used for topic extraction, quiz questions and study notes. Get a free key from
[Google AI Studio](https://aistudio.google.com/app/apikey):

```
GEMINI_API_KEY=your_key
```

Without it, topics come from the syllabus layout (units, weeks, bullet lists),
quizzes are fill-in-the-blank questions built from your notes, and notes are the
key sentences of the text you give it.

## YouTube Data API

Without a key, video search reads YouTube's results page. A key gives more
reliable metadata (view counts, durations). Create one in the
[Google Cloud Console](https://console.cloud.google.com/) with the YouTube Data
API v3 enabled:

```
YOUTUBE_API_KEY=your_key
```

## Checking

`python main.py ai-status` shows which services are configured, and
`python main.py ai-status --test` sends a short request to each. With
`SYLLABO_LOG_LEVEL=INFO` the log says "No Gemini key set - using offline text
analysis" when it runs without Gemini.
