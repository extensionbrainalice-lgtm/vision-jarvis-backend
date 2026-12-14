"""
Lógica da skill Alexa (sem depender do FastAPI, para ser fácil de testar).

Regras da Alexa que respeitamos:
- Resposta em até 8 segundos -> usamos um limite de ALEXA_TIMEOUT (padrão 6,5 s).
- Fala curta.
- Sempre devolve um JSON válido, mesmo com pedido estranho ou sem "slots".
"""
import asyncio
import os
from concurrent.futures import ThreadPoolExecutor

import persona

# Pool próprio: se a IA demorar, a resposta amigável sai na hora sem esperar a thread.
_POOL = ThreadPoolExecutor(max_workers=8)

LAUNCH_TEXT = "Oi, aqui é a Alice. Pode falar, o que você precisa?"
LAUNCH_REPROMPT = "Pode perguntar o que quiser. É só falar."
HELP_TEXT = (
    "Eu sou a Alice. Você pode dizer: me ajude com, e a sua dúvida. "
    "Por exemplo: me ajude com uma receita de bolo. O que você quer saber?"
)
HELP_REPROMPT = "O que você quer saber?"
BYE_TEXT = "Até mais! Fico por aqui."
NOT_UNDERSTOOD = "Não peguei essa. Tenta dizer: me ajude com, e a sua dúvida."
EMPTY_QUERY = "Não ouvi direito. Pode repetir a pergunta?"
TIMEOUT_TEXT = "Estou demorando mais que o normal para pensar. Pergunta de novo daqui a pouco?"
MORE_TEXT = "Quer saber mais alguma coisa?"
UNKNOWN_REQUEST = "Hmm, não entendi esse pedido. Pode tentar de novo?"


def _timeout():
    try:
        return float(os.getenv("ALEXA_TIMEOUT", "6.5"))
    except ValueError:
        return 6.5


def build(text, end=False, reprompt=None, attrs=None):
    resp = {"outputSpeech": {"type": "PlainText", "text": text}, "shouldEndSession": end}
    if not end:
        resp["reprompt"] = {
            "outputSpeech": {"type": "PlainText", "text": reprompt or MORE_TEXT}
        }
    return {"version": "1.0", "sessionAttributes": attrs or {}, "response": resp}


def _get(d, *path, default=None):
    """Lê d[a][b][c] sem quebrar se faltar algo."""
    cur = d
    for key in path:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(key)
        if cur is None:
            return default
    return cur


def _user_id(body):
    uid = _get(body, "session", "user", "userId") or _get(body, "context", "System", "user", "userId")
    return "alexa:" + str(uid)[-24:] if uid else "alexa"


def _slot_text(body):
    """Pega o texto do slot 'query' (ou qualquer slot preenchido)."""
    slots = _get(body, "request", "intent", "slots", default={})
    if not isinstance(slots, dict):
        return ""
    q = slots.get("query")
    if isinstance(q, dict) and q.get("value"):
        return str(q["value"]).strip()
    for s in slots.values():
        if isinstance(s, dict) and s.get("value"):
            return str(s["value"]).strip()
    return ""


async def _ask(text, user_id):
    try:
        loop = asyncio.get_running_loop()
        fut = loop.run_in_executor(
            _POOL,
            persona.get_persona_response,
            text,
            "",
            user_id,
            True,
            max(1.0, _timeout() - 0.5),
        )
        reply = await asyncio.wait_for(fut, timeout=_timeout())
    except asyncio.TimeoutError:
        return None
    return reply


async def handle_alexa(body):
    """Recebe o JSON da Alexa e devolve o JSON de resposta. Nunca levanta erro."""
    try:
        return await _handle(body if isinstance(body, dict) else {})
    except Exception as e:  # rede de segurança final
        print("[alexa] erro inesperado:", repr(e))
        return build("Tive um probleminha aqui. Tenta de novo?", end=False)


async def _handle(body):
    rtype = _get(body, "request", "type", default="")
    attrs = _get(body, "session", "attributes", default={})
    if not isinstance(attrs, dict):
        attrs = {}

    if rtype == "LaunchRequest":
        return build(LAUNCH_TEXT, reprompt=LAUNCH_REPROMPT, attrs=attrs)

    if rtype == "SessionEndedRequest":
        # A Alexa não aceita fala aqui.
        return {"version": "1.0", "response": {}}

    if rtype == "IntentRequest":
        name = _get(body, "request", "intent", "name", default="")
        if name == "AMAZON.HelpIntent":
            return build(HELP_TEXT, reprompt=HELP_REPROMPT, attrs=attrs)
        if name in ("AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent"):
            return build(BYE_TEXT, end=True)
        if name == "QueryIntent":
            text = _slot_text(body)
            if not text:
                return build(EMPTY_QUERY, reprompt=HELP_REPROMPT, attrs=attrs)
            reply = await _ask(text, _user_id(body))
            if reply is None:
                return build(TIMEOUT_TEXT, reprompt=HELP_REPROMPT, attrs=attrs)
            return build(reply, reprompt=MORE_TEXT, attrs=attrs)
        # AMAZON.FallbackIntent e qualquer intenção desconhecida
        return build(NOT_UNDERSTOOD, reprompt=HELP_REPROMPT, attrs=attrs)

    return build(UNKNOWN_REQUEST, reprompt=HELP_REPROMPT, attrs=attrs)
