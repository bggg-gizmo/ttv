"""Inspect the four upstream FLUX 4B repositories before pinning downloads."""
import json
import urllib.request

sources = {
    "leejet/FLUX.2-klein-4B-GGUF": {"flux-2-klein-4b-Q4_0.gguf"},
    "leejet/FLUX.2-klein-base-4B-GGUF": {"flux-2-klein-base-4b-Q4_0.gguf"},
    "unsloth/Qwen3-4B-GGUF": {"Qwen3-4B-Q4_K_S.gguf"},
    "Comfy-Org/Flux-2-Klein-4B": {"split_files/vae/flux2-vae.safetensors"},
}
for repo, wanted in sources.items():
    request = urllib.request.Request("https://huggingface.co/api/models/" + repo + "?blobs=true",
                                     headers={"User-Agent": "TTV-flux-source-audit"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.load(response)
    found = {item["rfilename"]: item for item in data["siblings"] if item["rfilename"] in wanted}
    if set(found) != wanted:
        raise RuntimeError(f"Missing selected files in {repo}: {wanted - set(found)}")
    print(json.dumps({"repo": repo, "sha": data["sha"], "gated": data.get("gated"),
                      "files": [{"name": name, "size": record.get("size"),
                                 "sha256": record.get("lfs", {}).get("sha256")}
                                for name, record in found.items()]}))
