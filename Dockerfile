FROM runpod/pytorch:2.1.2-py3.10-cuda11.8

# System deps: ffmpeg for encoding, libsndfile for soundfile
RUN apt-get update && apt-get install -y --no-install-recommends     ffmpeg git libsndfile1 &&     rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Python deps
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip &&     pip install --no-cache-dir -r /app/requirements.txt

# App code
COPY . /app

ENV OMP_NUM_THREADS=1     MKL_NUM_THREADS=1     PYTHONUNBUFFERED=1

# Start RunPod serverless worker
CMD ["python", "-u", "handler.py"]
