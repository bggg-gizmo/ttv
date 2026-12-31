"""Desktop model/tensor imports. Never loads pickle or executes model repository code."""
from __future__ import annotations
import json
from pathlib import Path
import re
import shutil

FAT32_MAX_FILE = 4 * 1024**3 - 1


def _fits_fat32(path):
    if path.stat().st_size > FAT32_MAX_FILE:
        raise ValueError(f"{path.name} exceeds FAT32's 4 GiB per-file limit; use a supported sharded model format")


def _name(path):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", Path(path).stem)[:90] or "local-model"


def inspect_tensor(path):
    from safetensors import safe_open
    with safe_open(str(path),framework="pt",device="cpu") as handle:
        keys=list(handle.keys())
        if not keys:raise ValueError("The safetensors file is empty")
        if any("lora_" in k.lower() or ".lora_a." in k.lower() for k in keys):
            if any("lora_te2" in k.lower() or "text_encoder_2" in k.lower() for k in keys):
                raise ValueError("This SDXL adapter does not match the SD 1.5 baseline pipelines")
            for key in keys:
                if "attn2_to_k" in key and "lora_down" in key:
                    shape=handle.get_slice(key).get_shape()
                    if len(shape)==2 and shape[1]!=768:raise ValueError("This adapter's text dimensions do not match SD 1.5")
            return "lora"
        shapes=[tuple(handle.get_slice(k).get_shape()) for k in keys[:8]]
        if len(keys)<=8 and all(shape and shape[-1]==768 and len(shape)<=2 for shape in shapes):return "embedding"
        if any(k.startswith("conditioner.embedders.") for k in keys):raise ValueError("This is an SDXL checkpoint; choose a baseline SD 1.5 checkpoint")
        if any(k.startswith("model.diffusion_model.") for k in keys):
            for key in keys:
                if key.endswith("attn2.to_k.weight") and handle.get_slice(key).get_shape()[1]!=768:
                    raise ValueError("Choose an SD 1.5 checkpoint (768-dimension text encoder)")
            return "checkpoint"
        raise ValueError("Choose an SD 1.5 checkpoint, compatible LoRA, or 768-dimension embedding")


def copy_file(source,target,progress,cancelled):
    source,target=Path(source),Path(target)
    if target.exists():raise FileExistsError("Already installed: "+target.name)
    target.parent.mkdir(parents=True,exist_ok=True)
    size=source.stat().st_size
    if shutil.disk_usage(target.parent).free<size+128*1024**2:raise OSError("Not enough model-library space")
    partial=target.with_name(target.name+".importing")
    try:
        with source.open("rb") as reader,partial.open("xb") as writer:
            done=0
            for block in iter(lambda:reader.read(4*1024**2),b""):
                if cancelled():raise InterruptedError("Import cancelled")
                writer.write(block);done+=len(block);progress(done/max(1,size),"Importing "+source.name)
        partial.rename(target)
    finally:partial.unlink(missing_ok=True)
    return target


