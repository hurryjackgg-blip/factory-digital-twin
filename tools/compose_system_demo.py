"""Build a narrated, captioned demonstration from locally recorded system UI."""
from pathlib import Path
import json
import subprocess
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts/system-demo'
FF = r'E:\System_Folder\Desktop\工具\快捷工具\AsrTools-v1.1.0\ffmpeg.exe'
FONT = 'C:/Windows/Fonts/msyh.ttc'
BOLD = 'C:/Windows/Fonts/msyhbd.ttc'

NARRATION = {
    '00-intro': '恒智数字工厂，压印分拣包装产线数字孪生系统。让产线看得见，让状态可追溯，让控制有反馈。',
    '01-overview': '从生产总览出发，集中查看产量、设备状态与关键指标。以下画面来自本地运行系统，数据由设备模拟器提供。',
    '02-twin': '进入三维数字孪生工作台，查看整条产线。支持旋转观察、切换视角，并将设备状态同步到三维场景。',
    '03-feeder': '聚焦压印上料工序。在三维场景中观察上料与输送过程，同时查看所选设备的实时参数。',
    '04-press': '定位压印成型单元，观察加工机构动作。右侧同步显示设备运行状态、节拍与气压。',
    '05-weigh': '沿工艺流程进入成品称重区域，将三维工序位置与设备遥测数据对应起来。',
    '06-pack': '继续查看分拣包装工序，形成从压印上料，到称重、分拣与包装的完整产线视图。',
    '07-control': '接下来演示产线启停。点击停止后，设备回传执行结果，模型随运行状态停止。再次启动，观察回执与产线恢复，形成指令、执行、反馈的闭环。',
    '08-history': '设备实时数据支持历史回溯。拖动时间轴，画面固定在选定的历史区间，便于检查状态变化。点击返回实时，即可继续跟随最新采样。',
    '09-sensors': '安全联锁中心汇总现场传感器状态，覆盖异物、人身、消防、供电与漏电等监测场景。',
    '10-trigger': '这里使用本地模拟器触发火灾事件，演示安全联锁逻辑，不代表真实现场消防测试。',
    '11-interlock': '触发后，安全控制器上报联锁动作、主电源切断，以及报警、排风和喷淋状态。',
    '12-reset': '安全事件需要人工复位。复位后等待人工启动，避免异常解除后产线自动重启。',
    '13-analytics': '统计分析页面汇总运行与生产数据，为产量分析、设备状态追踪和异常排查提供依据。',
    '14-finale': '从三维可视化，到实时数据，再到控制与安全联锁，构建可观察、可追溯的数字化产线。',
    '15-outro': '恒智数字工厂。以三维映射产线，以数据连接设备。感谢观看。',
}

def run(args):
    result = subprocess.run(args, cwd=ROOT, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.decode('utf-8', 'replace')[-8000:])

def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)

def card(name, closing=False):
    bg = Image.open(OUT/'14-finale.jpg').convert('RGB').filter(ImageFilter.GaussianBlur(11))
    shade = Image.new('RGBA', bg.size, (3, 12, 24, 202))
    bg = Image.alpha_composite(bg.convert('RGBA'), shade)
    d = ImageDraw.Draw(bg)
    for x in range(0, 1920, 80):
        d.line((x, 0, x, 1080), fill='#102635')
    for y in range(0, 1080, 80):
        d.line((0, y, 1920, y), fill='#102635')
    d.rectangle((140, 230, 220, 237), fill='#3ad8cd')
    d.text((140, 275), 'HENGZHI  /  DIGITAL TWIN', font=font(27), fill='#62c7d0')
    d.text((132, 346), '恒智数字工厂', font=font(96, True), fill='#eefaff')
    d.text((140, 485), '压印分拣包装产线 · 数字孪生系统', font=font(39), fill='#b1d0e0')
    d.text((140, 605), '以三维映射产线，以数据连接设备' if closing else '三维可视化  /  实时遥测  /  控制联动  /  安全联锁', font=font(29), fill='#57d7cf')
    d.line((140, 720, 1780, 720), fill='#294353', width=2)
    d.text((140, 772), '感谢观看' if closing else '系统功能演示', font=font(31, True), fill='#d5e8f3')
    d.text((140, 845), '本地运行实录 · 设备模拟数据 · 非真实现场控制或安全认证测试', font=font(24), fill='#8da7ba')
    d.text((140, 985), 'DIGITAL FACTORY   /   VISIBLE · CONNECTED · TRACEABLE', font=font(19), fill='#678da4')
    bg.convert('RGB').save(OUT/f'{name}.png')

