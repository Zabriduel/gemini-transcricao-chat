"""Tudo o que o app pede para o Gemini: transcrever um vídeo e resumir um texto."""
import os

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv()

# O modelo pode ser trocado no .env, sem mexer no código
MODEL = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"

TRANSCRIBE_PROMPT = (
    "Transcreva tudo o que é falado neste vídeo, no idioma original, do começo ao fim. "
    "Escreva em parágrafos curtos, de 3 a 5 frases, separados por uma linha em branco. "
    "Responda só com a transcrição."
)

SUMMARY_PROMPT = (
    "Resuma, em {language}, a transcrição de vídeo que está no fim desta mensagem. "
    "Comece com um parágrafo curto que diga do que o vídeo trata. "
    "Depois liste os pontos principais em tópicos curtos. "
    "Vá direto ao resumo, sem frase de abertura.\n\n{text}"
)


class QuotaError(ValueError):
    """A cota gratuita acabou. Fica separado dos outros erros porque vale a pena esperar e tentar de novo."""


def configure_gemini():
    """Cria o cliente da API Gemini com a chave do .env."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Falta a chave do Gemini. Coloque a sua em GEMINI_API_KEY, no arquivo .env.")
    # Sem um limite de tempo, o app ficaria esperando para sempre se o Gemini não respondesse
    ten_minutes = types.HttpOptions(timeout=10 * 60 * 1000)  # em milissegundos
    return genai.Client(api_key=api_key, http_options=ten_minutes)


def transcribe_video(client, video_url):
    """O Gemini recebe o link, ouve o vídeo e escreve o que foi falado."""
    video = types.Part(file_data=types.FileData(file_uri=video_url))
    # Para transcrever, o som é o que importa: imagem em resolução baixa gasta menos tokens
    config = types.GenerateContentConfig(media_resolution="MEDIA_RESOLUTION_LOW")
    return _generate(client, [video, TRANSCRIBE_PROMPT], config)


def summarize(client, text, language):
    """Resume a transcrição no idioma escolhido."""
    return _generate(client, SUMMARY_PROMPT.format(language=language, text=text))


def _generate(client, contents, config=None):
    """Chama o Gemini e troca os erros da API por mensagens que dizem o que fazer."""
    try:
        response = client.models.generate_content(model=MODEL, contents=contents, config=config)
    except errors.APIError as error:
        print(f"Erro {error.code} do Gemini: {error.message}")
        messages = {
            400: "O Gemini não aceitou o pedido. Confira a chave no arquivo .env ou tente um vídeo mais curto.",
            403: "O Gemini não conseguiu abrir o vídeo. Ele só lê vídeos públicos.",
            404: f"O modelo {MODEL} não existe mais. Escolha outro em GEMINI_MODEL, no arquivo .env.",
            429: "A cota gratuita do Gemini acabou. Se não voltar em alguns minutos, era a do dia: tente amanhã.",
            503: "O Gemini está sobrecarregado. Tente de novo em alguns segundos.",
        }
        message = messages.get(error.code, f"O Gemini devolveu o erro {error.code}. Tente de novo.")
        raise QuotaError(message) if error.code == 429 else ValueError(message)
    except Exception as error:
        print(f"Sem resposta do Gemini: {type(error).__name__}")
        raise ValueError("A conexão com o Gemini caiu ou demorou demais. Confira a internet e tente de novo.")

    if not response.text:
        raise ValueError("O Gemini não devolveu nenhum texto para este vídeo.")
    return response.text.strip()
