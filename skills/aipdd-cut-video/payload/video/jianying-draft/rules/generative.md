# Generative Editing Workflow

Do not only fill templates. Build an executable editing plan.

## Planning method

When user intent is vague (for example "做赛博朋克风"), follow:

1. Deconstruct style into concrete elements:
   neon, glitch, pace, typography, transitions, sound design.
2. Retrieve assets:
   use `scripts/asset_search.py` against relevant libraries.
3. Compose implementation:
   convert style plan into deterministic API calls.

## Time Precision Rules

- Use numeric seconds for generated timelines when possible. Keep 2-3 decimal digits. The validator also accepts HH:MM:SS.mmm for compatibility.

## Movie Commentary / Viral Summary

For long-video commentary tasks:

1. Read prompt template: `prompts/movie_commentary.md`.
2. Optimize media before analysis:
   keep <= 30 minutes, prefer 360p for model input.
3. Generate storyboard/timeline JSON via LLM.
4. Execute with existing implementation:
   `scripts/movie_commentary_builder.py`.

Example:

```bash
python <SKILL_ROOT>/scripts/movie_commentary_builder.py --video "video.mp4" --json "storyboard.json"
```

Reference implementation:

- `scripts/movie_commentary_builder.py`
- `prompts/movie_commentary.md`
