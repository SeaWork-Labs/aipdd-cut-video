# Viral Short-Video Workflow

## Purpose

Use this workflow for viral short-video strategy, editing diagnosis, timeline design, and repair loops across Douyin, TikTok, YouTube Shorts, Kuaishou, beauty, dance, travel, product, ad, and montage edits.

## Operating Loop

Always run:

1. Analyze assets for emotion, motion, visual novelty, faces/body visibility, action changes, dead air, blur, occlusion, repetition, and audio energy.
2. Select an editing mode from the user goal.
3. Build a timeline with a 0-2 second hook.
4. Predict a viral score.
5. If score is below `0.70`, repair the edit before delivering.

Never treat high motion as automatically good. Every clip must contribute one of:

- emotional change
- body/action change
- visual novelty
- narrative information
- a reason to continue watching
- a replayable moment

## Modes

`VIRAL_MODE`: for Douyin, TikTok, YouTube Shorts, and Shorts-like edits. Structure: hook -> escalation -> peak -> loop. Typical clip length: `0.3-1.5s`.

`CINEMATIC_MODE`: for mood, beauty, fashion, travel, and film-like edits. Structure: setup -> build -> tension -> release. Typical clip length: `2-6s`.

`AD_MODE`: for paid or conversion videos. Structure: attention -> problem -> solution -> proof -> CTA. Typical clip length: `0.8-2s`.

`HYBRID_MODE`: for edits that need both style and virality.

For beauty/dance/fancam edits, prefer `HYBRID_MODE` unless the user asks for hard viral jump-cut style:

- preserve body-line/action phrases long enough to read
- cut on beat, gesture completion, pose change, eye contact, or camera whip
- let one or two hero moments breathe for `1.6-2.4s`
- use fast cuts mainly during escalation

## Asset Analysis

For each video, extract:

- duration, resolution, fps, orientation
- motion intensity over time
- sharpness/blur zones
- face/body visibility if detectable
- repeated/static zones
- likely highlights with start/end time
- audio energy if audio matters

When possible, sample frames around candidate peaks and visually inspect them. Do not rely only on numeric motion.

Classify moments:

- `hook`: strongest first impression, eye contact, unusual prop/action, striking pose, immediate movement
- `escalation`: rhythm change, gesture build, camera movement, new angle
- `peak`: best phrase, most replayable pose/action, cleanest visual impact
- `breather`: short stylish hold
- `loop_out`: ending compatible with the opening

Remove:

- repeated near-identical moments
- blurry or occluded segments
- setup with no payoff
- clips that only add duration
- static shots without emotional or visual value

## Hook Rules

The hook must appear in the first 0-2 seconds.

Useful patterns:

- result-first: strongest moment first, then build back into it
- challenge: short prompt that creates attention
- contrast: calm frame into sudden move
- identity/curiosity: call out the performer, prop, move, or unexpected detail
- loop bait: begin and end on compatible motion

Avoid generic captions if the image already speaks. Captions must add tension, context, or rhythm.

## Timeline Rules

- Cut on action, emotion change, beat, camera movement, or visual composition change.
- Keep every segment purposeful.
- Use visible variation: wide/medium/close, left/right movement, solo/group, fast/slow.
- Put a clear peak around 40-70% of runtime.
- End with either a clean payoff or a loopable motion.

Viral defaults:

- first cut: `0.7-1.5s`
- normal cut: `0.5-1.2s`
- hero hold: `1.6-2.4s`
- avoid more than 4 consecutive sub-second cuts unless the song demands it

Beauty/dance defaults:

- keep body-line phrases coherent
- do not chop the best move mid-gesture
- use one strong opening hero moment
- then alternate short cuts and hero holds
- allow micro zoom only if it improves focus

## Sound And Captions

- If source music/beat is useful, preserve it and cut to it.
- If source audio is messy, use BGM and lower source audio.
- Use audio ducking if adding voiceover.
- Add SFX sparingly and only on true hits.
- Hook captions should increase retention, not label the obvious.
- Rhythm captions should be short and timed to beat/action.
- Avoid long explanatory text on beauty/dance edits unless requested.

## Viral Score

Predict:

```text
viral_score =
  hook_strength * 1.5
  + retention_curve
  + emotional_peak
  + replay_value
  - boredom_index
  - static_ratio
```

Normalize to `0.00-1.00`.

Pass threshold: `0.70`.

Score components:

- `hook_strength`: first 2 seconds create immediate watch reason
- `retention_curve`: every segment answers "why keep watching?"
- `emotional_peak`: clear best moment
- `replay_value`: replayable for movement, beauty, surprise, detail, or rhythm
- `boredom_index`: repeated, flat, unclear segments
- `static_ratio`: weak visual or emotional change

## Repair Loop

If viral score is below `0.70`, repair before delivery:

- replace the hook with the strongest peak
- remove static/redundant clips
- reorder timeline by hook -> escalation -> peak -> loop
- reduce over-chopping if the subject needs visual readability
- add a hero hold if all cuts feel frantic
- tighten captions to short retention prompts
- use BGM or source audio strategy consistently
