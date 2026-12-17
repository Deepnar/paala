"""Hindi (or English) voice for an alert: Amazon Polly, cached in S3 so each distinct message is spoken once.

The Polly and S3 clients are passed in (boto3 clients on AWS, fakes in tests). Cache key:
`audio/{lang}/{level}/{sha256(voice settings + speech)[:16]}.mp3`, as in PAALA_PLAN.md §6.
"""

from __future__ import annotations

import hashlib
from typing import Any

from common import config


def audio_key(lang: str, level: str, speech: str) -> str:
    voice = config.POLLY_VOICES.get(lang, config.POLLY_VOICES["hi"])
    digest = hashlib.sha256("|".join((*voice, config.AUDIO_FORMAT, speech)).encode()).hexdigest()[:16]
    return f"audio/{lang}/{level}/{digest}.{config.AUDIO_FORMAT}"


def _exists(s3: Any, bucket: str, key: str) -> bool:
    try:
        s3.head_object(Bucket=bucket, Key=key)
    except Exception as exc:  # botocore ClientError 404 / NoSuchKey; anything else is re-raised
        code = str(getattr(exc, "response", {}).get("Error", {}).get("Code", ""))
        if code in ("404", "NoSuchKey", "NotFound"):
            return False
        raise
    return True


def speak(speech: str, lang: str, level: str, polly: Any, s3: Any, bucket: str) -> tuple[str, bool]:
    """Make sure the audio for `speech` is in S3. Returns (key, synthesised_now)."""
    key = audio_key(lang, level, speech)
    if _exists(s3, bucket, key):
        return key, False
    voice_id, engine, language = config.POLLY_VOICES.get(lang, config.POLLY_VOICES["hi"])
    out = polly.synthesize_speech(
        Text=speech, OutputFormat=config.AUDIO_FORMAT, VoiceId=voice_id, Engine=engine, LanguageCode=language
    )
    s3.put_object(Bucket=bucket, Key=key, Body=out["AudioStream"].read(), ContentType="audio/mpeg")
    return key, True


def audio_link(s3: Any, bucket: str, key: str) -> str:
    """Short-lived link Telegram downloads the audio from; the bucket stays private."""
    return s3.generate_presigned_url(
        "get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=config.AUDIO_LINK_TTL_S
    )
