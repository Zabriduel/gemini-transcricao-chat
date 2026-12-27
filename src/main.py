import streamlit as st
import youtube_utils
import gemini_utils
from fpdf import FPDF

def load_css(file_name):
    try:
        with open(file_name, encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning(f"⚠️ Arquivo CSS '{file_name}' não encontrado")

def clean_for_pdf(text):
    """A fonte padrão do PDF só aceita latin-1: troca o que dá e tira o resto (emojis)."""
    trocas = {"—": "-", "–": "-", "“": '"', "”": '"', "‘": "'", "’": "'", "•": "-", "…": "..."}
    for antigo, novo in trocas.items():
        text = text.replace(antigo, novo)
    return text.encode("latin-1", "ignore").decode("latin-1")

def create_pdf(content, title):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 10, clean_for_pdf(title), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    pdf.set_font("Helvetica", size=12)
    # markdown=True transforma o **negrito** do Gemini em negrito de verdade
    pdf.multi_cell(0, 8, clean_for_pdf(content), markdown=True, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())

# Configuração da página
st.set_page_config(page_title="Hashira da Transcrição", page_icon="🌊")
load_css("style.css")

# Sidebar
try:
    st.sidebar.image("./tomioka.jpg", width=150)
except FileNotFoundError:
    st.sidebar.warning("⚠️ Imagem 'tomioka.jpg' não encontrada")

st.sidebar.markdown("## 📋 Menu")
idioma_escolhido = st.sidebar.radio("🌐 Idioma da transcrição:", ("Português", "Inglês"), index=0)
gerar_resumo = st.sidebar.button("✨ Gerar Resumo")
st.sidebar.markdown("### 📁 Exportar Resumo")

export_resumo_txt = st.sidebar.checkbox("📝 Resumo (TXT)")
export_resumo_pdf = st.sidebar.checkbox("📄 Resumo (PDF)")

# Corpo
titulo = "<div class='header'><div class='header-title'><h1 class='demon-font'>🌀 Hashira da Transcrição</h1><h3>🧘‍♂️ Transcreva vídeos com a calma de Tomioka</h3></div></div>"
st.markdown(titulo, unsafe_allow_html=True)

def main():
    st.subheader("🎙️ Transcrição de Vídeos do YouTube com Resumo por IA")
    video_url = st.text_input("🔗 URL do vídeo:", "https://youtu.be/aKq8bkY5eTU?si=KxKMEIFG8i-12Dnj")

    if not video_url:
        st.warning("⚠️ Por favor, insira uma URL válida.")
        return

    try:
        clean_url = youtube_utils.clean_youtube_url(video_url)
        video_id = youtube_utils.extract_video_id(clean_url)
        video_title = youtube_utils.get_video_title(clean_url)

        try:
            transcript_data = youtube_utils.get_transcript(video_id)
        except Exception as e:
            print(e)
            transcript_data = {}

        final_title = video_title

        if final_title:
            st.markdown(f"<h3>🎥 Título do Vídeo: {final_title}</h3>", unsafe_allow_html=True)

        if idioma_escolhido == "Português":
            transcript_to_use = transcript_data.get('portuguese') or transcript_data.get('english')
        else:
            transcript_to_use = transcript_data.get('english')

        # Plano B: sem legenda, o Gemini transcreve pelo link do vídeo
        if not transcript_to_use:
            transcript_to_use = st.session_state.get(video_id)

        if not transcript_to_use and st.button("📝 Transcrever com o Gemini"):
            with st.spinner("🔄 Transcrevendo com o Gemini..."):
                client = gemini_utils.configure_gemini()
                prompt = "Transcreva tudo o que é falado neste vídeo, no idioma original, do começo ao fim. Responda só com a transcrição."
                transcript_to_use = gemini_utils.generate_from_video(client, clean_url, prompt)
                st.session_state[video_id] = transcript_to_use

            if not transcript_to_use:
                st.error("❌ Erro ao transcrever o vídeo.")

        if transcript_to_use:
            st.markdown("<h4>📝 Transcrição:</h4>", unsafe_allow_html=True)
            st.markdown("<div class='transcript-box'>", unsafe_allow_html=True)
            st.write(transcript_to_use)
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.info("ℹ️ O YouTube não liberou a legenda. Transcreva com o Gemini ou gere o resumo direto do vídeo.")

        chave_resumo = f"resumo-{video_id}-{idioma_escolhido}"

        if gerar_resumo:
            with st.spinner("🔄 Gerando resumo com Gemini..."):
                client = gemini_utils.configure_gemini()
                idioma = idioma_escolhido.lower()
                if transcript_to_use:
                    prompt = f"Gere um resumo conciso, em {idioma}, do texto a seguir:"
                    summary = gemini_utils.generate_summary(client, transcript_to_use, prompt)
                else:
                    prompt = f"Gere um resumo conciso, em {idioma}, deste vídeo:"
                    summary = gemini_utils.generate_from_video(client, clean_url, prompt)

            if summary:
                st.session_state[chave_resumo] = summary
            else:
                st.error("❌ Erro ao gerar resumo.")

        # Lê da sessão, para o resumo não sumir ao marcar TXT/PDF ou baixar
        summary = st.session_state.get(chave_resumo)

        if summary:
            st.markdown("<h4>📄 Resumo:</h4>", unsafe_allow_html=True)
            st.markdown("<div class='summary-box'>", unsafe_allow_html=True)
            st.write(summary)
            st.markdown("</div>", unsafe_allow_html=True)

            if export_resumo_txt:
                st.download_button("⬇️ Baixar Resumo (TXT)", data=summary, file_name=f"resumo_{video_id}.txt", mime="text/plain")

            if export_resumo_pdf:
                pdf = create_pdf(summary, f"Resumo: {final_title or video_id}")
                st.download_button("⬇️ Baixar Resumo (PDF)", data=pdf, file_name=f"resumo_{video_id}.pdf", mime="application/pdf")

    except Exception as e:
        st.error(f"❌ Erro: {str(e)}")

if __name__ == "__main__":
    main()
