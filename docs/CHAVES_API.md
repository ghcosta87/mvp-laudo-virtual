# Chaves de API: como conseguir e configurar

[← voltar ao README](../README.md)

O Prova Virtual preenche os dados do vinho de três formas:

| Forma de preencher | Serviço | Sem chave | Com a chave do Gemini |
|---|---|---|---|
| Código de barras (câmera ou digitado) | [Open Food Facts](https://world.openfoodfacts.org) | ✅ nome, produtor, tipo, álcool | ✅ + ficha do vinho (país, uva, corpo, acidez...) |
| QR code | lido no próprio navegador | ✅ funciona | ✅ igual |
| Foto do rótulo | [Google Gemini](https://ai.google.dev) | ⚠️ vinho de demonstração, com aviso na tela | ✅ leitura real + ficha do vinho |

O app funciona sem nenhuma chave. A chave do Gemini liga a leitura real do rótulo e a busca da ficha do vinho
(país, uva, elaboração, álcool, corpo e acidez) para os vinhos encontrados pela foto **ou** pelo código de barras.

---

## 1. Chave do Google Gemini (foto do rótulo)

O Gemini lê o texto da foto do rótulo e devolve nome, produtor, país, uva, safra, tipo e teor alcoólico.
Em seguida, com a **busca do Google** (*grounding*), ele procura a **ficha** daquele vinho na internet
(site do produtor, fichas técnicas, lojas, Vivino) para preencher o que o rótulo não traz, principalmente
corpo e acidez. A mesma chave serve para as duas etapas.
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

### Como funciona a busca da ficha do vinho

1. **Pesquisa** (com Google Search): o Gemini pesquisa o vinho e relata as características publicadas e as páginas de onde vieram.
2. **Extração** (sem internet): o relatório é convertido para o formato do dataset (ex.: país em código de 2 letras,
   corpo de 1 a 5, acidez de 1 a 3).
3. **Validação** (no back-end): só entram valores aceitos pelo modelo (ex.: corpo de 1 a 5, um dos 6 tipos de vinho).

Travas contra números inventados:
- **Sem fontes, sem dados:** se a busca não devolver nenhuma página, os valores são descartados.
- **O rótulo tem prioridade:** o que está escrito na garrafa nunca é sobrescrito pelo que veio da internet.
- **Transparência:** a tela lista quais campos vieram da ficha do vinho e mostra os links das fontes.

Nem toda página descreve corpo e acidez. O que não for encontrado continua vazio: os números são estimados pelo
`KNNImputer` do modelo, e país, uva ou elaboração vazios são ignorados. A busca pode variar de uma chamada para
outra. Para desligar a busca e ler só o rótulo, mude `BUSCAR_FICHA_TECNICA = False` em `back/constantes.py`.

### Antes de estimar, o Gemini é consultado

Ao clicar em **Comparar vinhos**, se um dos vinhos tem nome mas não tem corpo nem acidez (por exemplo, foi
digitado à mão), o app pesquisa a ficha dele (rota `POST /vinhos/ficha`) antes de o modelo estimar.
Cada nome é pesquisado uma vez só. O que a ficha não trouxer continua sendo estimado pelo `KNNImputer`.

Se o código de barras não estiver no Open Food Facts, o Gemini pesquisa o próprio código na internet para
identificar o vinho e buscar a ficha dele. Sem a chave, o app avisa que vai estimar e segue normalmente.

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

A leitura com busca faz **3 chamadas** ao Gemini por foto (rótulo, pesquisa e extração), então consome a cota mais
rápido. Os limites da camada gratuita, inclusive os de pesquisas com Google Search, mudam com o tempo. Confira os valores atuais em
https://ai.google.dev/gemini-api/docs/rate-limits.

### Cuidados de segurança

- **Nunca faça commit do `.env`.** Ele já está no `.gitignore`. No repositório vai só o `.env.example`, com a chave vazia.
- Não cole a chave no código, no notebook, no README nem em prints do vídeo de apresentação.
- Se a chave vazar (por exemplo, num commit), apague-a em https://aistudio.google.com/apikey e gere outra.
- Na camada gratuita, o Google pode usar o conteúdo enviado para melhorar seus produtos. Por isso o app não grava a foto,
  e o ideal é fotografar só o rótulo (sem pessoas ou ambiente ao fundo). Veja a seção de segurança em
  [DETALHES.md](DETALHES.md#8-desenvolvimento-de-software-seguro).

---

### Busca de vinhos (tela "Procurar vinhos")

Com a chave, a rota `GET /vinhos/busca` também pesquisa vinhos na internet (Gemini + busca do Google), além do
Open Food Facts. Sem a chave, a tela funciona só com o Open Food Facts e mostra um aviso. Cada busca nova gasta duas
chamadas do Gemini (pesquisa e extração); a mesma busca repetida em até 1 hora sai do cache, sem gastar cota.

## 2. Open Food Facts (código de barras): sem chave

> Com a chave do Gemini configurada, depois de achar o vinho no Open Food Facts o app também busca a ficha
> dele (seção 1), porque o Open Food Facts quase nunca traz uva, corpo e acidez. A busca usa o nome, o produtor e o
> próprio código de barras do vinho. Sem a chave, o código de barras traz só o que está no Open Food Facts.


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
