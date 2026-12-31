"""Real packaged long-narration, MP3/MP4 and short neural-avatar verification."""
from pathlib import Path
import json
import os
import subprocess
import time
import traceback


def verify(destination):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    report={'ok':False,'checks':[]}
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',CUDA_VISIBLE_DEVICES='-1')
    def save(): (destination/'packaged-media-verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    def check(name, action):
        start=time.monotonic();result=action()
        report['checks'].append(dict(name=name,ok=True,seconds=round(time.monotonic()-start,2),result=result));save()
        return result
    try:
        from ttv.voice.ttv_core import synthesize,export_audio,VOICE_BY_KEY,bundled_voice_directory
        from ttv.media.avatar_studio import render_avatar
        from ttv.core.optional_engines import engine_home
        from ttv.voice.voice_cards import probe_duration
        import imageio_ffmpeg
        ffmpeg=Path(imageio_ffmpeg.get_ffmpeg_exe())
        def progress(fraction,text):
            (destination/'current-progress.txt').write_text(f'{fraction:.2%} {text}',encoding='utf-8')
        wav=destination/'long-narration.wav';mp3=wav.with_suffix('.mp3')
        def narration():
            paragraph=('This is a local narration test for Text to Various. The application reads a long script on a normal Windows computer using only its processor. '
                'Every section should be present in the finished recording, with clear speech and a continuous timeline. The completed files remain available on the portable drive. ')
            text='\n\n'.join(f'Section {i+1}. '+paragraph for i in range(24))
            synthesize(VOICE_BY_KEY['bf_emma'],bundled_voice_directory(),text,1.,wav,None,progress,lambda:False)
            export_audio(wav,mp3)
            duration=probe_duration(ffmpeg,mp3)
            assert duration and duration>300, f'Expected over five minutes of real narration, got {duration}'
            subprocess.run([str(ffmpeg),'-v','error','-i',str(mp3),'-f','null','-'],check=True,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            return dict(words=len(text.split()),seconds=duration,mp3_bytes=mp3.stat().st_size)
        check('Real long narration and decoded MP3',narration)
        portrait=engine_home()/'sadtalker/code/examples/source_image/full_body_1.png'
        def still():
            output=destination/'long-narration.mp4'
            render_avatar(portrait,wav,output,style='still',resolution=512,fps=20,progress=progress,cancelled=lambda:False)
            duration=probe_duration(ffmpeg,output)
            assert abs(duration-report['checks'][0]['result']['seconds'])<1
            subprocess.run([str(ffmpeg),'-v','error','-i',str(output),'-f','null','-'],check=True,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            return dict(seconds=duration,bytes=output.stat().st_size)
        check('Long still-image MP4 with complete narration',still)
        def neural():
            sample=destination/'short-neural.wav';output=destination/'neural-512.mp4'
            subprocess.run([str(ffmpeg),'-v','error','-y','-i',str(wav),'-t','0.64','-ac','1','-ar','16000',str(sample)],check=True,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            render_avatar(portrait,sample,output,style='neural512',resolution=512,fps=20,progress=progress,cancelled=lambda:False)
            subprocess.run([str(ffmpeg),'-v','error','-i',str(output),'-f','null','-'],check=True,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            assert output.stat().st_size>10000
            return dict(seconds=probe_duration(ffmpeg,output),bytes=output.stat().st_size)
        check('Actual short 512px CPU neural-avatar MP4',neural)
        report['ok']=True
    except Exception:
        report['error']=traceback.format_exc()
    save()
    return 0 if report['ok'] else 1
