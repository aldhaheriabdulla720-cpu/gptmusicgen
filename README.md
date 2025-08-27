# Serverless MusicGen (RunPod) — v2

Minimal, reliable RunPod Serverless worker for Meta Audiocraft **MusicGen**.
- Returns **base64** audio (mp3/wav) for easy n8n/automation use
- Optional S3 upload if env vars are set (S3_BUCKET, AWS creds, S3_HTTPS_BASE)
- CUDA-ready base image, pinned deps, ffmpeg + libsndfile installed

## Deploy (RunPod)
1. Create a repo with these files.
2. RunPod → Serverless → Create Endpoint → **Import from GitHub**.
3. Branch: `main`, Dockerfile path: `Dockerfile`.
4. GPU: 1× T4. Timeout: 900–1200s.
5. Env Vars:
   - `MUSICGEN_MODEL=facebook/musicgen-small`
   - `MAX_DURATION=30`
   - (optional) `S3_BUCKET, S3_KEY_PREFIX, S3_HTTPS_BASE, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION`

## Test JSON
```json
{
  "input": {
    "prompt": "warm lofi beat with soft pads and vinyl crackle",
    "duration": 10,
    "format": "mp3"
  }
}
```

## Response
- `base64`: audio data
- `filename`: output file name
- `https_url`/`s3_url` (if S3 configured)
