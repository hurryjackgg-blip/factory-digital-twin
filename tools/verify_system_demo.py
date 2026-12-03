from pathlib import Path
import json
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'artifacts/system-demo'
FF = r'E:\System_Folder\Desktop\工具\快捷工具\AsrTools-v1.1.0\ffmpeg.exe'
final = OUT/'恒智数字工厂_数字孪生系统演示.mp4'
manifest = json.loads((OUT/'edit-manifest.json').read_text(encoding='utf-8'))
sheet = Image.new('RGB',(1920,4*304),'#081422')
draw = ImageDraw.Draw(sheet)
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
for i, scene in enumerate(manifest['scenes']):
    sample = scene['start']+min(4,scene['final_duration']/2)
    dest = OUT/f'qa-{scene["id"]}.jpg'
    subprocess.run([FF,'-hide_banner','-loglevel','error','-y','-ss',str(sample),'-i',str(final),'-frames:v','1','-vf','scale=480:270',str(dest)],check=True)
    x,y=i%4*480,i//4*304
    sheet.paste(Image.open(dest),(x,y))
    draw.text((x+8,y+275),f'{int(sample)//60:02d}:{int(sample)%60:02d}  {scene["title"]}',font=font,fill='#b6d2e1')
sheet.save(OUT/'成片检查缩略图.jpg')
result = subprocess.run([FF,'-hide_banner','-i',str(final),'-af','volumedetect','-f','null','NUL'],capture_output=True)
(OUT/'verification.log').write_bytes(result.stderr)
if result.returncode: raise RuntimeError('Full decode verification failed')
print(result.stderr.decode('utf-8','replace')[-2800:])
print('VERIFIED', final.stat().st_size, 'bytes')
