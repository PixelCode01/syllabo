"""Pull topics out of a syllabus by its structure, without any AI.

Handles the common layouts:
  Unit 1: Title / Week 2 - Title / Module 3. Title / Chapter 4 Title   -> topics
  Unit 1: a, b, c                                                        -> topics a, b, c
  Unit 1: Title: a, b, c                                                 -> Title, subtopics a, b, c
  - bullet / * bullet / 1. numbered / 1) numbered                       -> subtopics
  Title: a, b, c (a single line)                                         -> topics a, b, c
A plain line followed by bullets is treated as a heading too.
"""
import re
from typing import Dict, List

HEADING_RE = re.compile(
    r"^\s*(?:unit|week|module|chapter|part|section|topic|lecture|lesson)\s*[-#]?\s*[\dIVXivx]+\s*[:.)\-–—]?\s*(.*)$",
    re.IGNORECASE,
)
BULLET_RE = re.compile(r"^\s*(?:[-*•▪◦]|\d+[.)]|[a-z][.)])\s+(.*)$")
SKIP_RE = re.compile(r"^(course|syllabus|subject|semester|credits?|instructor|prerequisites?|grading|assessment|textbooks?|references?)\b", re.IGNORECASE)
MAX_TOPICS = 12
SKIPPED = {"subtopics": []}  # swallows bullets under a skipped label


def _clean(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip(" \t:-–—.;,")
    return text[:1].upper() + text[1:] if text else text


def _split_list(text: str) -> List[str]:
    # Commas, semicolons and "and" inside brackets stay together.
    def mask(m):
        s = m.group(0).replace(",", "\0").replace(";", "\1")
        return re.sub(r"\band\b", "\2", s)

    masked = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", mask, text)
    parts = re.split(r",|;|\band\b(?=[^,]*$)", masked)
    parts = [x.replace("\0", ",").replace("\1", ";").replace("\2", "and") for x in parts]
    return [p for p in (_clean(x) for x in parts) if len(p) > 2]


# "... lists. Unit 2: Trees" -> a line break before "Unit 2", for syllabi
# pasted as one paragraph. Numbered markers only, so prose isn't split.
INLINE_HEADING_RE = re.compile(
    r"(?<=\S)\s+(?=(?:unit|week|module|chapter|lecture|lesson)\s*[-#]?\s*\d+\s*[:.)\-–—])",
    re.IGNORECASE,
)


def extract_outline(text: str) -> List[Dict]:
    text = INLINE_HEADING_RE.sub("\n", text)
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    topics: List[Dict] = []
    current = None

    def add(name: str) -> Dict:
        entry = {"name": name, "subtopics": [], "description": ""}
        topics.append(entry)
        return entry

    for i, line in enumerate(lines):
        heading = HEADING_RE.match(line)
        bullet = BULLET_RE.match(line)
        if heading and _clean(heading.group(1)):
            body = heading.group(1)
            next_is_bullet = i + 1 < len(lines) and BULLET_RE.match(lines[i + 1])
            title, _, rest = body.partition(":")
            items = _split_list(rest if rest else body)
            # Needs a comma or semicolon: "Searching and sorting algorithms" is one topic.
            if not next_is_bullet and len(items) >= 2 and re.search(r"[,;]", rest or body):
                if rest and _clean(title):
                    # "Unit 2: Memory: paging, segmentation" -> Memory, with subtopics
                    current = add(_clean(title))
                    current["subtopics"].extend(items)
                else:
                    # "Unit 2: Paging, segmentation" -> two topics, if they fit (below)
                    current = add(_clean(body))
                    current["subtopics"].extend(items)
                    current["split"] = True
                continue
            current = add(_clean(body))
        elif bullet:
            item = _clean(bullet.group(1))
            if not item:
                continue
            if current is None:
                add(item)
            elif current is not SKIPPED:
                current["subtopics"].append(item)
        else:
            next_is_bullet = i + 1 < len(lines) and BULLET_RE.match(lines[i + 1])
            if SKIP_RE.match(line.strip()):
                # "Textbook: Author, Title" or "Prerequisites: X, Y" isn't a topic,
                # and neither are bullets under it.
                current = SKIPPED
                continue
            if ":" in line and not next_is_bullet:
                title, rest = line.split(":", 1)
                items = _split_list(rest)
                if len(items) >= 2:
                    for item in items:
                        add(item)
                    current = None
                    continue
            if next_is_bullet:
                current = add(_clean(line.split(":", 1)[0]))

    # A course title followed only by bullets: the bullets are the topics.
    if (len(topics) == 1 and len(topics[0]["subtopics"]) >= 2 and not HEADING_RE.match(lines[0])
            and topics[0]["name"] == _clean(lines[0].split(":", 1)[0])):
        topics = [{"name": s, "subtopics": [], "description": ""} for s in topics[0]["subtopics"]]

    # Units that are only a list become one topic per item, unless that
    # would push later units past MAX_TOPICS.
    if sum(len(t["subtopics"]) if t.get("split") else 1 for t in topics) <= MAX_TOPICS:
        topics = [new for t in topics for new in (
            [{"name": s, "subtopics": [], "description": ""} for s in t["subtopics"]]
            if t.get("split") else [t])]
    for topic in topics:
        topic.pop("split", None)

    for topic in topics:
        topic["subtopics"] = topic["subtopics"][:6]
        if topic["subtopics"]:
            topic["description"] = ", ".join(topic["subtopics"])
    seen, unique = set(), []
    for topic in topics:
        if topic["name"].lower() not in seen:
            seen.add(topic["name"].lower())
            unique.append(topic)
    return unique[:MAX_TOPICS]