def overlay(scene, index):
    im = Image.new('RGBA', (1920, 1080))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 1920, 70), fill=(4, 13, 24, 250))
    d.rectangle((0, 990, 1920, 1080), fill=(4, 13, 24, 247))
    d.rectangle((35, 21, 41, 49), fill='#3ad8cd')
    d.text((58, 19), f'{index:02d}  /  {scene["title"]}', font=font(25, True), fill='#def2fa')
    d.text((1380, 25), '本地系统实录  ·  设备模拟数据', font=font(20), fill='#83b9c9')
    im.save(OUT/f'{scene["id"]}-overlay.png')

def ass_time(t):
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f'{int(h)}:{int(m):02}:{s:05.2f}'

def subtitles(scene_id, duration):
    text = NARRATION[scene_id]
    parts = [x for x in text.replace('。', '。|').split('|') if x]
    # Each spoken sentence is placed as a separate centered caption.
    total = sum(len(x) for x in parts)
    audio_seconds = wav_duration(OUT/'audio'/f'{scene_id}.wav')
    stamp = .5
    lines = []
    for part in parts:
        end = stamp + audio_seconds * len(part)/total
        # ASS explicit wrap keeps Chinese text within a safe readable width.
        if len(part) > 46:
            midpoint = len(part)//2
            pivot = part.rfind('，', 10, midpoint+8)
            if pivot < 0: pivot = midpoint
            part = part[:pivot+1] + r'\N' + part[pivot+1:]
        lines.append(f'Dialogue: 0,{ass_time(stamp)},{ass_time(min(end, duration-.1))},Default,,0,0,0,,{part}')
        stamp = end
    header = '''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Microsoft YaHei,29,&H00F8F5EA,&H000000FF,&H00150904,&H00150904,0,0,0,0,100,100,0,0,1,1.5,0,2,90,90,25,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    (OUT/f'{scene_id}.ass').write_text(header+'\n'.join(lines), encoding='utf-8-sig')

def wav_duration(path):
    with wave.open(str(path), 'rb') as audio:
        return audio.getnframes()/audio.getframerate()

def prepare():
    (OUT/'audio').mkdir(exist_ok=True)
    (OUT/'edited').mkdir(exist_ok=True)
    (OUT/'narration.json').write_text(json.dumps(NARRATION, ensure_ascii=False, indent=2), encoding='utf-8-sig')
    card('00-intro'); card('15-outro', True)
    print('Prepared narration and title cards.', flush=True)

def soundtrack():
    """Original restrained electronic underscore; no borrowed reference audio."""
    sr = 48000
    cursor = 0
    for sid, text in NARRATION.items():
        duration = max(7.0, len(text)/4.7)
        t = np.arange(int(duration*sr), dtype=np.float64)/sr
        signal = np.zeros(t.shape)
        chords = [(146.83, 220.0, 293.66, 349.23), (130.81, 196.0, 261.63, 329.63), (116.54,174.61,233.08,293.66), (130.81,196.0,261.63,349.23)]
        for j in range(int(duration//4.8)+1):
            mask = (t >= j*4.8) & (t < (j+1)*4.8)
            local = t[mask] - j*4.8
            env = np.minimum(1,local/.55)*np.minimum(1,(4.8-local)/.8)
            for k, freq in enumerate(chords[(cursor+j)%4]):
                signal[mask] += .015*env*np.sin(2*np.pi*freq*t[mask]+k*.4)
        # Soft eight-note pulse and an understated low beat.
        beat = np.mod(t, .6)
        signal += .025*np.exp(-beat*18)*np.sin(2*np.pi*(55*beat+2*(1-np.exp(-beat*20))))
        pulse = np.mod(t, .3)
        signal += .006*np.exp(-pulse*30)*np.sin(2*np.pi*880*t)
        edge = np.minimum(1,t/.7)*np.minimum(1,(duration-t)/.9)
        signal *= edge
        stereo = np.column_stack((signal, signal*.97))
        with wave.open(str(OUT/'audio'/f'{sid}.wav'),'wb') as audio:
            audio.setnchannels(2); audio.setsampwidth(2); audio.setframerate(sr)
            audio.writeframes((stereo*32767).astype('<i2').tobytes())
        cursor += int(duration/4.8)
    print('Original electronic underscore generated. Subtitle edition; no narration.',flush=True)

def compose():
    (OUT/'edited-final').mkdir(exist_ok=True)
    captured = json.loads((OUT/'capture-manifest.json').read_text(encoding='utf-8'))['scenes']
    scenes = [{'id':'00-intro','title':'恒智数字工厂','duration':8}] + captured + [{'id':'15-outro','title':'感谢观看','duration':7}]
    total = 0
    chapter_metadata = [';FFMETADATA1', 'title=恒智数字工厂｜数字孪生系统演示', 'comment=本地运行实录，数据由设备模拟器提供；安全场景为模拟演示。']
    concat = []
    for i, scene in enumerate(scenes):
        sid = scene['id']
        duration = round(max(scene['duration'], wav_duration(OUT/'audio'/f'{sid}.wav')+1.2), 2)
        subtitles(sid, duration)
        output = OUT/'edited-final'/f'{sid}.mp4'
        print(f'ENCODE {sid} {duration}s', flush=True)
        args = [FF, '-hide_banner','-loglevel','error','-y']
        is_card = i == 0 or i == len(scenes)-1
        if is_card:
            args += ['-loop','1','-framerate','30','-i',str(OUT/f'{sid}.png')]
        else:
            overlay(scene, i)
            args += ['-i',str(ROOT/scene['file']),'-loop','1','-i',str(OUT/f'{sid}-overlay.png')]
        args += ['-i',str(OUT/'audio'/f'{sid}.wav')]
        sub_path = f'artifacts/system-demo/{sid}.ass'
        fade_out = max(0, duration-.28)
        if is_card:
            filt = f'[0:v]fps=30,subtitles={sub_path},fade=t=in:st=0:d=0.4,fade=t=out:st={fade_out}:d=0.28[v]'
            audio_index = 1
        else:
            filt = f'[0:v]fps=30,tpad=stop_mode=clone:stop_duration={duration},setsar=1[b];[b][1:v]overlay=0:0,subtitles={sub_path},fade=t=in:st=0:d=0.22,fade=t=out:st={fade_out}:d=0.28[v]'
            audio_index = 2
        filt = filt.replace('[v]', ',scale=in_range=auto:out_range=tv,format=yuv420p,setparams=range=limited[v]')
        filt += f';[{audio_index}:a]volume=9dB,adelay=500|500,apad,atrim=duration={duration},afade=t=out:st={duration-.25}:d=0.25[a]'
        args += ['-filter_complex',filt,'-map','[v]','-map','[a]','-t',str(duration),'-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-color_range','tv','-r','30','-c:a','aac','-b:a','160k','-ar','48000','-ac','2','-movflags','+faststart',str(output)]
        run(args)
        concat.append(f"file 'edited-final/{sid}.mp4'")
        chapter_metadata += ['[CHAPTER]','TIMEBASE=1/1000',f'START={int(total*1000)}',f'END={int((total+duration)*1000)}',f'title={scene["title"]}']
        scene['final_duration'] = duration
        scene['start'] = round(total, 2)
        total += duration
    (OUT/'concat.txt').write_text('\n'.join(concat), encoding='utf-8')
    (OUT/'chapters.ffmeta').write_text('\n'.join(chapter_metadata), encoding='utf-8')
    final = OUT/'恒智数字工厂_数字孪生系统演示.mp4'
    run([FF,'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(OUT/'concat.txt'),'-i',str(OUT/'chapters.ffmeta'),'-map_metadata','1','-map_chapters','1','-c','copy','-movflags','+faststart',str(final)])
    (OUT/'edit-manifest.json').write_text(json.dumps({'duration':total,'scenes':scenes},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'FINAL {final}\nDURATION {total:.2f}s',flush=True)

if __name__ == '__main__':
    import sys
    if '--prepare' in sys.argv: prepare()
    elif '--soundtrack' in sys.argv: soundtrack()
    else: compose()
