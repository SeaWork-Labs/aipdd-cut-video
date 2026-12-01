# Narrated video editing workflow

## 1. Analyze the source

Obtain trustworthy scene timestamps from the video, transcript, SRT, or a visual analysis tool. Build a scene table containing:

- source start time
- usable duration
- characters/action
- key dialogue
- narrative function
- visual quality

Do not estimate timestamps from memory.

## 2. Design the short-video structure

Default structure for a 45–90 second commentary video:

1. Hook: strongest conflict, reveal, question, or consequence.
2. Context: minimum information required to understand the situation.
3. Escalation: two or more causal steps, not disconnected highlights.
4. Payoff: reveal, reversal, result, or emotional peak.
5. Exit: concise conclusion or a loopable unresolved beat.

Use original sound for dialogue, reactions, screams, reveals, and punchlines. Use narration to compress setup, explain causality, bridge time, or remove dead air.

## 3. Write storyboard JSON

Use numeric seconds when possible. Each entry supports:

- `start`: source start in seconds or `HH:MM:SS.mmm`
- `duration`: source duration in seconds
- `text`: narration text; empty for original sound
- `mode`: `narration` or `original`
- `note`: optional editing rationale

Keep entries in final timeline order. Avoid overlapping source ranges unless repetition is deliberate.

## 4. Validate and dry-run

```bash
python <SKILL_ROOT>/scripts/storyboard_validator.py storyboard.json --video input.mp4
python <SKILL_ROOT>/scripts/movie_commentary_builder.py --video input.mp4 --json storyboard.json --dry-run
```

Fix errors before creating a draft. Warnings about long narration, repeated ranges, or very short clips require review.

## 5. Build

Subtitle-only:

```bash
python <SKILL_ROOT>/scripts/movie_commentary_builder.py --video input.mp4 --json storyboard.json --name Project_Name
```

TTS narration plus subtitles:

```bash
python <SKILL_ROOT>/scripts/movie_commentary_builder.py --video input.mp4 --json storyboard.json --name Project_Name --tts --speaker zh_male_huoli
```

Optional BGM:

```bash
... --bgm background_music.mp3
```

## 6. Acceptance checks

- Draft exists and opens in JianYing.
- Main video track contains every planned scene in final order.
- Original-sound scenes contain no generated narration.
- Narration and subtitles start at the same timeline position.
- No narration overlaps the next scene.
- No unintended repeated clip appears more than once.
- BGM is on an audio track and does not replace narration.
- Final duration matches the requested range.

Use `draft_inspector.py` after every build. Export only after the draft passes these checks.
