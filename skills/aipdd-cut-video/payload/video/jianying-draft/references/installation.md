# Installation and environment

## Requirements

- Windows 10/11 with JianYing Pro is the primary supported environment.
- macOS draft creation is experimental; automated UI export is Windows-oriented.
- Python 3.10 or newer.
- FFmpeg/FFprobe available in `PATH`.
- MediaInfo installed. The Python package alone may not include the native MediaInfo library on every platform.

Install Python packages:

```bash
python -m pip install -r <SKILL_ROOT>/requirements.txt
```

Run diagnostics:

```bash
python <SKILL_ROOT>/scripts/api_validator.py --json
```

## Draft location

The Skill detects common JianYing draft directories. Override detection when necessary:

```bat
set JY_PROJECTS_ROOT=D:\path\to\com.lveditor.draft
```

```bash
export JY_PROJECTS_ROOT="/path/to/com.lveditor.draft"
```

Use `JY_SKILL_ROOT` only when a generated business script cannot find the installed Skill automatically.

## TTS

The default TTS route uses Edge TTS and requires network access. Select a voice listed in `data/tts_speakers.csv`. A narration build can be run without `--tts` to create subtitle-only drafts.

## Cloud materials

The public package contains metadata only and strips signed download URLs and local caches. Do not copy JianYing member assets into a public Skill. Dynamic URL lookup remains opt-in through:

```bat
set JY_ALLOW_CLOUD_RESOLVE=1
```

Enable it only when the user has permission to use the requested asset.
