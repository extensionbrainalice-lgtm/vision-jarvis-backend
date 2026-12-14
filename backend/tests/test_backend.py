"""
Testes automáticos. Rodar:  cd backend && pip install -r requirements-dev.txt && pytest -v
Nenhum teste usa internet nem chave de verdade (o cérebro é simulado).
"""
import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import alexa_handler
import llm
import main
import persona

SAMPLES = Path(__file__).parent / "samples"
client = TestClient(main.app)


def sample(name):
    return json.loads((SAMPLES / name).read_text())


@pytest.fixture(autouse=True)
def limpa_ambiente(monkeypatch):
    for var in ("GEMINI_API_KEY", "XAI_API_KEY", "LLM_PROVIDER", "PERSONA",
                "ALEXA_VERIFY_SIGNATURE", "ALEXA_TIMEOUT", "ALEXA_SKILL_ID"):
        monkeypatch.delenv(var, raising=False)
    persona._HISTORY.clear()


def fala(resp):
    return resp["response"]["outputSpeech"]["text"]


# ---------- Alexa, SEM chave ----------
def test_launch():
    r = client.post("/alexa", json=sample("launch.json"))
    assert r.status_code == 200
    j = r.json()
    assert "Alice" in fala(j)
    assert j["response"]["shouldEndSession"] is False
    assert "reprompt" in j["response"]


def test_query_sem_chave_avisa_em_portugues():
    r = client.post("/alexa", json=sample("query.json"))
    assert r.status_code == 200
    assert "GEMINI_API_KEY" in fala(r.json())


def test_help():
    j = client.post("/alexa", json=sample("help.json")).json()
    assert "me ajude com" in fala(j)
    assert j["response"]["shouldEndSession"] is False


@pytest.mark.parametrize("name", ["AMAZON.StopIntent", "AMAZON.CancelIntent"])
def test_stop_cancel(name):
    body = sample("stop.json")
    body["request"]["intent"]["name"] = name
    j = client.post("/alexa", json=body).json()
    assert j["response"]["shouldEndSession"] is True
    assert "reprompt" not in j["response"]


def test_fallback():
    j = client.post("/alexa", json=sample("fallback.json")).json()
    assert j["response"]["shouldEndSession"] is False
    assert "reprompt" in j["response"]


def test_query_sem_slot_nao_quebra():
    r = client.post("/alexa", json=sample("query_sem_slot.json"))
    assert r.status_code == 200
    assert "repetir" in fala(r.json())


def test_session_ended_sem_fala():
    r = client.post("/alexa", json=sample("session_ended.json"))
    assert r.status_code == 200
    assert "outputSpeech" not in r.json()["response"]


def test_lixo_no_corpo_nao_quebra():
    r = client.post("/alexa", content=b"isso nao e json", headers={"content-type": "application/json"})
    assert r.status_code == 200
    r = client.post("/alexa", json={"request": {"type": "CoisaEstranha"}})
    assert r.status_code == 200
    r = client.post("/alexa", json=[1, 2, 3])
    assert r.status_code == 200


# ---------- Alexa, com cérebro SIMULADO ----------
def test_query_com_llm_simulado(monkeypatch):
    chamadas = {}

    def falso(system, user_text, history=None, image_b64=None, max_tokens=0, timeout=0):
        chamadas["system"] = system
        chamadas["user"] = user_text
        return "Claro! Misture farinha, ovos e açúcar. **Asse** por 40 minutos."

    monkeypatch.setattr(llm, "call_llm", falso)
    j = client.post("/alexa", json=sample("query.json")).json()
    assert "Misture farinha" in fala(j)
    assert "*" not in fala(j)  # limpo para voz
    assert chamadas["user"] == "uma receita de bolo"
    assert "NO MÁXIMO 2 frases" in chamadas["system"]  # modo voz
    assert j["response"]["shouldEndSession"] is False


def test_resposta_longa_e_encurtada(monkeypatch):
    monkeypatch.setattr(llm, "call_llm", lambda *a, **k: "Frase um. " * 200)
    j = client.post("/alexa", json=sample("query.json")).json()
    assert len(fala(j)) <= 505


def test_timeout_responde_simpatico(monkeypatch):
    monkeypatch.setenv("ALEXA_TIMEOUT", "0.5")

    def lento(*a, **k):
        time.sleep(2)
        return "tarde demais"

    monkeypatch.setattr(llm, "call_llm", lento)
    t0 = time.time()
    j = client.post("/alexa", json=sample("query.json")).json()
    assert time.time() - t0 < 1.5
    assert "demorando" in fala(j)