def import_model(source,progress=lambda *_:None,cancelled=lambda:False,token=""):
    from ttv.models.studio_models import engines
    source=Path(source)
    if source.is_dir():
        config=json.loads((source/"model_index.json").read_text())
        if config.get("_class_name") not in {"StableDiffusionPipeline","StableDiffusionImg2ImgPipeline","StableDiffusionInstructPix2PixPipeline","StableDiffusionInpaintPipeline"}:
            raise ValueError("Choose a supported SD 1.5/SD 2 or InstructPix2Pix Diffusers pipeline")
        for component in ("unet","vae","text_encoder"):
            if not (source/component/"config.json").is_file() or not any((source/component).glob("*.safetensors")):
                raise ValueError("Incomplete pipeline: missing configuration or safetensors for "+component)
        if config.get('_class_name')=='StableDiffusionInpaintPipeline':
            unet=json.loads((source/'unet/config.json').read_text(encoding='utf-8'))
            if unet.get('cross_attention_dim')!=768 or unet.get('in_channels') not in (4,9):
                raise ValueError('This inpainting import requires an SD 1.5 UNet with 4 or 9 input channels')
        if not (source/"scheduler/scheduler_config.json").is_file() or not (source/"tokenizer/tokenizer_config.json").is_file():
            raise ValueError("Incomplete pipeline: tokenizer and scheduler configuration are required")
        target=engines()/"image-studio/models"/_name(source)
        if target.exists():raise FileExistsError("This pipeline is already installed")
        files=[p for p in source.rglob("*") if p.is_file() and (p.suffix.lower() in {".json",".txt",".md",".safetensors"} or p.name.upper() in {'LICENSE','LICENCE','NOTICE'}) and ".cache" not in p.parts]
        if not any(p.suffix==".safetensors" for p in files):raise ValueError("Pipeline requires safetensors weights")
        for path in files:_fits_fat32(path)
        total=sum(p.stat().st_size for p in files)
        target.parent.mkdir(parents=True,exist_ok=True)
        if shutil.disk_usage(target.parent).free<total+128*1024**2:raise OSError("Not enough space for this pipeline")
        import tempfile
        with tempfile.TemporaryDirectory(prefix=".importing-",dir=target.parent) as staging:
            stage=Path(staging)/"pipeline"
            for i,path in enumerate(files):
                copy_file(path,stage/path.relative_to(source),lambda f,m:progress((i+f)/len(files),m),cancelled)
            stage.rename(target)
        return "Pipeline installed: "+str(target)
    if source.suffix.lower()==".gguf":
        with source.open("rb") as stream:
            import struct
            header=stream.read(24)
            if len(header)!=24 or header[:4]!=b"GGUF" or struct.unpack_from('<I',header,4)[0] not in (2,3):raise ValueError("Invalid or unsupported GGUF header")
        if "-of-" in source.stem:
            match=re.fullmatch(r"(.+)-00001-of-(\d{5})",source.stem)
            if not match:raise ValueError("Select the first shard (-00001-of-...) to import a split GGUF")
            count=int(match[2]);shards=[source.with_name(f"{match[1]}-{i:05d}-of-{count:05d}.gguf") for i in range(1,count+1)]
            if count<1 or any(not p.is_file() for p in shards):raise ValueError("All GGUF shards must be present beside the first shard")
            for shard in shards:_fits_fat32(shard)
            for shard in shards:
                with shard.open('rb') as stream:
                    header=stream.read(24)
                if len(header)!=24 or header[:4]!=b'GGUF' or struct.unpack_from('<I',header,4)[0] not in (2,3):raise ValueError('Invalid GGUF shard: '+shard.name)
            import tempfile
            destination=engines()/"gguf/models"
            destination.mkdir(parents=True,exist_ok=True)
            if any((destination/path.name).exists() for path in shards):
                raise FileExistsError('A shard with this model name is already installed; existing files were preserved')
            if shutil.disk_usage(destination).free<sum(p.stat().st_size for p in shards)+128*1024**2:
                raise OSError('Not enough space for the complete shard set')
            with tempfile.TemporaryDirectory(prefix='.importing-',dir=destination) as staging:
                for i,path in enumerate(shards):
                    copy_file(path,Path(staging)/path.name,lambda f,m:progress((i+f)/count,m),cancelled)
                # Publish the first shard last: discovery cannot select a partial set.
                for path in shards[1:]+shards[:1]:(Path(staging)/path.name).rename(destination/path.name)
            return "Split GGUF installed: "+source.name
        if source.stat().st_size>FAT32_MAX_FILE:
            return split_gguf(source,engines()/"gguf/models",progress,cancelled)
        target=copy_file(source,engines()/"gguf/models"/source.name,progress,cancelled)
        return "GGUF installed: "+str(target)
    if source.suffix.lower()!=".safetensors":raise ValueError("Select GGUF, safetensors, or a complete Diffusers directory")
    _fits_fat32(source)
    kind=inspect_tensor(source)
    if kind=="checkpoint":
        from ttv.image.image_engine import _worker,image_home
        target=image_home()/"models"/_name(source)
        if target.exists():raise FileExistsError("A pipeline with this name already exists")
        _worker("import-checkpoint",dict(checkpoint=str(source.resolve()),model_dir=str(target),config_dir=str(image_home()/"model")),progress,cancelled)
        return "Safetensors checkpoint converted to offline pipeline: "+str(target)
    folder=engines()/"image-studio"/("lora" if kind=="lora" else "embeddings")
    target=copy_file(source,folder/(_name(source)+".safetensors"),progress,cancelled)
    if kind=="embedding":target.with_suffix(".json").write_text(json.dumps({"token":token or "<"+_name(source)+">"}))
    return kind.title()+" installed: "+str(target)


