import os
import base64
import tempfile
from typing import Dict, Any

import runpod
import soundfile as sf
from audiocraft.models import MusicGen

# -------- Config via env --------
MODEL_NAME = os.getenv("MUSICGEN_MODEL", "facebook/musicgen-small")
MAX_DURATION = int(os.getenv("MAX_DURATION", "30"))

# Lazy global for model
_MODEL = None
def load_model():
    global _MODEL
    if _MODEL is None:
        _MODEL = MusicGen.get_pretrained(MODEL_NAME)
    return _MODEL

def maybe_upload_to_s3(filepath: str):
    """Optional S3 upload. Works only if S3_BUCKET and AWS creds envs exist.
    Returns dict with s3_url/https_url or {} on no-op/failure."""
    bucket = os.getenv("S3_BUCKET")
    if not bucket:
        return {}
    try:
        import boto3
        key_prefix = os.getenv("S3_KEY_PREFIX", "musicgen/outputs").strip("/")
        key = f"{key_prefix}/{os.path.basename(filepath)}"
        s3 = boto3.client("s3")
        content_type = "audio/mpeg" if filepath.endswith(".mp3") else "audio/wav"
        s3.upload_file(filepath, bucket, key, ExtraArgs={"ContentType": content_type})
        out = {"s3_url": f"s3://{bucket}/{key}"}
        https_base = os.getenv("S3_HTTPS_BASE")
        if https_base:
            out["https_url"] = f"{https_base.rstrip('/')}/{key}"
        return out
    except Exception as e:
        return {"s3_upload_error": str(e)}

def handler(event: Dict[str, Any]) -> Dict[str, Any]:
    """RunPod input:
    {
      "input": {
        "prompt": "dreamy lofi beat with warm pads",
        "duration": 10,
        "format": "mp3",               // or "wav"
        "temperature": 1.0,            // optional
        "cfg_coef": 3.0,               // optional
        "top_k": 250, "top_p": 0.0,    // optional
        "seed": 42                     // optional
      }
    }
    """
    inp = event.get("input", {}) if isinstance(event, dict) else {}

    prompt = str(inp.get("prompt", "ambient background music")).strip()
    duration = int(inp.get("duration", 10))
    out_format = (inp.get("format") or "wav").lower()

    # clamp for cost/latency
    duration = max(1, min(duration, MAX_DURATION))

    # generation params
    temperature = float(inp.get("temperature", 1.0))
    cfg_coef = float(inp.get("cfg_coef", 3.0))
    top_k = inp.get("top_k")
    top_p = inp.get("top_p")
    seed = inp.get("seed")

    model = load_model()
    gen_kwargs = {"duration": duration, "temperature": temperature, "cfg_coef": cfg_coef}
    if top_k is not None:
        gen_kwargs["top_k"] = int(top_k)
    if top_p is not None:
        gen_kwargs["top_p"] = float(top_p)
    if seed is not None:
        gen_kwargs["seed"] = int(seed)

    model.set_generation_params(**gen_kwargs)

    # Generate waveform: (channels, samples)
    wav = model.generate([prompt])[0].cpu().numpy()

    # Write WAV to temp
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        sf.write(tmp.name, wav.T, samplerate=32000)
        wav_path = tmp.name

    result = {"prompt": prompt, "duration": duration, "model": MODEL_NAME}

    # Convert to MP3 if requested
    out_path = wav_path
    if out_format == "mp3":
        import ffmpeg
        mp3_path = wav_path.replace(".wav", ".mp3")
        (
            ffmpeg
            .input(wav_path)
            .output(mp3_path, format="mp3", audio_bitrate="192k", acodec="libmp3lame", loglevel="error")
            .overwrite_output()
            .run()
        )
        out_path = mp3_path
        result["format"] = "mp3"
    else:
        result["format"] = "wav"

    # Optional S3 upload
    result.update(maybe_upload_to_s3(out_path))

    # Always include base64
    with open(out_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    result["base64"] = b64
    result["filename"] = os.path.basename(out_path)

    # Cleanup leftover wav if converted
    try:
        if out_path != wav_path and os.path.exists(wav_path):
            os.remove(wav_path)
    except Exception:
        pass

    return result

# Start RunPod serverless loop
runpod.serverless.start({"handler": handler})
