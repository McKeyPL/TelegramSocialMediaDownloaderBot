FROM python:3.12-slim-bookworm

COPY --from=denoland/deno:bin-2.8.2@sha256:aaac5acf43532012f1126f7fbcd0b174ccd51504e569cc6859a7d286a1e0e03e /deno /usr/local/bin/deno

WORKDIR /app

COPY requirements.txt /app/requirements.txt

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates ffmpeg firefox-esr \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir -r requirements.txt && pip check && deno --version && python -c "import yt_dlp_ejs"

ENV PYTHONUNBUFFERED=1

COPY . /app/

ENTRYPOINT ["python", "run_bot.py"]
CMD ["--data-dir", "/data"]
