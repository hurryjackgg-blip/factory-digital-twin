"""Create contact sheets for local reference videos using an existing FFmpeg."""
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts' / 'system-demo'
OUT.mkdir(parents=True, exist_ok=True)
FF = r'E:\System_Folder\Desktop\工具\快捷工具\AsrTools-v1.1.0\ffmpeg.exe'
FONT = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 18)
for index, (name, times) in enumerate([
    ('瓶盖流水线三维模型+前端+后端.mp4', [5, 30, 60, 90, 120, 150, 180, 210]),
    ('AQUA_PURE_v11_项目视频_完整版.mp4', [3, 15, 30, 45, 60, 75, 90, 105]),
]):
    sheet = Image.new('RGB', (1280, 4 * 390), '#0b1522')
    draw = ImageDraw.Draw(sheet)
    for frame, second in enumerate(times):
        dest = OUT / f'reference-{index}-{frame}.jpg'
        command = [FF, '-hide_banner', '-loglevel', 'error', '-y', '-ss', str(second), '-i', str(ROOT.parent / name), '-frames:v', '1', '-vf', 'scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:(ow-iw)/2:(oh-ih)/2', str(dest)]
        result = subprocess.run(command, capture_output=True)
        if result.returncode or not dest.exists():
            continue
        x, y = frame % 2 * 640, frame // 2 * 390
        sheet.paste(Image.open(dest), (x, y))
        draw.text((x+14, y+363), f'{name}  /  {second:02d}s', font=FONT, fill='#b5d8ed')
    sheet.save(OUT / f'reference-{index}-contact.jpg')
    print(OUT / f'reference-{index}-contact.jpg')
