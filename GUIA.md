# Guia: ligar a Alice na sua Alexa (tudo grátis)

Resumo: você vai (1) pegar uma chave grátis do Google, (2) colocar o programa no ar no Render (grátis), e (3) criar a "skill" na Amazon. No fim, é só dizer: **"Alexa, abrir minha alice"**.

Tempo: uns 30 minutos. Custo: R$ 0.

> O que **eu já deixei pronto**: o código, a personalidade da Alice, o jeito de falar com a Alexa, os arquivos para colar e este guia.
> O que **só você pode fazer**: entrar nas suas contas (Google, Render, Amazon). Eu não tenho suas senhas, e é assim que deve ser.

---

## Passo 1 — Pegar a chave grátis do Gemini (o "cérebro" da Alice)

1. Abra https://aistudio.google.com/apikey
2. Entre com sua conta Google.
3. Clique em **Criar chave de API** (Create API key).
4. Copie a chave (um texto grande, começa com "AIza").
5. **Guarde só pra você.** Não mande em grupo nem coloque em arquivo.

Obs.: no plano grátis o Google pode usar suas conversas para melhorar os produtos dele. Não fale de senhas nem dados pessoais com a Alice.

Sobre o Grok (xAI): funciona, mas é **pago** (precisa de créditos). Por isso o padrão é o Gemini grátis.

---

## Passo 2 — Colocar no ar no Render (grátis)

O código está no GitHub: https://github.com/extensionbrainalice-lgtm/vision-jarvis-backend

1. Abra https://render.com e crie a conta (pode entrar com o GitHub ou com e-mail). **Não peça cartão**: o plano grátis não precisa.
2. Clique em **New +** e depois **Web Service**.
3. Escolha **Public Git Repository** e cole: `https://github.com/extensionbrainalice-lgtm/vision-jarvis-backend` → **Continue**.
4. Preencha:
   - **Name:** vision-jarvis
   - **Region:** a mais próxima (ex.: Ohio ou Virgínia)
   - **Root Directory:** `backend`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type:** **Free**
5. Role até **Environment Variables** e adicione:
   - `GEMINI_API_KEY` = (a chave do passo 1)
   - `PYTHON_VERSION` = `3.12.8`
   - (opcional) `PERSONA` = `alice` (ou `jarvis`)
6. Clique em **Create Web Service** e espere ficar "Live" (uns 3 a 5 minutos).
7. Copie o endereço que aparece no topo, tipo `https://vision-jarvis-xxxx.onrender.com`.
8. Teste: abra esse endereço no navegador. Deve aparecer `"status":"Vision-Jarvis online"`.

**Atenção (importante):** no plano grátis o Render "dorme" depois de 15 minutos sem uso. A primeira chamada depois disso demora cerca de 1 minuto, e a Alexa desiste em 8 segundos. Para evitar:
- Crie uma conta grátis em https://uptimerobot.com, clique em **Add New Monitor**, tipo **HTTP(s)**, endereço `https://SEU-ENDERECO.onrender.com/health`, intervalo **5 minutos**. Assim o servidor fica acordado.
- Mesmo assim, se a Alexa falhar na primeira vez, é só falar de novo.

---

## Passo 3 — Criar a skill na Amazon (grátis)

Use **a mesma conta Amazon da sua Echo**. Assim a skill aparece sozinha na sua Alexa, sem precisar publicar.

1. Abra https://developer.amazon.com/alexa/console/ask e entre com a conta da Amazon (a da Echo). Se pedir, crie a conta de desenvolvedor (é grátis).
2. Clique em **Create Skill**.
3. **Skill name:** Minha Alice. **Primary locale:** Portuguese (BR). Clique em Next.
4. Tipo: **Other** → **Custom**. Hosting: **Provision your own**. Next.
5. Template: **Start from scratch**. Crie a skill.
6. No menu da esquerda: **Build → Invocation**. Confira se o nome é `minha alice` (se não for, escreva) e salve.
7. **Build → Interaction Model → JSON Editor.** Apague tudo e cole o conteúdo do arquivo `alexa/interactionModel.json`. Clique em **Save Model** e depois **Build Model**. Espere terminar.
8. **Build → Endpoint:** escolha **HTTPS**.
   - Em **Default Region** cole o endereço do Render com `/alexa` no fim, assim: `https://vision-jarvis-xxxx.onrender.com/alexa`
   - Na caixa embaixo, escolha: **"My development endpoint is a sub-domain of a domain that has a wildcard certificate from a certificate authority"**.
   - Clique em **Save**.
9. Aba **Test**: troque "Off" por **Development**. Digite ou fale: `abrir minha alice`. Depois: `me ajude com uma receita de bolo`.

---

## Passo 4 — Falar com a Echo

1. Confira no app Alexa que o idioma da Echo é **Português (Brasil)**.
2. Diga: **"Alexa, abrir minha alice"**.
3. Ela responde "Oi, aqui é a Alice…". Aí você diz, por exemplo: **"me ajude com uma receita de bolo"**, **"quero saber sobre o Egito"**.
4. Para sair: **"parar"**.

Se a Alexa disser "não consegui acessar a skill": veja se o endereço do passo 3 está certo (com `/alexa` no fim) e se o Render está "Live".

---

## Segurança extra (opcional, depois que tudo funcionar)

No Render, adicione as variáveis:
- `ALEXA_VERIFY_SIGNATURE` = `1` (só aceita pedidos que realmente vêm da Amazon)
- `ALEXA_SKILL_ID` = o ID da sua skill (aparece no console da Amazon, no começo do endereço da skill: `amzn1.ask.skill....`)

---

## Testar no computador (opcional)

```
cd backend
pip install -r requirements-dev.txt
pytest -v
uvicorn main:app --port 8000
../scripts/testar_alexa.sh
```

## Resumo do que é seu e do que é meu

| Coisa | Quem faz |
|---|---|
| Código, personalidade da Alice, arquivos da Alexa, guia | Já pronto |
| Chave do Gemini (conta Google) | Você |
| Conta e deploy no Render | Você |
| Conta e skill na Amazon | Você |
| Uptime Robot (manter acordado) | Você (opcional) |
