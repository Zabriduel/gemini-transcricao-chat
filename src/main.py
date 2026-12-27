import os
import streamlit as st
import youtube_utils
import gemini_utils
from fpdf import FPDF
import tempfile

def load_css(file_name):
    try:
        with open(file_name, encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning(f"⚠️ Arquivo CSS '{file_name}' não encontrado")

def create_pdf(content, title="Transcript"):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(200, 10, txt=title, ln=1, align='C')
    pdf.set_font("Arial", size=12)
    pdf.ln(10)
    for line in content.split('\n'):
        pdf.multi_cell(0, 10, txt=line)
        pdf.ln(2)
    return pdf

def save_text(content, filename):
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    return filename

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

        summary = None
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
                st.markdown("<h4>📄 Resumo:</h4>", unsafe_allow_html=True)
                st.markdown("<div class='summary-box'>", unsafe_allow_html=True)
                st.write(summary)
                st.markdown("</div>", unsafe_allow_html=True)
            else:
                st.error("❌ Erro ao gerar resumo.")

        if export_resumo_txt and summary:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tmp:
                save_text(summary, tmp.name)
                with open(tmp.name, "rb") as f:
                    st.download_button("⬇️ Baixar Resumo (TXT)", data=f, file_name=f"resumo_{video_id}.txt", mime="text/plain")
            os.unlink(tmp.name)

        if export_resumo_pdf and summary:
            pdf = create_pdf(summary, f"Resumo: {final_title}")
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                pdf.output(tmp.name)
                with open(tmp.name, "rb") as f:
                    st.download_button("⬇️ Baixar Resumo (PDF)", data=f, file_name=f"resumo_{video_id}.pdf", mime="application/pdf")
            os.unlink(tmp.name)

    except Exception as e:
        st.error(f"❌ Erro: {str(e)}")

if __name__ == "__main__":
    main()
