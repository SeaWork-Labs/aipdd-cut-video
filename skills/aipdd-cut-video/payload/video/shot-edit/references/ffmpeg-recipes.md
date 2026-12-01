# shot-edit · FFmpeg 配方（ffmpeg-recipes）

> 渐进式披露：当你要改滤镜、或想知道生成的脚本“为什么这么拼”时读这篇。
> 全部为离线命令，不依赖云端/数字人。

## 1. concat 片段（拼接）

最简单：concat demuxer，把片段按顺序拼起来（需同分辨率/编码）。

```bash
# 先写 concat.txt: 每行 file '片段路径'
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy out.mp4
```

本工坊默认走更可控的 **filter_complex + xfade** 方案（见下），因为它能同时做转场/scale/混音。

## 2. scale 9:16（竖屏适配）

把任意比例素材统一到 1080x1920，保持比例并加黑边（pad）。

```bash
# 单输入
ffmpeg -i in.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1" out.mp4
```

本工坊对每段输入都先 scale+pad 到目标分辨率，保证 xfade 不报错（xfade 要求各输入同尺寸）。

## 3. 转场 xfade

xfade 把两段视频在 offset 处交叉过渡。N 段需串成链：

```bash
# 两段, 各 3s, 转场 0.5s, fade 类型
ffmpeg -i a.mp4 -i b.mp4 -filter_complex \
"[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1[v0];\
 [1:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1[v1];\
 [v0][v1]xfade=transition=fade:duration=0.5:offset=2.5[x]" \
-map "[x]" out.mp4
```

- `offset` = 前段时长 - 转场时长（多段链时减去已用转场数×时长）。
- 常用 transition：`fade` / `slideleft` / `slideright` / `circlecrop` / `wipeleft` / `fadeblack` / `smoothup` / `rectcrop`。
- 本工坊由 `edit_ffmpeg.py` 按时间线自动计算每条 offset 并串链。

## 4. 字幕烧录 subtitles

把 `.srt` / `.ass` 烧录成硬字幕（需 ffmpeg 编译带 libass / `--enable-libass`）。

```bash
# 路径含冒号/空格时需转义: 冒号 -> \: , 单引号 -> \'
ffmpeg -i in.mp4 -vf "subtitles='subs/ep01.srt'" out.mp4
# 自定义样式(.ass 更方便)
ffmpeg -i in.mp4 -vf "subtitles='subs/ep01.ass':force_style='FontSize=28,PrimaryColour=&H00FFFFFF&'" out.mp4
```

本工坊在视频链末尾追加 `subtitles='<path>'` 滤镜；路径自动转义。

## 5. 配音混音 amix

把多路音频混成一路。`amix=inputs=N` 指定路数。

```bash
# 片段音轨 + 配音
ffmpeg -i clip.mp4 -i voice.wav -filter_complex \
"[0:a][1:a]amix=inputs=2:duration=longest:dropout_transition=0[a]" -map 0:v -map "[a]" out.mp4
# 再叠 BGM(降音量)
ffmpeg -i clip.mp4 -i voice.wav -i bgm.mp3 -filter_complex \
"[0:a][1:a]amix=inputs=2[a1];[2:a]volume=0.3[bgm];[a1][bgm]amix=inputs=2[a]" -map 0:v -map "[a]" out.mp4
```

本工坊：各片段音轨 `amix` → 再与 0.3 音量 BGM `amix`（若提供 --music）。

## 6. 输出封装

```bash
-c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart out.mp4
```

`yuv420p` 保证兼容性；`+faststart` 利于网络播放。这正是本工坊 `ffmpeg_run.*` 的输出参数。
