"""Align offline narration to existing chapters and keep original video intact."""
from pathlib import Path
import json
import subprocess
import wave

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'artifacts/system-demo'
FF = Path('E:/System_Folder/Desktop/工具/快捷工具/AsrTools-v1.1.0/ffmpeg.exe')

def run(args):
    result = subprocess.run([str(FF), '-hide_banner', '-loglevel', 'error', '-y', *args], capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.decode('utf-8', 'replace'))

def main():
    manifest = json.loads((OUT/'edit-manifest.json').read_text(encoding='utf-8'))
    voice_dir = OUT/'voice'
    concat = []
    for scene in manifest['scenes']:
        source = voice_dir/f'{scene["id"]}.wav'
        if not source.exists():
            raise FileNotFoundError(f'Missing narration: {source}')
        with wave.open(str(source), 'rb') as wav:
            duration = wav.getnframes()/wav.getframerate()
        if duration < .2:
            raise RuntimeError(f'Empty narration: {source}')
        target = scene['final_duration']
        speed = max(1, duration/(target-.85))
        if speed > 1.5:
            raise RuntimeError(f'Narration too long for chapter {scene["id"]}; shorten the text.')
        destination = voice_dir/f'{scene["id"]}-aligned.wav'
        filt = f'atempo={speed:.6f},loudnorm=I=-17:TP=-2:LRA=7,aresample=48000,adelay=500|500,apad,atrim=duration={target},afade=t=out:st={target-.15}:d=0.15'
        run(['-i',str(source),'-af',filt,'-ar','48000','-ac','2','-c:a','pcm_s16le',str(destination)])
        concat.append(f"file '{destination.name}'")
        print(f'Aligned {scene["id"]}; speech rate {speed:.2f}x',flush=True)
    playlist = voice_dir/'concat-voice.txt'
    playlist.write_text('\n'.join(concat),encoding='utf-8')
    narration = OUT/'中文解说.wav'
    run(['-f','concat','-safe','0','-i',str(playlist),'-c:a','pcm_s16le',str(narration)])
    original = OUT/'恒智数字工厂_数字孪生系统演示.mp4'
    final = OUT/'恒智数字工厂_数字孪生系统演示_中文配音版.mp4'
    # Preserve video, chapter markers, captions and the original subtitle-only file.
    run(['-i',str(original),'-i',str(narration),'-filter_complex',
         '[0:a]volume=0.20[music];[1:a][music]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]',
         '-map','0:v:0','-map','[a]','-map_metadata','0','-map_chapters','0',
         '-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2',
         '-t',str(manifest['duration']),'-movflags','+faststart',str(final)])
    result = subprocess.run([str(FF),'-hide_banner','-i',str(final),'-af','volumedetect','-f','null','NUL'],capture_output=True)
    (OUT/'narration-verification.log').write_bytes(result.stderr)
    if result.returncode:
        raise RuntimeError('Narrated video decode verification failed.')
    print(f'完成：{final}',flush=True)

if __name__ == '__main__':
    main()
