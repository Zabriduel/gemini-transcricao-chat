import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

# O modelo pode ser trocado no .env, sem mexer no código
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

def configure_gemini():
    """Cria o cliente da API Gemini com a chave do .env."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("A chave da API Gemini não foi encontrada na variável de ambiente GEMINI_API_KEY.")

    return genai.Client(api_key=api_key)

def generate_summary(client, text, prompt):
    """Gera um resumo a partir da transcrição."""
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt + "\n" + text)
        return response.text
    except Exception as e:
        print(f"Erro ao gerar o resumo: {e}")
        return None

def generate_summary_from_video(client, video_url, prompt):
    """Plano B: sem transcrição, o Gemini recebe o link e assiste ao vídeo."""
    try:
        video = types.Part(file_data=types.FileData(file_uri=video_url))
        # Resolução baixa gasta menos tokens, e para um resumo é suficiente
        config = types.GenerateContentConfig(media_resolution="MEDIA_RESOLUTION_LOW")
        response = client.models.generate_content(model=MODEL, contents=[video, prompt], config=config)
        return response.text
    except Exception as e:
        print(f"Erro ao gerar o resumo pelo vídeo: {e}")
        return None