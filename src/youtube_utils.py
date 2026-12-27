import re
import requests
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound, RequestBlocked


def clean_youtube_url(url):
    match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11})", url)
    if match:
        video_id = match.group(1)
        return f"https://www.youtube.com/watch?v={video_id}"
    return url

def extract_video_id(url):
    match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11})", url)
    if match:
        return match.group(1)
    print("❌ Não foi possível extrair o ID do vídeo.")
    return None

def get_video_title(video_url):
    """Busca o título no oEmbed, o endereço oficial do YouTube para isso."""
    try:
        response = requests.get(
            "https://www.youtube.com/oembed",
            params={"url": video_url, "format": "json"},
            timeout=10,
        )
        response.raise_for_status()
        return response.json()["title"]
    except Exception as e:
        print(f"Erro ao obter o título do vídeo: {e}")
        return None

def get_transcript(video_id):
    try:
        transcript_list = YouTubeTranscriptApi().list(video_id)

        english_text = None
        portuguese_text = None

        try:
            english_transcript = transcript_list.find_transcript(['en'])
            english_fetched = english_transcript.fetch()
            english_text = " ".join([entry.text for entry in english_fetched])
        except NoTranscriptFound:
            english_text = None

        try:
            portuguese_transcript = transcript_list.find_transcript(['pt', 'pt-BR'])
            portuguese_fetched = portuguese_transcript.fetch()
            portuguese_text = " ".join([entry.text for entry in portuguese_fetched])
        except NoTranscriptFound:
            portuguese_text = None

        if not english_text and not portuguese_text:
            raise Exception("Nenhuma transcrição encontrada em inglês ou português.")

        return {
            'english': english_text,
            'portuguese': portuguese_text
        }

    except RequestBlocked:
        raise Exception("⏳ O YouTube bloqueou a busca de legendas nesta rede. Tente mais tarde ou em outra conexão.")
    except TranscriptsDisabled:
        raise Exception("⚠️ As transcrições estão desativadas para este vídeo.")
    except NoTranscriptFound:
        raise Exception("❌ Nenhuma transcrição foi encontrada.")
    except Exception as e:
        raise Exception(f"🚨 Erro ao obter transcrição: {e}")
