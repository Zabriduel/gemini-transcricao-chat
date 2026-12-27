![Capa do Hashira da Transcrição: uma pessoa de chapéu de palha segura um pincel gigante diante da Grande Onda, e o mar vira linhas de texto](assets/banner.jpg)

# Hashira da Transcrição

Você cola o link de um vídeo do YouTube e o app devolve a transcrição e um resumo, em português ou em inglês. É feito em Python, com Streamlit e a API do Gemini.

<p align="center">
  <img src="assets/app.jpg" width="640" alt="O app com o resumo em português de um vídeo em inglês da NASA" />
</p>

## De onde veio

Fiz este projeto num curso do SENAI, em que a gente aprendeu a usar o Google Gemini para criar projetos com IA. Foi no estilo vibe coding, com o Gemini como desenvolvedor principal.

Em dezembro de 2026 voltei nele e o app nem abria mais numa instalação nova. Atualizei o projeto com o Claude, que também refez o visual. O que tinha quebrado e como ficou:

| O que quebrou | Como ficou |
|---|---|
| O `googletrans` não abre no Python 3.13 | Saiu. O Gemini já escreve o resumo no idioma escolhido |
| A biblioteca antiga do Gemini perdeu o suporte e o modelo `gemini-2.0-flash` foi desligado | `google-genai` com o `gemini-3.5-flash-lite`, e dá para trocar o modelo no `.env` |
| Em algumas redes, como a minha, o YouTube recusa pedidos de legenda feitos por programas | Se ele recusa, o Gemini recebe o link e transcreve o vídeo |
| `pytube` e `yt-dlp` falhavam só para pegar o título | O título vem do oEmbed, o endereço oficial do YouTube para isso |
| O resumo sumia ao escolher o formato para baixar | Fica guardado na sessão |

## Como funciona

```mermaid
flowchart LR
    A[Link do vídeo] --> B{O YouTube<br>libera a legenda?}
    B -- sim --> D[Gemini resume]
    B -- não --> C[Gemini ouve o vídeo<br>e transcreve] --> D
    D --> E[Tela, PDF e TXT]
```

- **Primeiro a legenda, depois a IA.** A legenda pronta não gasta a cota do Gemini, então o app sempre tenta por ela. O Gemini só ouve o vídeo quando não tem outro jeito.
- **Transcreve no idioma original e resume no idioma escolhido.** Quando testei pedir a transcrição de um vídeo em inglês já em português, a tradução saiu ruim e voltou para o inglês no meio.
- **Imagem em resolução baixa.** Para transcrever, o que importa é o som. Assim cada minuto de vídeo gasta uns 5,5 mil tokens.
- **A transcrição fica na sessão.** Mudar o idioma do resumo não transcreve o vídeo de novo.

## Quanto demora

Tempos aproximados, medidos na minha rede, com a legenda recusada e o Gemini transcrevendo:

| Vídeo | Duração | Do clique ao resumo |
|---|---|---|
| [Boletim da NASA](https://www.youtube.com/watch?v=vStwi-5nFLc), em inglês | 4 min | 10 s |
| [Animação da Embrapa](https://www.youtube.com/watch?v=6Ss6hP7M038), em português | 11 min | 35 s |
| [Coletiva da NASA](https://www.youtube.com/watch?v=bw7KDYTfdmM), em inglês | 38 min | 1 min 15 s |
| [Outra coletiva da NASA](https://www.youtube.com/watch?v=LZea4h8zxLY), em inglês | 1 h 02 min | 3 min 15 s |

Muda de uma vez para outra. No vídeo de 1 hora, um terço do tempo é espera: só a transcrição já passa da cota gratuita do Gemini, que é de 250 mil tokens por minuto. O app avisa, espera a cota voltar e aí resume.

## Como rodar

Precisa do Python 3.11 ou mais novo (testei no 3.13) e de uma chave do Gemini, que é gratuita no [Google AI Studio](https://aistudio.google.com/apikey).

```bash
git clone --depth 1 https://github.com/zabriduel/gemini-transcricao-chat.git
cd gemini-transcricao-chat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

No Linux ou no Mac, duas linhas mudam: `source venv/bin/activate` e `cp .env.example .env`. O `--depth 1` evita baixar o histórico antigo, que pesa mais de 100 MB.

Abra o `.env`, cole a sua chave em `GEMINI_API_KEY` e rode:

```bash
streamlit run src/main.py
```

O app abre em `http://localhost:8501`. Se não tiver um link à mão, o botão "Testar com um exemplo" usa o primeiro vídeo da história do YouTube, que tem 19 segundos.

## Onde fica cada coisa

```
src/
├── main.py            a tela e a ordem das etapas
├── youtube_utils.py   ID do vídeo, título, canal e legenda
├── gemini_utils.py    os prompts, as chamadas e as mensagens de erro do Gemini
├── pdf_utils.py       monta o PDF do resumo
├── style.css          só a capa; as cores e as fontes estão no config.toml
├── .streamlit/        tema claro e escuro
└── static/            a ilustração da capa e o ícone
```

## Limites

- Transcrição e resumo são feitos por IA e podem errar, principalmente nomes e números. Confira antes de usar.
- O Gemini só lê vídeos públicos, e o plano gratuito vai até 8 horas de vídeo do YouTube por dia, [segundo a documentação](https://ai.google.dev/gemini-api/docs/video-understanding).
- O vídeo mais longo que testei tem 1 hora. O modelo aceita cerca de 1 milhão de tokens por pedido, o que pela conta dá umas 3 horas de vídeo, mas isso eu não testei.
- O caminho da legenda pronta só foi testado com respostas simuladas, porque o YouTube recusa todos os pedidos que saem da minha rede.

## Créditos

- O nome é uma brincadeira com os Hashira de *Demon Slayer*. Em japonês, *hashira* quer dizer pilar.
- Fumi, a pessoa do pincel, é um desenho original, feito em SVG com o Claude para este projeto ([assets/fumi.svg](assets/fumi.svg)).
- A onda é [A Grande Onda de Kanagawa](https://commons.wikimedia.org/wiki/File:The_Great_Wave_off_Kanagawa-cutout.png), de Hokusai, em domínio público.
- Fontes [Reggae One](https://fonts.google.com/specimen/Reggae+One) e [Zen Kaku Gothic New](https://fonts.google.com/specimen/Zen+Kaku+Gothic+New), do Google Fonts.
