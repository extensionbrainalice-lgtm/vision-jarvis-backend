"""
Verificação OPCIONAL da assinatura da Alexa (segurança extra).
Ligue com ALEXA_VERIFY_SIGNATURE=1. Padrão: desligada (mais fácil para testar).
Se quiser limitar a UMA skill sua, defina ALEXA_SKILL_ID (aparece no console da Amazon).

Segue o roteiro oficial: confere o endereço do certificado, baixa o certificado,
confere validade e nome (echo-api.amazon.com), valida a assinatura do corpo
e exige que o pedido seja recente (até 150 segundos).
"""
import base64
import os
import re
import time
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urlparse

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

_CERT_CACHE = {}


class VerifyError(Exception):
    pass


def enabled():
    return os.getenv("ALEXA_VERIFY_SIGNATURE", "0").strip().lower() in ("1", "true", "sim", "yes")


def _check_cert_url(url):
    u = urlparse(url or "")
    ok = (
        u.scheme == "https"
        and (u.hostname or "").lower() == "s3.amazonaws.com"
        and (u.path or "").startswith("/echo.api/")
        and (u.port in (None, 443))
    )
    if not ok:
        raise VerifyError("endereço do certificado inválido")


def _load_cert(url):
    now = time.time()
    hit = _CERT_CACHE.get(url)
    if hit and now - hit[0] < 3600:
        return hit[1]
    with urllib.request.urlopen(url, timeout=3) as r:
        pem = r.read()
    certs = x509.load_pem_x509_certificates(pem)
    _CERT_CACHE[url] = (now, certs[0])
    return certs[0]


def verify(raw_body, headers, body_json):
    """Levanta VerifyError se algo estiver errado."""
    cert_url = headers.get("signaturecertchainurl")
    sig_b64 = headers.get("signature-256") or headers.get("signature")
    if not cert_url or not sig_b64:
        raise VerifyError("faltam cabeçalhos de assinatura")
    _check_cert_url(cert_url)

    # pedido recente
    ts = (body_json.get("request") or {}).get("timestamp", "")
    try:
        when = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
    except Exception:
        raise VerifyError("horário do pedido inválido")
    if abs((datetime.now(timezone.utc) - when).total_seconds()) > 150:
        raise VerifyError("pedido antigo demais")

    # skill certa (opcional)
    want = os.getenv("ALEXA_SKILL_ID", "").strip()
    if want:
        got = ((body_json.get("session") or {}).get("application") or {}).get("applicationId") or (
            ((body_json.get("context") or {}).get("System") or {}).get("application") or {}
        ).get("applicationId")
        if got != want:
            raise VerifyError("skill diferente da esperada")

    cert = _load_cert(cert_url)
    nvb = cert.not_valid_before_utc
    nva = cert.not_valid_after_utc
    nowu = datetime.now(timezone.utc)
    if not (nvb <= nowu <= nva):
        raise VerifyError("certificado fora da validade")
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        names = san.get_values_for_type(x509.DNSName)
    except Exception:
        names = []
    if "echo-api.amazon.com" not in names:
        raise VerifyError("certificado não é da Alexa")

    try:
        signature = base64.b64decode(sig_b64)
        algo = hashes.SHA256() if headers.get("signature-256") else hashes.SHA1()
        cert.public_key().verify(signature, raw_body, padding.PKCS1v15(), algo)
    except Exception:
        raise VerifyError("assinatura não confere")
