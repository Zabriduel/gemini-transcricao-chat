"""Transforma o resumo em um PDF simples, com o título no topo."""
import re

from fpdf import FPDF

# A fonte padrão do PDF só conhece o alfabeto latin-1, que não tem estes sinais
REPLACEMENTS = {"—": "-", "–": "-", "“": '"', "”": '"', "‘": "'", "’": "'", "•": "-", "…": "..."}


def clean_for_pdf(text):
    """Troca o que a fonte não conhece, tira os emojis e arruma o markdown do Gemini."""
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    text = re.sub(r"^#+\s*", "", text, flags=re.MULTILINE)          # "## Título" vira "Título"
    text = re.sub(r"^(\s*)\*\s+", r"\1- ", text, flags=re.MULTILINE)  # "* item" vira "- item"
    return text.encode("latin-1", "ignore").decode("latin-1")


def create_pdf(content, title):
    """Monta o PDF e devolve os bytes, prontos para o botão de baixar."""
    pdf = FPDF()
    pdf.set_margins(22, 22)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 8, clean_for_pdf(title), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    pdf.set_font("Helvetica", size=11)
    # markdown=True transforma o **negrito** do Gemini em negrito de verdade
    pdf.multi_cell(0, 6.5, clean_for_pdf(content), align="L", markdown=True, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
