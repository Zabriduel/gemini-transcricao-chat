"""Hashira da Transcrição: transcreve e resume vídeos do YouTube com o Gemini."""
import re
import time
from pathlib import Path

import streamlit as st

import gemini_utils
import pdf_utils
import youtube_utils

SRC = Path(__file__).parent
EXAMPLE_URL = "https://www.youtube.com/watch?v=jNQXAC9IVRw"  # o primeiro vídeo do YouTube, com 19 segundos


def split_paragraphs(text, size=4):
    """Texto longo às vezes volta em um bloco só: junta as frases de 4 em 4, para dar para ler."""
    if "\n\n" in text:
        return text
    sentences = re.split(r"(?<=[.!?])\s+", text)
    groups = [sentences[i:i + size] for i in range(0, len(sentences), size)]
    return "\n\n".join(" ".join(group) for group in groups)


def wait_for_quota(status, call, *args):
    """Um vídeo de 45 minutos ou mais gasta sozinho a cota gratuita de 1 minuto: espera ela voltar e tenta de novo."""
    for _ in range(6):
        try:
            return call(*args)
        except gemini_utils.QuotaError:
            status.update(label="Esperando a cota gratuita do Gemini voltar (até 2 minutos)")
            time.sleep(20)
    return call(*args)


def process_video(video_id, language):
    """Faz o trabalho em etapas e devolve tudo o que a tela vai mostrar."""
    url = f"https://www.youtube.com/watch?v={video_id}"
    # A sessão lembra das transcrições: trocar o idioma do resumo não transcreve o vídeo de novo
    transcripts = st.session_state.setdefault("transcripts", {})

    with st.status("Abrindo o vídeo", type="compact") as status:
        info = youtube_utils.get_video_info(url)
        client = gemini_utils.configure_gemini()

        if video_id not in transcripts:
            status.update(label="Procurando a legenda no YouTube")
            text, source = youtube_utils.get_transcript(video_id), "Legenda do YouTube"
            if not text:
                status.update(label="Sem legenda: o Gemini está ouvindo o vídeo. Se for longo, leva uns minutos")
                text = wait_for_quota(status, gemini_utils.transcribe_video, client, url)
                source = "Transcrição feita pelo Gemini"
            transcripts[video_id] = {"text": split_paragraphs(text), "source": source}

        status.update(label=f"Resumindo em {language.lower()}")
        text = transcripts[video_id]["text"]
        summary = wait_for_quota(status, gemini_utils.summarize, client, text, language.lower())
        status.update(label="Pronto")

    return {"id": video_id, "url": url, "summary": summary, **info, **transcripts[video_id]}


def show_result(result):
    """Mostra o vídeo, o resumo, a transcrição e os botões de baixar."""
    with st.container(border=True, horizontal=True, vertical_alignment="center", gap="medium"):
        thumbnail = f"https://i.ytimg.com/vi/{result['id']}/mqdefault.jpg"
        st.image(thumbnail, width=208, link=result["url"], alt="Miniatura do vídeo no YouTube")
        with st.container(width=440, gap="xsmall"):
            st.subheader(result["title"], anchor=False)
            st.caption(result["channel"])
            st.badge(result["source"], icon=":material/graphic_eq:", color="blue")

    summary_tab, transcript_tab = st.tabs(["Resumo", "Transcrição"])

    with summary_tab:
        # O $ marca fórmula no markdown: com a barra, "$100" aparece como texto normal
        st.markdown(result["summary"].replace("$", r"\$"))
        with st.container(horizontal=True):
            pdf = pdf_utils.create_pdf(result["summary"], result["title"])
            st.download_button("Baixar em PDF", pdf, f"resumo-{result['id']}.pdf", "application/pdf",
                               icon=":material/picture_as_pdf:", on_click="ignore")
            st.download_button("Baixar em TXT", result["summary"], f"resumo-{result['id']}.txt",
                               icon=":material/description:", on_click="ignore", key="summary_txt")

    with transcript_tab:
        with st.container(height=420):
            st.text(result["text"])
        st.download_button("Baixar em TXT", result["text"], f"transcricao-{result['id']}.txt",
                           icon=":material/description:", on_click="ignore", key="transcript_txt")


# A página: as cores e as fontes ficam em .streamlit/config.toml, e a capa em style.css
st.set_page_config(page_title="Hashira da Transcrição", page_icon=SRC / "static" / "icone.png", layout="wide")
st.html(SRC / "style.css")

page = st.container(horizontal_alignment="center", gap="large")

with page.container(key="capa", width=1120):
    st.title("Hashira da Transcrição", anchor=False)
    st.markdown("Cole um link do YouTube e receba a transcrição e um resumo do vídeo.")

with page.container(key="corpo", width=760, gap="medium"):
    # Dentro do formulário, nada roda até clicar no botão: assim o Gemini só é chamado quando precisa
    with st.form("video", border=False):
        link = st.text_input("Link do vídeo", placeholder="https://www.youtube.com/watch?v=...")
        language = st.segmented_control("Idioma do resumo", ["Português", "Inglês"], default="Português", required=True)
        with st.container(horizontal=True):
            submitted = st.form_submit_button("Transcrever e resumir", type="primary", icon=":material/brush:")
            example = st.form_submit_button("Testar com um exemplo", type="tertiary")

    if submitted or example:
        video_id = youtube_utils.extract_video_id(EXAMPLE_URL if example else link)
        if not video_id:
            st.error("Esse link não é de um vídeo do YouTube. Abra o vídeo, copie o endereço e cole aqui.")
            st.stop()
        try:
            st.session_state.result = process_video(video_id, language)
        except ValueError as error:
            st.error(str(error))
            st.stop()

    # O resultado fica guardado na sessão, então não some quando a página é redesenhada
    if "result" in st.session_state:
        show_result(st.session_state.result)
