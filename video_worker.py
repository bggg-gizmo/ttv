"""Isolated offline CPU AnimateDiff inference, never a still-image slideshow."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path

def run(request):
    import torch
    from diffusers import AnimateDiffPipeline,MotionAdapter,EulerDiscreteScheduler
    from safetensors.torch import load_file
    started=time.monotonic();torch.set_num_threads(4)
    print('TTV_PROGRESS 3% Loading pinned temporal motion adapter',flush=True)
    motion=MotionAdapter();motion.load_state_dict(load_file(request['motion'],device='cpu'))
    base=Path(request['base_path']);variant='fp16' if any((base/'unet').glob('*.fp16.safetensors')) else None
    pipeline=AnimateDiffPipeline.from_pretrained(str(base),motion_adapter=motion,torch_dtype=torch.float32,
        variant=variant,local_files_only=True,feature_extractor=None,image_encoder=None).to('cpu')
    pipeline.scheduler=EulerDiscreteScheduler.from_config(pipeline.scheduler.config,timestep_spacing='trailing',beta_schedule='linear')
    pipeline.enable_vae_slicing();pipeline.enable_vae_tiling();pipeline.enable_attention_slicing('max');pipeline.set_progress_bar_config(disable=True)
    def step(pipe,index,timestep,kwargs):
        print(f'TTV_PROGRESS {15+75*(index+1)/4:.0f}% Temporal denoising step {index+1}/4',flush=True);return kwargs
    generator=torch.Generator(device='cpu').manual_seed(request['seed'])
    frames=pipeline(prompt=request['prompt'],height=request['height'],width=request['width'],num_frames=request['frames'],
        num_inference_steps=4,guidance_scale=1.,generator=generator,decode_chunk_size=1,callback_on_step_end=step).frames[0]
    print('TTV_PROGRESS 94% Encoding generated temporal frames',flush=True)
    output=Path(request['output']);pending=output.with_name(output.stem+'.encoding.mp4')
    try:
        pixels=[frame.convert('RGB').tobytes() for frame in frames]
        command=[request['ffmpeg'],'-hide_banner','-loglevel','error','-nostdin','-f','rawvideo','-pixel_format','rgb24','-video_size',f"{request['width']}x{request['height']}",'-framerate',str(request['fps']),'-i','pipe:0','-an','-c:v','libx264','-pix_fmt','yuv420p',str(pending)]
        subprocess.run(command,input=b''.join(pixels),capture_output=True,check=True,timeout=120,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        pending.replace(output)
    finally:pending.unlink(missing_ok=True)
    result=dict(output=str(output),frames=len(frames),width=request['width'],height=request['height'],fps=request['fps'],seed=request['seed'],
        base=request['base'],motion_id='animatediff-lightning-4step',temporal_diffusion=True,seconds=round(time.monotonic()-started,2),offline=True,
        distinct_generated_frames=len({hashlib.sha256(p).hexdigest() for p in pixels}))
    Path(request['report']).write_text(json.dumps(result,indent=2),encoding='utf-8');print('TTV_PROGRESS 100% MP4 saved',flush=True)
if __name__=='__main__':run(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')))
