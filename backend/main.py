"""
Vision-Jarvis Backend - FastAPI
Web, PWA e Alexa.
"""
import base64
import json

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import alexa_handler
import alexa_verify
import persona
from vision import analyze_image

app = FastAPI(title="Vision-Jarvis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    image_base64: str | None = None
    user_id: str = "default"


@app.get("/")
def root():
    return {"status": "Vision-Jarvis online", "version": "2.0", "persona": persona.current_persona()}


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/chat")
async def chat(request: ChatRequest):
    vision_context = ""
    if request.image_base64:
        vision_context = analyze_image(request.image_base64)
    response = persona.get_persona_response(
        message=request.message, vision_context=vision_context, user_id=request.user_id
    )
    return {"response": response, "vision_context": vision_context}


@app.post("/chat/upload")
async def chat_upload(message: str = Form(...), file: UploadFile = File(None)):
    vision_context = ""
    if file:
        contents = await file.read()
        vision_context = analyze_image(base64.b64encode(contents).decode())
    response = persona.get_persona_response(message=message, vision_context=vision_context)
    return {"response": response, "vision_context": vision_context}


@app.post("/alexa")
async def alexa_endpoint(request: Request):
    raw = await request.body()
    try:
        body = json.loads(raw.decode("utf-8") or "{}")
    except Exception:
        body = {}
    if alexa_verify.enabled():
        try:
            alexa_verify.verify(raw, {k.lower(): v for k, v in request.headers.items()}, body)
        except alexa_verify.VerifyError as e:
            return JSONResponse({"erro": "assinatura inválida: %s" % e}, status_code=400)
    return await alexa_handler.handle_alexa(body)
