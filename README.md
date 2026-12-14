# Vision-Jarvis (com Alice)

Assistente pessoal multimodal (visão + voz) com Web, PWA e **Alexa**. Tudo pode rodar de graça.

👉 **Quer ligar na Alexa? Leia o [GUIA.md](GUIA.md).**

## Estrutura

- `backend/` — FastAPI: personas (Alice / Jarvis), LLM (Gemini grátis ou Grok pago), visão, endpoint Alexa
  - `persona.py` personas (variável `PERSONA`)
  - `llm.py` Gemini (padrão, grátis) e xAI Grok (pago) — `LLM_PROVIDER`
  - `vision.py` análise de imagem
  - `alexa_handler.py` / `alexa_verify.py` — skill Alexa e verificação opcional de assinatura
  - `tests/` — testes (`pytest`), sem internet e sem chaves
  - `Dockerfile`, `.env.example`
- `alexa/` — `interactionModel.json` (invocação "minha alice") e `skill.json`
- `frontend/` — React (câmera + chat)
- `render.yaml` — deploy grátis no Render
- `scripts/testar_alexa.sh` — testa o `/alexa` com curl

## Rodar

```bash
cd backend
pip install -r requirements.txt
export GEMINI_API_KEY=...   # chave grátis em aistudio.google.com/apikey
uvicorn main:app --port 8000
```

## Variáveis de ambiente

Veja `backend/.env.example`. Principais: `LLM_PROVIDER` (gemini|xai), `GEMINI_API_KEY`, `XAI_API_KEY` (pago), `PERSONA` (alice|jarvis), `ALEXA_TIMEOUT`, `ALEXA_VERIFY_SIGNATURE`.

## Endpoints

- `GET /`, `GET /health`
- `POST /chat` — texto, com imagem opcional (base64)
- `POST /chat/upload` — upload de arquivo
- `POST /alexa` — skill Alexa (Launch, QueryIntent, Help, Stop/Cancel, Fallback, SessionEnded)
