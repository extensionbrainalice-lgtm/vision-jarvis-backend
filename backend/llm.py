"""
Conexão com o "cérebro" (LLM).

Provedores:
- gemini (padrão) -> Google Gemini. Tem plano GRÁTIS (R$ 0). Chave: GEMINI_API_KEY
- xai             -> Grok da xAI. É PAGO (precisa de créditos). Chave: XAI_API_KEY

Nada de chave dentro do código: tudo vem de variáveis de ambiente.
Só usa a biblioteca padrão do Python (urllib), sem dependências extras.
"""
import base64
import json
import os
import urllib.error
import urllib.request

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
XAI_URL = "https://api.x.ai/v1/chat/completions"

# Modelos padrão (conferidos na documentação em dez/2026). Dá para trocar por variável de ambiente.
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"  # tem camada grátis, rápido (bom pra voz)
DEFAULT_XAI_MODEL = "grok-4.7"  # pago


class LLMError(Exception):
    """Falha ao falar com o provedor (rede, tempo, erro da API)."""


class NoKeyError(LLMError):
    """Nenhuma chave configurada."""


NO_KEY_MESSAGE = (
    "Ainda não estou conectada a um cérebro de IA. "
    "Falta colocar a chave grátis do Gemini (GEMINI_API_KEY) no servidor. "
    "O guia GUIA.md explica o passo a passo."
)


def _provider_order():
    """Provedor escolhido primeiro; o outro entra como reserva se tiver chave."""
    main = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    if main not in ("gemini", "xai"):
        main = "gemini"
    other = "xai" if main == "gemini" else "gemini"
    return [main, other]


def _has_key(provider):
    var = "GEMINI_API_KEY" if provider == "gemini" else "XAI_API_KEY"
    return bool(os.getenv(var, "").strip())


def detect_mime(image_b64):
    """Descobre o tipo da imagem pelos primeiros bytes."""
    try:
        head = base64.b64decode(image_b64[:48] + "=" * (-len(image_b64[:48]) % 4))
    except Exception:
        return "image/jpeg"
    if head.startswith(b"\x89PNG"):
        return "image/png"
    if head.startswith(b"RIFF") and b"WEBP" in head:
        return "image/webp"
    return "image/jpeg"


def clean_b64(image_b64):
    """Tira o prefixo 'data:image/...;base64,' se vier."""
    if image_b64 and image_b64.startswith("data:") and "," in image_b64:
        return image_b64.split(",", 1)[1]
    return image_b64


def _post(url, headers, payload, timeout):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8")[:200]
        except Exception:
            pass
        raise LLMError("HTTP %s: %s" % (e.code, detail))
    except Exception as e:  # rede, tempo esgotado, JSON ruim...
        raise LLMError(str(e))


def _call_gemini(system, history, user_text, image_b64, max_tokens, timeout):
    key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    contents = [
        {"role": "user" if h["role"] == "user" else "model", "parts": [{"text": h["text"]}]}
        for h in history
    ]
    parts = [{"text": user_text}]
    if image_b64:
        b64 = clean_b64(image_b64)
        parts.append({"inline_data": {"mime_type": detect_mime(b64), "data": b64}})
    contents.append({"role": "user", "parts": parts})
    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": contents,
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.8},
    }
    data = _post(
        GEMINI_URL.format(model=model),
        {"Content-Type": "application/json", "x-goog-api-key": key},
        payload,
        timeout,
    )
    try:
        text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError, TypeError):
        raise LLMError("Resposta vazia do Gemini: %s" % str(data)[:200])
    if not text.strip():
        raise LLMError("Gemini devolveu texto vazio")
    return text.strip()


def _call_xai(system, history, user_text, image_b64, max_tokens, timeout):
    key = os.getenv("XAI_API_KEY", "").strip()
    model = os.getenv("XAI_MODEL", DEFAULT_XAI_MODEL).strip()
    messages = [{"role": "system", "content": system}]
    for h in history:
        messages.append(
            {"role": "user" if h["role"] == "user" else "assistant", "content": h["text"]}
        )
    if image_b64:
        b64 = clean_b64(image_b64)
        content = [
            {"type": "text", "text": user_text},
            {
                "type": "image_url",
                "image_url": {"url": "data:%s;base64,%s" % (detect_mime(b64), b64)},
            },
        ]
    else:
        content = user_text
    messages.append({"role": "user", "content": content})
    payload = {"model": model, "messages": messages, "max_tokens": max_tokens}
    data = _post(
        XAI_URL,
        {"Content-Type": "application/json", "Authorization": "Bearer " + key},
        payload,
        timeout,
    )
    try:
        text = data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError):
        raise LLMError("Resposta vazia do Grok: %s" % str(data)[:200])
    if not text.strip():
        raise LLMError("Grok devolveu texto vazio")
    return text.strip()


_CALLERS = {"gemini": _call_gemini, "xai": _call_xai}


def call_llm(system, user_text, history=None, image_b64=None, max_tokens=1024, timeout=20.0):
    """
    Chama o provedor escolhido (LLM_PROVIDER, padrão gemini). Se falhar e o outro
    provedor tiver chave, tenta o outro. Sem nenhuma chave -> NoKeyError.
    """
    history = history or []
    providers = [p for p in _provider_order() if _has_key(p)]
    if not providers:
        raise NoKeyError(NO_KEY_MESSAGE)
    last = None
    for p in providers:
        try:
            return _CALLERS[p](system, history, user_text, image_b64, max_tokens, timeout)
        except LLMError as e:
            last = e
    raise last
