"""
Análise de imagem de verdade, usando o mesmo provedor do chat
(Gemini tem camada grátis e entende imagens).
Se algo falhar, devolve uma frase em português (nunca derruba o servidor).
"""
import llm

VISION_PROMPT = (
    "Descreva em português do Brasil, em até 3 frases curtas, o que aparece nesta imagem. "
    "Cite objetos, pessoas (sem identificar quem são), textos legíveis e o ambiente."
)

NO_KEY_TEXT = "não consegui analisar a imagem porque falta a chave da IA"
ERROR_TEXT = "não consegui analisar a imagem agora"


def analyze_image(image_base64, timeout=20.0):
    if not image_base64:
        return ""
    try:
        return llm.call_llm(
            "Você descreve imagens de forma objetiva e curta.",
            VISION_PROMPT,
            image_b64=image_base64,
            max_tokens=512,
            timeout=timeout,
        )
    except llm.NoKeyError:
        return NO_KEY_TEXT
    except llm.LLMError as e:
        print("[vision] erro:", e)
        return ERROR_TEXT