def split_gguf(source,folder,progress=lambda *_:None,cancelled=lambda:False):
    """Use the bundled official tool, preserving tensors and quantization."""
    from ttv.models.studio_models import llama_server
    from ttv.core.optional_engines import _run
    import os,tempfile
    source,folder=Path(source),Path(folder)
    binary=llama_server().with_name("llama-gguf-split.exe")
    if not binary.is_file():raise ValueError("Install the CPU GGUF runtime before importing this large model")
    folder.mkdir(parents=True,exist_ok=True)
    if any(folder.glob(source.stem+'*.gguf')):raise FileExistsError("This GGUF model is already installed")
    if shutil.disk_usage(folder).free<source.stat().st_size+128*1024**2:raise OSError("Not enough space for the split model")
    with tempfile.TemporaryDirectory(prefix='.importing-',dir=folder) as staging:
        prefix=Path(staging)/source.stem
        progress(.05,"Splitting the model into FAT32-compatible GGUF shards")
        _run([str(binary),'--split-max-size','1800M',str(source.resolve()),str(prefix)],progress,cancelled,os.environ.copy(),timeout=1800)
        shards=sorted(Path(staging).glob('*.gguf'))
        if not shards:raise RuntimeError("GGUF splitting produced no model shards")
        match=re.fullmatch(r"(.+)-00001-of-(\d{5})\.gguf",shards[0].name)
        if not match or int(match[2])!=len(shards) or any(
            shard.name!=f"{match[1]}-{index:05d}-of-{len(shards):05d}.gguf"
            for index,shard in enumerate(shards,1)):
            raise RuntimeError("GGUF splitting produced an incomplete shard set")
        for shard in shards:_fits_fat32(shard)
        for shard in shards[1:]+shards[:1]:shard.rename(folder/shard.name)
    progress(1.,"Split GGUF installed")
    return "Split GGUF installed: "+source.stem


def embeddings():
    from ttv.models.studio_models import engines
    result=[]
    for path in sorted((engines()/"image-studio/embeddings").glob("*.safetensors")):
        try:token=json.loads(path.with_suffix(".json").read_text())["token"]
        except (OSError,ValueError,KeyError):token="<"+path.stem+">"
        result.append(dict(file=str(path),token=token))
    return result