def test_erro_do_llm_responde_simpatico(monkeypatch):
    def quebra(*a, **k):
        raise llm.LLMError("boom")

    monkeypatch.setattr(llm, "call_llm", quebra)
    j = client.post("/alexa", json=sample("query.json")).json()
    assert "sinal" in fala(j)


# ---------- Personas ----------
def test_persona_padrao_alice():
    assert persona.current_persona() == "alice"
    assert "Alice" in persona.get_system_prompt()


def test_persona_jarvis(monkeypatch):
    monkeypatch.setenv("PERSONA", "jarvis")
    assert "Vision-Jarvis" in persona.get_system_prompt()
    monkeypatch.setenv("PERSONA", "invalida")
    assert persona.current_persona() == "alice"


# ---------- Chat e imagem ----------
def test_chat_sem_chave():
    r = client.post("/chat", json={"message": "oi"})
    assert r.status_code == 200
    assert "GEMINI_API_KEY" in r.json()["response"]


def test_chat_com_imagem_sem_chave():
    r = client.post("/chat", json={"message": "o que é isso?", "image_base64": "aGVsbG8="})
    assert r.status_code == 200
    assert "chave" in r.json()["vision_context"]


def test_upload_sem_chave():
    r = client.post("/chat/upload", data={"message": "oi"}, files={"file": ("a.png", b"\x89PNGfake", "image/png")})
    assert r.status_code == 200


def test_chat_com_imagem_simulada(monkeypatch):
    vistos = {}

    def falso(system, user_text, history=None, image_b64=None, max_tokens=0, timeout=0):
        if image_b64:
            vistos["img"] = image_b64
            return "Uma mesa com um copo."
        vistos["texto"] = user_text
        return "Vejo um copo na mesa."

    monkeypatch.setattr(llm, "call_llm", falso)
    r = client.post("/chat", json={"message": "o que tem aí?", "image_base64": "aGVsbG8="}).json()
    assert r["vision_context"] == "Uma mesa com um copo."
    assert "Uma mesa com um copo." in vistos["texto"]
    assert r["response"] == "Vejo um copo na mesa."


# ---------- Montagem dos pedidos ao Gemini / Grok (sem internet) ----------
def test_gemini_payload(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "chave-falsa")
    visto = {}

    def post(url, headers, payload, timeout):
        visto.update(url=url, headers=headers, payload=payload)
        return {"candidates": [{"content": {"parts": [{"text": "oi!"}]}}]}

    monkeypatch.setattr(llm, "_post", post)
    out = llm.call_llm("sistema", "olá", history=[{"role": "user", "text": "a"}, {"role": "model", "text": "b"}],
                       image_b64="iVBORw0KGgo=")
    assert out == "oi!"
    assert visto["url"].endswith("/models/gemini-3.5-flash-lite:generateContent")
    assert visto["headers"]["x-goog-api-key"] == "chave-falsa"
    roles = [c["role"] for c in visto["payload"]["contents"]]
    assert roles == ["user", "model", "user"]
    assert visto["payload"]["contents"][-1]["parts"][1]["inline_data"]["mime_type"] == "image/png"


def test_xai_e_fallback(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("XAI_API_KEY", "x")
    urls = []

    def post(url, headers, payload, timeout):
        urls.append(url)
        if "generativelanguage" in url:
            raise llm.LLMError("gemini fora do ar")
        assert headers["Authorization"] == "Bearer x"
        return {"choices": [{"message": {"content": "resposta do grok"}}]}

    monkeypatch.setattr(llm, "_post", post)
    assert llm.call_llm("s", "u") == "resposta do grok"
    assert "api.x.ai" in urls[-1] and len(urls) == 2


# ---------- Assinatura (opcional) ----------
def test_assinatura_ligada_rejeita_sem_cabecalho(monkeypatch):
    monkeypatch.setenv("ALEXA_VERIFY_SIGNATURE", "1")
    r = client.post("/alexa", json=sample("launch.json"))
    assert r.status_code == 400


def test_assinatura_endereco_falso(monkeypatch):
    monkeypatch.setenv("ALEXA_VERIFY_SIGNATURE", "1")
    r = client.post("/alexa", json=sample("launch.json"),
                    headers={"Signature-256": "abc", "SignatureCertChainUrl": "https://evil.com/echo.api/x.pem"})
    assert r.status_code == 400
