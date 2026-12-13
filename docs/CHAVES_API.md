# Chaves de API: como conseguir e configurar

[← voltar ao README](../README.md)

O Prova Virtual preenche os dados do vinho de três formas. Só a **foto do rótulo** precisa de chave:

| Forma de preencher | Serviço | Precisa de chave? | Sem configurar nada |
|---|---|---|---|
| Código de barras (EAN) | [Open Food Facts](https://world.openfoodfacts.org) | ❌ não | ✅ funciona |
| QR code | lido no próprio navegador | ❌ não | ✅ funciona |
| Foto do rótulo | [Google Gemini](https://ai.google.dev) | ✅ `GEMINI_API_KEY` | ⚠️ devolve um vinho de demonstração, com aviso na tela |

O app funciona sem nenhuma chave. A chave do Gemini só troca a leitura simulada do rótulo pela leitura de verdade.

---

## 1. Chave do Google Gemini (foto do rótulo)

O Gemini lê o texto da foto do rótulo e devolve nome, produtor, país, safra, tipo e teor alcoólico.
A chave é gratuita e não exige cartão de crédito.

### Passo a passo

1. Acesse **https://aistudio.google.com/apikey** e entre com uma conta Google.
2. No primeiro acesso, aceite os termos de uso do Google AI Studio.
3. Clique em **Create API key** (Criar chave de API).
   - Se ele pedir um projeto do Google Cloud, escolha um existente ou deixe que ele crie um novo.
4. Copie a chave gerada. Ela é uma sequência longa de letras e números, normalmente começando com `AIza`.
5. Na pasta `back/`, crie o arquivo `.env` a partir do modelo:

   ```bash
   cd back
   cp .env.example .env
   ```

6. Abra o `back/.env` e cole a chave depois do `=`, sem aspas e sem espaços:

   ```
   GEMINI_API_KEY=cole_sua_chave_aqui
   ```

7. Reinicie o back-end (`Ctrl+C` e `python app.py` de novo). O `.env` só é lido quando o servidor sobe.

### Como conferir se funcionou

- Na tela, use **Foto do rótulo** ou **Enviar imagem** com a foto de um rótulo real.
  Se o aviso disser `Dados encontrados via Leitura do rótulo (Gemini)`, a chave está funcionando.
  Se disser `via Simulação`, o back-end não encontrou a chave: confira o passo 6 e reinicie o servidor.
- Ou pelo terminal, com o back-end rodando:

  ```bash
  curl -F "imagem=@/caminho/da/foto-do-rotulo.jpg" http://127.0.0.1:5000/vinhos/rotulo
  ```

### Problemas comuns

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| Aviso "Leitura simulada" | `.env` ausente, chave vazia ou servidor não reiniciado | confira `back/.env` e reinicie o back-end |
| "Não foi possível ler o rótulo" e `API key not valid` no `back/logs/debug.log` | chave copiada errada ou apagada | gere outra chave no AI Studio |
| Erro `429` / `RESOURCE_EXHAUSTED` no log | limite gratuito de requisições atingido | espere alguns minutos (o limite é por minuto e por dia) |
| Erro `404` / modelo não encontrado no log | o nome do modelo mudou ou não está disponível para a sua chave | troque `MODELO_GEMINI` em `back/constantes.py` por um modelo listado no AI Studio |

Os limites da camada gratuita mudam com o tempo. Confira os valores atuais em
https://ai.google.dev/gemini-api/docs/rate-limits.

### Cuidados de segurança

- **Nunca faça commit do `.env`.** Ele já está no `.gitignore`. No repositório vai só o `.env.example`, com a chave vazia.
- Não cole a chave no código, no notebook, no README nem em prints do vídeo de apresentação.
- Se a chave vazar (por exemplo, num commit), apague-a em https://aistudio.google.com/apikey e gere outra.
- Na camada gratuita, o Google pode usar o conteúdo enviado para melhorar seus produtos. Por isso o app não grava a foto,
  e o ideal é fotografar só o rótulo (sem pessoas ou ambiente ao fundo). Veja a seção de segurança em
  [DETALHES.md](DETALHES.md#8-desenvolvimento-de-software-seguro).

---

## 2. Open Food Facts (código de barras): sem chave

O [Open Food Facts](https://world.openfoodfacts.org) é uma base pública e colaborativa de produtos. A busca pelo código de
barras funciona sem cadastro e sem chave. O back-end se identifica com um `User-Agent` próprio
(`USER_AGENT` em `back/constantes.py`), como a base pede.

- Nem todo vinho está cadastrado. Quando não estiver, o app avisa e o usuário preenche os dados à mão.
- Para testar, procure um vinho em https://world.openfoodfacts.org e use o código de barras dele, ou pelo terminal:

  ```bash
  curl http://127.0.0.1:5000/vinhos/codigo/<código de barras>
  ```

- Quem quiser pode cadastrar vinhos que faltam pelo app do Open Food Facts. Os dados ficam disponíveis para todos.

## 3. QR code: sem chave

O QR code é lido no próprio navegador, com a biblioteca `html5-qrcode`. Se o QR tiver um código de produto, o app busca no
Open Food Facts. Se tiver um link (rótulo eletrônico), o app só mostra o link: por segurança, o back-end nunca acessa
endereços lidos de QR codes.

> A câmera só funciona em `localhost`/`127.0.0.1` ou em `https`. Sem câmera, use **Enviar imagem**.
