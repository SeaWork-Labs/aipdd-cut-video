# 自动剪辑工作流 SOP 与脚本思路

## 一、通用工作流（7 步）
1. 素材源：长视频/口播/素材库 → 统一转码为 1080p MP4（H.264）。
2. 脚本：提炼核心论点/钩子/分镜，形成逐字稿或大纲。
3. 匹配：按脚本匹配 B-roll、配乐、字体。
4. 剪辑：用所选工具自动分割/字幕/重构画幅。
5. 包装：封面、标题、转场、调色、水印。
6. 审核：版权、事实、字幕 Accuracy、合规标注。
7. 发布：按平台 SOP 导出规格并定时发布。

## 二、ffmpeg 批处理脚本思路（在本地环境运行）
以下为通用框架，需用户在装有 ffmpeg 的环境执行；参数按实际调整。

### 1）批量转码为统一格式
```bash
for f in input/*.mp4; do
  ffmpeg -i "$f" -vf "scale=1080:-2" -c:v libx264 -crf 23 -c:a aac -b:a 128k "output/$(basename "$f")"
done
```

### 2）横转竖（居中裁剪 9:16）
```bash
ffmpeg -i in.mp4 -vf "crop=ih*9/16:ih,scale=1080:1920" -c:a copy out_vertical.mp4
```

### 3）批量加水印
```bash
for f in output/*.mp4; do
  ffmpeg -i "$f" -i logo.png -filter_complex "overlay=W-w-20:20" "watermarked/$(basename "$f")"
done
```

### 4）按时间戳切片（高光提取）
```bash
ffmpeg -i long.mp4 -ss 00:12:30 -to 00:13:00 -c copy clip.mp4
```

## 三、自动化编排建议
- 本地：用 shell/python 串起上述步骤，配合文件监听实现"丢入即出片"。
- 云端：剪映/第三方智影 API、阿里云视频点播自动转码。
- 注意：脚本仅做合规转码/裁剪/水印，不涉及破解或侵权处理。

## 四、交付物清单（给用户）
- 工具选型 + 参数表
- 分镜/脚本大纲
- 可运行脚本（标注运行环境）
- 审核与发布 SOP