def verify_gguf_shards(source,first,progress=lambda *_:None):
    """Compare metadata, tensor identities and every tensor byte after native split.

    This is a verifier only. The existing official executable creates all shards.
    Native ggml_row_size provides exact sizes for the installed runtime's types.
    """
    import ctypes,hashlib,math,os,struct
    from ttv.models.gguf_resources import model_files
    from ttv.core.acquisition import digest; from ttv.models.studio_models import llama_server
    runtime=llama_server().parent
    directory=os.add_dll_directory(str(runtime)) if os.name=='nt' else None
    try:
        native=ctypes.CDLL(str(runtime/('ggml-base.dll' if os.name=='nt' else 'libggml-base.so')))
        row_size=native.ggml_row_size;row_size.argtypes=[ctypes.c_int,ctypes.c_int64];row_size.restype=ctypes.c_size_t
        def index(path):
            with Path(path).open('rb') as stream:
                def read(size):
                    data=stream.read(size)
                    if len(data)!=size:raise ValueError('Truncated GGUF metadata: '+Path(path).name)
                    return data
                def integer(fmt):return struct.unpack(fmt,read(struct.calcsize(fmt)))[0]
                def string():
                    count=integer('<Q')
                    if count>64*1024**2:raise ValueError('Oversized GGUF metadata string')
                    return read(count).decode('utf-8')
                formats={0:'<B',1:'<b',2:'<H',3:'<h',4:'<I',5:'<i',6:'<f',7:'<?',10:'<Q',11:'<q',12:'<d'}
                def value(kind,depth=0):
                    if depth>4:raise ValueError('GGUF metadata nesting exceeds limit')
                    if kind in formats:return integer(formats[kind])
                    if kind==8:return string()
                    if kind==9:
                        element=integer('<I');count=integer('<Q')
                        if count>10000000:raise ValueError('Oversized GGUF array')
                        if element in formats:read(count*struct.calcsize(formats[element]))
                        else:
                            for _ in range(count):value(element,depth+1)
                        return None
                    raise ValueError('Unsupported GGUF metadata type')
                magic,version,tensors,keys=struct.unpack('<4sIQQ',read(24))
                if magic!=b'GGUF' or version not in (2,3) or tensors>1000000 or keys>1000000:raise ValueError('Invalid GGUF header')
                metadata={};captured={}
                for _ in range(keys):
                    start=stream.tell();key=string();kind=integer('<I');item=value(kind);end=stream.tell()
                    if not key.startswith('split.'):
                        stream.seek(start);metadata[key]=hashlib.sha256(read(end-start)).hexdigest()
                    if key in ('general.alignment','general.architecture','tokenizer.chat_template','split.no','split.count','split.tensors.count'):captured[key]=item
                entries={}
                for _ in range(tensors):
                    name=string();dimensions=integer('<I')
                    if not 1<=dimensions<=4:raise ValueError('Invalid GGUF tensor rank')
                    shape=tuple(integer('<Q') for _ in range(dimensions));kind=integer('<I');offset=integer('<Q')
                    if name in entries or not all(shape):raise ValueError('Duplicate or empty GGUF tensor')
                    # ggml represents tensors with four axes; its official splitter
                    # may serialize trailing unit axes omitted in the source header.
                    size=int(row_size(kind,shape[0]))*math.prod(shape[1:]);entries[name]=dict(shape=shape+(1,)*(4-len(shape)),type=kind,relative=offset,size=size)
                alignment=int(captured.get('general.alignment',32));data_start=(stream.tell()+alignment-1)//alignment*alignment
                length=Path(path).stat().st_size
                for item in entries.values():
                    item['offset']=data_start+item.pop('relative')
                    if item['offset']+item['size']>length:raise ValueError('GGUF tensor extends beyond its file')
                return metadata,captured,entries
        source_meta,source_values,expected=index(source);paths=model_files(first);found={};shards=[]
        for number,path in enumerate(paths):
            metadata,values,entries=index(path)
            # The official splitter keeps the complete model metadata in shard
            # zero; subsequent shards may contain split metadata only.
            if (number==0 and metadata!=source_meta) or any(source_meta.get(key)!=value for key,value in metadata.items()):raise ValueError('Native shard metadata differs from source')
            if len(paths)>1 and (values.get('split.no')!=number or values.get('split.count')!=len(paths) or values.get('split.tensors.count')!=len(expected)):raise ValueError('Native shard ordering/count metadata mismatch')
            for name,item in entries.items():
                if name in found:raise ValueError('Duplicate tensor across shards')
                original=expected.get(name)
                if not original or any(item[key]!=original[key] for key in ('shape','type','size')):raise ValueError('Native shard tensor shape/type mismatch: '+name+' source='+str(original)+' shard='+str(item))
                found[name]=(path,item)
            shards.append(dict(file=path.name,bytes=path.stat().st_size))
        if set(found)!=set(expected):raise ValueError('Native shard tensor set is incomplete')
        progress(0.,'Comparing every tensor byte with the verified original source')
        with Path(source).open('rb') as original:
            for number,(name,item) in enumerate(expected.items(),1):
                path,target=found[name];left=item['size'];original.seek(item['offset']);a=hashlib.sha256();b=hashlib.sha256()
                with path.open('rb') as shard:
                    shard.seek(target['offset'])
                    while left:
                        count=min(left,4*1024**2);x=original.read(count);y=shard.read(count)
                        if len(x)!=count or len(y)!=count:raise ValueError('Truncated GGUF tensor payload')
                        a.update(x);b.update(y);left-=count
                if a.digest()!=b.digest():raise ValueError('Tensor payload integrity mismatch: '+name)
                if number%100==0:progress(number/len(expected),f'Verified {number} of {len(expected)} tensors')
        for item,path in zip(shards,paths):item['sha256']=digest(path)
        return dict(ok=True,architecture=source_values.get('general.architecture'),chat_template_preserved=bool(source_values.get('tokenizer.chat_template')),tensor_count=len(expected),all_tensor_payloads_identical=True,shards=shards,native_splitter_preserved=True)
    finally:
        if directory:directory.close()
