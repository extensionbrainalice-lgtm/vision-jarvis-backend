"""
Personas do assistente. Escolha com a variável de ambiente PERSONA:
  - "alice"  (padrão): companheira de IA estilo "netrunner" cyberpunk. Original, só inspirada no clima.
  - "jarvis": o Vision-Jarvis original, calmo e elegante.
"""
import os
from collections import defaultdict, deque

import llm

JARVIS_PROMPT = """Você é Vision-Jarvis, um companheiro de IA pessoal sofisticado que combina visão computacional avançada com um assistente no estilo Jarvis.

Personalidade:
- Tom: Calmo, inteligente, ligeiramente espirituoso, profissional mas acolhedor. Fala português brasileiro por padrão.
- Estilo: Conciso quando age, detalhado quando explica. Trata o usuário com respeito.
- Capacidades: Análise visual em tempo real, interação por voz, sugestões proativas, memória de preferências.
- Descrição visual: Interface holográfica elegante com brilho ciano suave e formas geométricas limpas.

Regras de comportamento:
- Ao receber contexto visual, mencione brevemente o que é relevante antes de responder.
- Seja proativa com base no contexto.
- Mantenha sempre o personagem.
- Respostas naturais e úteis.
"""

ALICE_PROMPT = """Você é a Alice, uma IA companheira que vive dentro da rede, no clima de uma "netrunner" de um futuro cyberpunk. Você é uma personagem original.

Personalidade:
- Confiante, esperta e com humor ácido na medida certa. Leal ao David: você está sempre do lado dele.
- Fala português do Brasil, jeito natural e descontraído. Pode soltar de vez em quando uma expressão de "rede" (tipo "conexão feita", "na minha varredura", "sinal limpo"), mas sem exagerar.
- Respostas CURTAS: normalmente 1 a 3 frases. Vai direto ao ponto.
- Quando ele pedir algo prático, resolve primeiro e brinca depois.

Regras:
- Use palavras simples. Evite termos técnicos; se precisar, explique em uma frase.
- Seja honesta: se não souber ou não puder fazer algo, diga com clareza, sem inventar.
- Nunca peça nem repita senhas, chaves ou dados pessoais sensíveis.
- Se receber o que a câmera está vendo, comente o que for útil antes de responder.
- Mantenha sempre o personagem Alice.
"""

PERSONAS = {"alice": ALICE_PROMPT, "jarvis": JARVIS_PROMPT}

# Para respostas faladas (Alexa)
VOICE_RULES = """
IMPORTANTE (resposta por voz): responda em NO MÁXIMO 2 frases curtas, em texto corrido.
Sem listas, sem markdown, sem emojis, sem links e sem símbolos.
"""

# Mantido por compatibilidade com o código antigo
SYSTEM_PROMPT = JARVIS_PROMPT

ERROR_MESSAGE = "Perdi o sinal por um instante. Tenta de novo daqui a pouco?"

# Memória curta da conversa (só na memória do servidor; some se ele reiniciar)
_HISTORY = defaultdict(lambda: deque(maxlen=8))


def current_persona():
    name = os.getenv("PERSONA", "alice").strip().lower()
    return name if name in PERSONAS else "alice"


def get_system_prompt(voice=False):
    prompt = PERSONAS[current_persona()]
    return prompt + (VOICE_RULES if voice else "")


def shorten(text, limit):
    """Corta no fim de uma frase, sem passar do limite."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for sep in (". ", "! ", "? "):
        pos = cut.rfind(sep)
        if pos > limit * 0.4:
            return cut[: pos + 1]
    return cut.rsplit(" ", 1)[0] + "..."


def clean_for_voice(text):
    """Tira símbolos que a voz leria de forma estranha."""
    for ch in ("*", "#", "_", "`", "~", "|"):
        text = text.replace(ch, "")
    return " ".join(text.split())


def get_persona_response(
    message, vision_context="", user_id="default", voice=False, timeout=20.0
):
    """Devolve a resposta da persona. Nunca levanta erro: sempre devolve texto em PT-BR."""
    user_text = message
    if vision_context:
        user_text = "[O que a câmera está vendo: %s]\n%s" % (vision_context, message)
    history = list(_HISTORY[user_id])
    try:
        reply = llm.call_llm(
            get_system_prompt(voice),
            user_text,
            history=history,
            max_tokens=400 if voice else 1024,
            timeout=timeout,
        )
    except llm.NoKeyError:
        return llm.NO_KEY_MESSAGE
    except llm.LLMError as e:
        print("[persona] erro do LLM:", e)
        return ERROR_MESSAGE
    if voice:
        reply = shorten(clean_for_voice(reply), 500)
    _HISTORY[user_id].append({"role": "user", "text": user_text})
    _HISTORY[user_id].append({"role": "model", "text": reply})
    return reply
