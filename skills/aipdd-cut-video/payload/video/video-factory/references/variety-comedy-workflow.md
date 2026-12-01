# Variety / Comedy Workflow

## Purpose

Use this workflow for story-first variety, comedy, sketch, talk-show, and reaction edits. The edit should make the viewer understand the comedic mechanism, not merely see a collection of loud moments.

## Step 1: Full Subtitle And Content Read

Inspect the full video before planning. Extract:

- on-screen subtitles with timestamps
- spoken dialogue with timestamps
- scene setup
- characters and relationships
- simple audience-facing names
- what each person wants
- the single main comedic driver
- key dialogue/subtitle lines
- plot progression
- emotional turns
- original punchlines
- original-audio moments that must stay
- proof shots that the viewer must see
- dead zones that narration can compress

If OCR/ASR is unreliable, sample frames and audio in chronological order and mark uncertain dialogue clearly.

Deliver:

- `subtitle_dialogue_map.md` or equivalent structure
- `story_understanding.md`

Do not select highlights or write narration until this map exists.

## Step 2: Main Driver Lock

Identify the one sentence that drives the clip.

Examples:

- A serious mission keeps forcing two partners into awkward romantic-looking poses.
- A character's reaction becomes dangerous, but every new stimulus makes suppression harder.
- Everyone acts logical until one visual fact keeps breaking the logic.

Treat every setup, side joke, reaction, and payoff as serving or not serving this driver. If the user corrects the driver, rewrite the plan around the corrected driver.

## Step 3: Joke / Reversal Extraction

List a tight set of candidate beats:

- conflict
- embarrassment
- misunderstanding
- status reversal
- escalating absurdity
- physical comedy
- reaction shot
- payoff
- callback or loop ending

For each beat, include:

- source timestamp
- exact subtitle/dialogue or visual action
- what happens
- why it is funny or important
- which part of the main driver it serves
- whether original audio should stay
- whether the shot is required evidence
- whether it can become a hook
- confidence level

Stop for user review before moving on.

## Step 4: Hook Confirmation

After user review, propose hook options.

Hook rules:

- continuous original-video segment
- under 3 seconds by default
- no montage inside the hook
- no synthetic reconstruction
- can be moved to the front
- should create a question or promise for the rest of the edit

If the hook needs context, add one short voiceover line after it, not before it.

## Step 5: Voiceover Review

After hook confirmation, produce 2-3 voiceover versions. Include:

- hook follow-up line options
- recommended full voiceover
- subtitle text derived from the script
- source/timeline mapping for every line
- which lines are bridges
- which moments must remain original audio

Stop with `WAITING_VOICEOVER_REVIEW` unless the user explicitly asks to proceed.

## Step 6: Voiceover Lead-In Editing

For story commentary edits, do not narrate over the exact punchline or plot moment the viewer should watch.

Preferred pattern:

1. Voiceover lead-in: show the few seconds immediately before the target scene; mute or lower original audio; add light BGM; place narration/subtitle.
2. Original payoff scene: narration stops; continue into the same source scene; restore original audio.
3. Do not replay the lead-in seconds in the payoff scene.
4. Track consumed source ranges and avoid duplicate playback.

Good pattern: voiceover content comes first, then the matching original footage completes the beat.

Bad patterns:

- narration explains the key moment while it is already playing
- narration lead-in and original scene repeat the same source seconds
- narration ends and jumps to a visually unrelated rough match

## Character Naming

Use simple names that are easy for short-video viewers:

- default main male: `老王`
- default main female: `小美`
- additional roles: `老张`, `小李`, `导演`, `徒弟`, `老板`, `同事`, or another plain name

Ask the user to confirm or correct names. Do not use real actor names unless requested.

## Punchy Chinese Commentary

For comedic voiceover, prefer:

- colloquial setup plus sharp reversal
- short punchlines
- creator-like rhythm
- meme-native phrasing when it helps the joke

Avoid flat summary lines unless rewritten with a stronger comedic turn.

## Original Footage Preservation

Preserve original footage when:

- expression is the joke
- timing or subtitle delivery is the punchline
- status changes visually
- physical comedy happens
- payoff resolves setup
- the shot proves the central mechanism

Compress with voiceover when:

- the scene repeats the same information
- setup has no visual payoff
- a long action can be summarized without losing the joke

## Editable Delivery

For Jianying/CapCut-ready drafts, keep tracks editable:

- visual track
- original audio
- voiceover
- BGM
- voiceover subtitles

Flattened preview is optional, not the main review artifact.
