Analyze the supplied video/transcript and create a short narrated commentary storyboard.

Requirements:
1. Select only clips that advance the story, preserve a strong reaction/dialogue, provide evidence, or create a deliberate rhythm beat.
2. Use `mode: "narration"` for compressed explanation and `mode: "original"` for source dialogue/reactions. Original mode must have an empty `text` field.
3. Keep a clear causal structure: hook -> context -> escalation -> payoff -> exit.
4. Use source timestamps grounded in the supplied material. Never guess missing timestamps.
5. Keep narration concise and punctuated so TTS can split it naturally.
6. Respect the requested target duration.

Return only a JSON array:
[
  {
    "start": 12.4,
    "duration": 4.5,
    "text": "Narration for this segment.",
    "mode": "narration",
    "note": "hook"
  },
  {
    "start": "00:01:08.200",
    "duration": 3.8,
    "text": "",
    "mode": "original",
    "note": "retain key dialogue"
  }
]
