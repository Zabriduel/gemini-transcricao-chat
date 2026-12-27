"""Tudo o que o app busca no YouTube: o ID do vídeo, os dados dele e a legenda."""
import re

import requests
from youtube_transcript_api import YouTubeTranscriptApi

# Aceita youtube.com/watch?v=..., youtu.be/..., /shorts/, /live/ e /embed/
VIDEO_LINK = re.compile(
    r"(?:youtube\.com/(?:watch\?(?:\S*&)?v=|shorts/|live/|embed/)|youtu\.be/)([\w-]{11})(?![\w-])"
)


def extract_video_id(url):
    """Tira do link os 11 caracteres que identificam o vídeo. Devolve None se não for um vídeo."""
    match = VIDEO_LINK.search(url or "")
    return match.group(1) if match else None


def get_video_info(video_url):
    """Busca título e canal no oEmbed, o endereço oficial do YouTube para isso."""
    try:
        response = requests.get(
            "https://www.youtube.com/oembed",
            params={"url": video_url, "format": "json"},
            timeout=10,
        )
    except requests.RequestException:
        raise ValueError("Não consegui falar com o YouTube. Confira a sua internet e tente de novo.")

    if response.status_code in (400, 404):
        raise ValueError("O YouTube não achou esse vídeo. Confira se o link está completo.")
    if not response.ok:
        # Vídeo que não deixa incorporar: segue sem o título, a transcrição ainda pode funcionar
        return {"title": "Vídeo do YouTube", "channel": ""}

    data = response.json()
    return {"title": data["title"], "channel": data["author_name"]}


def get_transcript(video_id):
    """Tenta a legenda pronta, que é de graça e leva 1 segundo. Devolve None se não conseguir."""
    try:
        transcript = YouTubeTranscriptApi().list(video_id).find_transcript(["pt", "pt-BR", "en"])
        return " ".join(snippet.text for snippet in transcript.fetch())
    except Exception as error:
        # Vídeo sem legenda ou YouTube recusando programas: quem chamou passa a vez para o Gemini
        print(f"Legenda indisponível para {video_id}: {type(error).__name__}")
        return None
