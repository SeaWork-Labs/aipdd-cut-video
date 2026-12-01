---
name: text-subtitles
description: Rules for adding text, subtitles, captions, and styled text (花字/Flower Text).
metadata:
  tags: text, subtitles, captions, font, styled-text, flower-text
---

# Text & Subtitles

Use `add_text_simple()` for plain text, `add_styled_text()` for styled flower text (花字), `add_rich_text()` for keyword-highlighted text, or `import_srt()` for SRT subtitles.

## 1. Plain Text (普通文字)

```python
project.add_text_simple(
    text="Hello World",
    start_time="0s",
    duration="3s",
    clip_settings=draft.ClipSettings(transform_y=-0.8),  # Vertical position: -1.0 (bottom) to 1.0 (top)
    font_size=12.0,         # Scale factor (approximate)
    color_rgb=(1, 1, 1),    # RGB tuple (0-1)
    anim_in=None            # Optional animation identifier (e.g. "打字机_I")
)
```

### Constraints
- **Vertical Position (`clip_settings.transform_y`)**:
- `-0.8` is standard for subtitles.
- `0.0` is centered.
- `0.8` is for titles/headers.
- **Duration**: MUST be specified explicitly (e.g., `"3s"`).

## 2. Styled Text / Flower Text (花字)

When the user asks for **decorative text, styled text, flower text, or 花字**, note: `add_styled_text()` is **not implemented in the current wrapper**. Use `add_text_simple()` with `anim_in` animations (index: `python scripts/asset_search.py -c text_animations`), or tell the user to apply 花字 manually in Jianying.

### Style Reference (unimplemented extension, for context only)

The style IDs below are illustrative; no `data/cloud_text_styles.csv` index ships with this skill:

| style_id              | name_hint | Description                    |
| --------------------- | --------- | ------------------------------ |
| `7351316503771368713` | 红色花字1 | Red decorative style           |
| `7187739440347958589` | 红色花字2 | Red decorative style (variant) |
| `7127669365423508767` | 红色花字3 | Red decorative style (variant) |

### Usage (if extended)

```python
# NOT available in current jy_wrapper — do not call unless implemented
project.add_styled_text(
    text="This is styled!",
    style_id="7351316503771368713",   # Pick from the table above
    start_time="5s",
    duration="3s",
    transform_y=-0.8                  # Position
)
```

### How It Works (Internal)
1. A plain `TextSegment` is created (same as `add_text_simple`).
2. On `project.save()`, the patching system injects the `effectStyle` (ID + local cache path) into the `draft_info.json`.
3. The local `artistEffect` resources are stored in `assets/artistEffect/<style_id>/`.
4. Jianying reads the effect prefab and renders the styled appearance.

### AI Decision Guide
- **User says "add subtitle / 字幕"** -> Use `add_text_simple()`.
- **User says "add flower text / 花字 / styled text / decorative title"** -> `add_styled_text()` is unimplemented; use `add_text_simple()` with `anim_in`/`anim_out` animations, or guide the user to apply 花字 in Jianying manually.
- **User says "add text with effect"** -> Ask if they mean animation (use `anim_in` in `add_text_simple`) or visual style (use `add_styled_text`).

### Adding New Flower Text Styles (only if the feature is implemented)
To add more styles after implementing `add_styled_text`:
1. In Jianying, add the desired 花字 to any draft project.
2. Scan the draft JSON for the `effectStyle.id` and record it in the style table above.
3. Copy the `artistEffect/<style_id>` folder from Jianying cache to `assets/artistEffect/`.
4. Keep a personal `data/cloud_text_styles.csv` locally if you accumulate many styles (not shipped with this skill).

## 3. Auto-Layering (Anti-Collision)

If you add multiple text clips that overlap in time on the same logical track (e.g., all named "Subtitle"), the wrapper will **automatically** create new layers/tracks to prevent collision crashes.
You do not need to manually calculate tracks for overlapping text.

## 4. Rich Text & Keyword Highlighting (富文本/高亮)

Use `add_rich_text()` to highlight specific keywords within a text clip.

```python
project.add_rich_text(
    text="Wait for the 99% logic to complete.",
    highlights=[
        {"word": "99%", "color": (1, 0, 0), "bold": True, "size": 15.0}, # Red, Bold, Larger
        {"word": "logic", "italic": True}                              # Italic
    ],
    start_time="2s",
    duration="3s",
    font_size=12.0
)
```

**Note**: Highlighting is based on substring matching. If multiple matches exist, all will be highlighted.

## 4. Importing SRT Subtitles

```python
project.import_srt(os.path.expanduser("~/assets/subs.srt"), track_name="Subtitles")
```

## Data Context
- `data/cloud_text_styles.csv`: *(not shipped; personal extension only)* Index of available flower text style IDs.
- `data/text_animations.csv`: Index of available text intro/outro animations.
- `assets/artistEffect/`: Local cache of flower text effect resources (prefab, shader, textures).
