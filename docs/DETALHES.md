# Detalhes técnicos do Prova Virtual

[← voltar ao README](../README.md)

## Sumário

1. [O problema e o dataset](#1-o-problema-e-o-dataset)
2. [Como o app responde "vou gostar?"](#2-como-o-app-responde-vou-gostar)
3. [Estrutura do projeto](#3-estrutura-do-projeto)
4. [Ambiente e versões](#4-ambiente-e-versões)
5. [Teste automatizado do modelo (PyTest)](#5-teste-automatizado-do-modelo-pytest)
6. [Rotas da API](#6-rotas-da-api)
7. [Busca de dados do vinho (API externa)](#7-busca-de-dados-do-vinho-api-externa)
8. [Desenvolvimento de software seguro](#8-desenvolvimento-de-software-seguro)
9. [Limitações e próximos passos](#9-limitações-e-próximos-passos)

## 1. O problema e o dataset

**Dataset:** [Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) (UCI Machine Learning Repository,
Cortez et al., 2009). São 6.497 vinhos verdes portugueses (1.599 tintos e 4.898 brancos), cada um com 11 medidas
físico-químicas (acidez, açúcar residual, cloretos, SO₂, densidade, pH, sulfatos, álcool...) e uma nota de qualidade
de 0 a 10 dada por especialistas.

**Duplicatas removidas:** 1.177 linhas são cópias exatas de outras (mesmas medidas, mesmo tipo e mesma nota). Elas foram
removidas antes do holdout, porque deixariam cerca de 27% do teste com uma cópia no treino (vazamento de dados) e
inflariam as métricas. Sobram **5.320 vinhos** (1.359 tintos e 3.961 brancos).

**Problema de classificação (3 faixas):** em que faixa de qualidade o vinho fica?

| Classe | Faixa | Regra | Vinhos (sem duplicatas) |
|---|---|---|---|
| 0 | baixa | nota ≤ 5 | 37,4% |
| 1 | média | nota = 6 | 43,7% |
| 2 | alta | nota ≥ 7 | 19,0% |

As faixas têm tamanhos diferentes, então a métrica principal é o **F1 macro** (média simples do F1 das três faixas,
para a faixa alta pesar o mesmo que as outras). O chute "sempre média" acerta ~44%.

> **Situação atual:** o notebook já está na versão de 3 faixas, mas o modelo em `back/ml_model/` ainda é o
> **binário** (alta ≥ 7 × comum ≤ 6), com os resultados abaixo. O back-end, o front e o PyTest funcionam com os dois:
> eles leem as classes em `metadados_modelo.json`. Depois de rodar o notebook, substitua os arquivos e atualize esta tabela.

**Resultado do modelo binário** (versão anterior do notebook) (holdout de 20%, validação cruzada 10-fold e GridSearchCV em 12 pipelines:
4 algoritmos × dados originais, padronizados e normalizados, como no material da aula).
A tabela mostra a melhor visão dos dados de cada algoritmo:

| Modelo | F1 (validação cruzada) | Acurácia (teste) | Precisão (teste) | Recall (teste) | F1 (teste) |
|---|---|---|---|---|---|
| **KNN** (padronizado, k=1, manhattan) ✅ | 0,519 | 0,812 | 0,505 | 0,515 | **0,510** |
| Naive Bayes (dados originais) | 0,496 | 0,773 | 0,432 | 0,609 | 0,505 |
| SVM (padronizado, C=100, gamma=0,1) | 0,467 | 0,836 | 0,599 | 0,421 | 0,494 |
| Árvore de Classificação (padronizado) | 0,429 | 0,792 | 0,453 | 0,455 | 0,454 |

Com as duplicatas, o KNN chegava a F1 de 0,687 no teste, mas esse número vinha das cópias. Sem elas, os quatro
algoritmos ficam próximos: as medidas físico-químicas explicam só parte da nota dada pelos especialistas.

O modelo exportado é um **pipeline** completo (`KNNImputer → StandardScaler → KNN`), salvo com `pickle` em
`back/ml_model/modelo_vinho.pkl`.

O `KNNImputer` na frente do pipeline é o diferencial do projeto: ele completa os dados de laboratório que o rótulo
não traz usando vinhos parecidos do treino (veja a seção 2).

## 2. Como o app responde "vou gostar?"

O usuário informa **dois vinhos**:

1. **Vinho que eu aprecio**: a referência, um vinho que ele já provou e gostou (pode vir dos favoritos salvos).
2. **Vinho que quero experimentar**: o vinho que ele está pensando em comprar ou abrir.

O dataset tem medidas de **laboratório**, mas um rótulo normalmente só informa o **tipo** e o **teor alcoólico**.
Para fechar essa lacuna de forma honesta, a resposta é dividida em duas partes:

| Parte | Quem responde | Como |
|---|---|---|
| **Qualidade prevista** (dos dois vinhos) | modelo de ML treinado no notebook | Campos não informados chegam vazios e o primeiro passo do pipeline (`KNNImputer`) completa com a média dos 10 vinhos do treino mais parecidos (mesmo tipo, álcool próximo). Quem tiver dados de laboratório pode preenchê-los na seção opcional. |
| **Semelhança entre os dois** | regra simples no back-end (não é ML treinado) | Compara os dois vinhos só nos campos informados nos dois, em desvios padrão de distância. Semelhança = 1 / (1 + distância média), de 0 a 1. |

A qualidade do vinho a experimentar e a semelhança viram um veredito:

| Qualidade prevista do vinho a experimentar | Semelhança ≥ 0,5 | Semelhança < 0,5 |
|---|---|---|
| Alta | 🍷😍 Você provavelmente vai gostar | 🍷🤔 Bem avaliado, mas diferente do que você aprecia: vale arriscar |
| Média (ou "comum" no modelo binário) | 🍷🙂 Parecido com o que você aprecia, mas qualidade média | 🍷🙅 Provavelmente não é para você |
| Baixa | 🍷🙅 Parecido, mas qualidade baixa: melhor evitar | 🍷🙅 Provavelmente não é para você |

A tela mostra uma tabela com os dois vinhos lado a lado (tipo, álcool, açúcar, qualidade prevista e os campos de
laboratório informados) e avisa quais campos foram estimados, para o usuário saber o quanto confiar no resultado.

## 3. Estrutura do projeto

```
mvp2/
├── README.md                      # visão geral, andamento e como rodar
├── requirements.txt               # dependências do back-end e do notebook local
├── docs/
│   ├── DETALHES.md                # este arquivo
│   ├── CHAVES_API.md              # como conseguir a chave do Gemini
│   └── PLANO.md                   # cronograma e critérios de avaliação
├── back/
│   ├── app.py                     # rotas Flask (flask-openapi3)
│   ├── modelo.py                  # carga do modelo, comparação e regras da recomendação
│   ├── busca_vinhos.py            # Open Food Facts (código e busca por texto) e Gemini (rótulo, ficha, busca)
│   ├── schemas.py                 # validação de entrada e saída (Pydantic)
│   ├── constantes.py              # caminhos, limites e mensagens
│   ├── .env.example               # modelo do .env (chave do Gemini)
│   ├── pytest.ini
│   ├── machine_learning/
│   │   ├── data/                  # arquivos originais da UCI (o notebook lê por URL)
│   │   └── notebooks/
│   │       └── prova_virtual_mvp2.ipynb   # notebook do modelo (roda sozinho no Colab)
│   ├── ml_model/
│   │   ├── modelo_vinho.pkl       # pipeline exportado pelo notebook
│   │   └── metadados_modelo.json  # atributos, métricas e desvios padrão
│   └── tests/
│       ├── golden_dataset.csv     # holdout de teste (dados nunca vistos no treino)
│       ├── test_modelo.py         # desempenho mínimo do modelo
│       └── test_api.py            # integração modelo + API
└── front/
    ├── index.html                 # tela inicial: Comparar ou Procurar
    ├── comparar.html              # comparação de dois vinhos (MDB)
    ├── procurar.html              # busca de vinhos com filtros e ordenação
    ├── css/estilo.css
    └── js/
        ├── comum.js               # endereço da API, avisos, selos de qualidade, favoritos
        ├── comparar.js            # formulários, comparação e favoritos
        ├── procurar.js            # busca, filtros, ordenação e atalhos (comparar, favoritar, comprar)
        └── camera.js              # leitura de código/QR e foto do rótulo
```

## 4. Ambiente e versões

### Versões mínimas

| Item | Versão mínima | Por quê |
|---|---|---|
| Python | **3.12** | exigido pelo `scikit-learn` 1.10 e pelo `numpy` 2.5 |
| scikit-learn | **1.10.0** (exata) | o `.pkl` precisa ser carregado com a mesma versão usada no Colab para gerá-lo |
| pandas | 3.1 | requer Python 3.11+ |
| numpy | 2.5 | requer Python 3.12+ |

Testado no WSL (Ubuntu) com Python 3.12.16, scikit-learn 1.10.0, pandas 3.1.2 e numpy 2.5.5.

### Python 3.12 no Ubuntu 22.04 (WSL)

O Ubuntu 22.04 vem com Python 3.10, que **não** instala o scikit-learn 1.10. Use o [uv](https://docs.astral.sh/uv/)
para baixar o Python 3.12 sem mexer no Python do sistema:

```bash
pip install --user uv          # ou siga a página de instalação do uv
uv python install 3.12
uv venv env --python 3.12 --seed
```

### Kernel do notebook no VS Code

O VS Code só lista os ambientes da pasta aberta. Abra a pasta `mvp2/` (**File → Open Folder**) para o `env` aparecer
em **Select Kernel**, ou escolha **Enter interpreter path** e informe `env/bin/python`.
Não escolha o Python 3.12 "puro" do uv (`.local/share/uv/python/...`): ele não tem as bibliotecas instaladas.

Se a célula de imports ficar rodando sem terminar, atualize a extensão **Jupyter** do VS Code. Versões antigas da
extensão não conversam bem com o `ipykernel` 7. Como alternativa, instale `pip install "ipykernel<7"` no `env`.

### Notebook no Colab

Abra `back/machine_learning/notebooks/prova_virtual_mvp2.ipynb` no Google Colab e use
**Ambiente de execução → Executar tudo**. O dataset é carregado por URL, sem configuração. No final, ele baixa
`modelo_vinho.pkl`, `metadados_modelo.json` (copiar para `back/ml_model/`) e `golden_dataset.csv` (copiar para
`back/tests/`).

## 5. Teste automatizado do modelo (PyTest)

```bash
source env/bin/activate
cd back
pytest -v
```

`tests/test_modelo.py` carrega o modelo de `ml_model/` e mede o desempenho no **golden dataset** (os 20% do holdout
que o modelo nunca viu). Se qualquer métrica ficar abaixo do mínimo, o teste falha e o modelo **não deve ser implantado**.

O teste descobre sozinho qual modelo está em `ml_model/` (pela chave `classes` dos metadados) e usa os mínimos certos.
Para o modelo de **3 faixas**, as métricas são em média macro e os mínimos (acurácia 0,50; precisão, recall e F1
0,45) são **provisórios**: depois de treinar, ajuste em `THRESHOLDS` um pouco abaixo do resultado do notebook.

Modelo binário atual:

| Métrica (classe "alta qualidade") | Mínimo | Modelo atual | Por quê |
|---|---|---|---|
| Acurácia | 0,80 | 0,812 | piso geral; o teste "supera o chute" exige ainda ser melhor que "sempre comum" (0,810) |
| Precisão | 0,45 | 0,505 | de cada 100 vinhos recomendados, ao menos 45 devem ser bons |
| Recall | 0,45 | 0,515 | o app deve encontrar ao menos 45% dos vinhos bons |
| F1 | 0,48 | 0,510 | métrica principal, equilibra precisão e recall |

Também verifica se o modelo supera o chute da classe mais comum, se aceita entrada só com dados do rótulo (campos vazios)
e se os atributos do golden dataset batem com os do modelo. `tests/test_api.py` testa as rotas `/comparacao` e `/predicao` com o modelo embarcado e as buscas com respostas
falsas (sem internet): código de barras, ficha técnica, busca por texto, cache e validação do link de compra.

**Para trocar o modelo:** gere os novos arquivos no notebook, copie para `back/ml_model/` e rode `pytest`.
Só substitua em produção se todos os testes passarem.

## 6. Rotas da API

| Método | Rota | O que faz |
|---|---|---|
| GET | `/modelo` | algoritmo, classes, atributos e métricas do modelo embarcado |
| POST | `/comparacao` | recebe `{apreciado, experimentar}` e devolve a qualidade prevista dos dois, a semelhança, o veredito e a tabela lado a lado |
| POST | `/predicao` | recebe `{vinho, favoritos}` e devolve qualidade prevista, confiança, afinidade e veredito |
| GET | `/vinhos/codigo/<codigo>` | busca o vinho pelo código de barras no Open Food Facts (ou na internet, via Gemini) e a ficha técnica |
| GET | `/vinhos/busca?termo=` | procura vinhos por texto no Open Food Facts e na internet (Gemini) e classifica cada um com o modelo (faixa e confiança) |
| POST | `/vinhos/ficha` | pesquisa a ficha técnica (dados de laboratório) de um vinho digitado, antes de o modelo estimar |
| POST | `/vinhos/rotulo` | lê a foto do rótulo (campo `imagem`) e devolve nome, tipo, álcool... |

Exemplo de `/comparacao` (usado pela tela):

```json
{
  "apreciado":    { "nome": "Meu tinto preferido", "tipo": 1, "alcool": 13.5 },
  "experimentar": { "nome": "Branco novo", "tipo": 0, "alcool": 11.0, "acucar_residual": 4.0 }
}
```

Exemplo de `/predicao` (um vinho contra uma lista de favoritos):

```json
{
  "vinho": { "nome": "Tinto da casa", "tipo": 1, "alcool": 13.5 },
  "favoritos": [ { "tipo": 1, "alcool": 13.0, "acucar_residual": 2.0 } ]
}
```

### Testando as APIs pelo Swagger

A documentação interativa usa o Swagger UI (pacote `flask-openapi3[swagger]`, já no `requirements.txt`).

1. Rode o back-end (`cd back && python app.py`).
2. Abra `http://127.0.0.1:5000` no navegador: ele redireciona para `http://127.0.0.1:5000/openapi/swagger`.
3. Clique em uma rota (ex.: `POST /comparacao`), depois em **Try it out**. O corpo já vem com um exemplo válido.
4. Edite o exemplo se quiser e clique em **Execute**. O Swagger mostra o `curl` equivalente, o código HTTP e o JSON
   de resposta.

Testes sugeridos para a apresentação:

| Rota | O que testar | Resposta esperada |
|---|---|---|
| `GET /modelo` | nada a preencher | 200 com algoritmo e métricas do modelo |
| `POST /comparacao` | exemplo pronto | 200 com qualidade dos dois vinhos, semelhança e veredito |
| `POST /comparacao` | trocar `"ph": 3.5` por `"ph": 35` | 422: validação de entrada barra o valor fora da faixa |
| `GET /vinhos/busca` | `termo` = `malbec` | 200 com a lista de vinhos, a faixa de cada um e as fontes |
| `GET /vinhos/busca` | `termo` = `a` | 422: termo curto demais |
| `POST /vinhos/ficha` | exemplo pronto (precisa da chave do Gemini) | 200 com os dados de laboratório e as fontes |
| `GET /vinhos/codigo/{codigo}` | `7804320559001` | 200 com o vinho do Open Food Facts |
| `GET /vinhos/codigo/{codigo}` | `abc` | 400: código inválido |
| `POST /vinhos/rotulo` | enviar a foto de um rótulo | 200 com os dados lidos (simulado sem a chave) |

> Se `/openapi/swagger` der erro 404, o pacote da tela não está instalado: rode `pip install -r requirements.txt`.

## 7. Busca de dados do vinho (API externa)

Opções avaliadas: **WineAPI** (plano grátis de 100 req/dia, com reconhecimento de rótulo), **GrapeMinds**,
**Wine-Searcher API** (comercial, cara) e **Minha Adega Online**. Nenhuma delas traz as medidas de laboratório do
dataset, e as que leem rótulo exigem cadastro e chave.

**Decisão para o MVP:**

| Entrada | Solução | Custo | Sem chave |
|---|---|---|---|
| Código de barras (EAN) | [Open Food Facts](https://world.openfoodfacts.org) (base pública de produtos, inclui vinhos com álcool, açúcar e categoria tinto/branco) | grátis, sem cadastro | ✅ funciona |
| QR code | lido no navegador (`html5-qrcode`). Se for um código de produto, busca no Open Food Facts; se for um link (rótulo eletrônico), só mostra o link | grátis | ✅ funciona |
| Foto do rótulo | Google Gemini lê o texto do rótulo e, com a busca do Google, procura a ficha técnica do vinho para preencher os dados de laboratório | camada grátis do AI Studio | ⚠️ modo simulado |

### Tela "Procurar vinhos"

A rota `GET /vinhos/busca` junta duas fontes, sem repetir vinhos (mesmo nome, produtor e safra, ignorando acentos e
maiúsculas; os campos que só uma das fontes tem são combinados):

1. **Open Food Facts**, pelo serviço de busca por texto (`search.openfoodfacts.org`, sem login), filtrando a categoria
   vinhos. Traz nome, marca, país, álcool, açúcar e tinto/branco; a safra é lida do nome quando aparece.
2. **Internet**, com o Gemini + busca do Google: uma lista de vinhos reais com safra, álcool e os dados de laboratório
   publicados. Se a busca não devolver páginas de fonte, a lista é descartada (pode ter sido inventada).

Cada vinho com tipo conhecido é classificado pelo modelo (faixa e confiança). Sem o tipo, fica "sem classificação",
porque o dataset só tem tintos e brancos. A mesma busca fica 1 hora em cache na memória do servidor, para não gastar a
cota do Gemini. Filtros (qualidade, tipo, fonte, só com dados de laboratório) e ordenação (qualidade, safra, nome,
álcool, mais dados reais) rodam no navegador, sem nova busca.

**Atalho "Comprar":** abre a página do vinho no produtor ou numa loja, quando a busca encontrou uma. O link só é aceito
se for `https` e de um site que a busca do Google realmente consultou (ou o site do produtor entre as páginas
consultadas). Caso contrário, o atalho abre uma pesquisa do Google com nome, safra e produtor do vinho.

O código de busca fica isolado em `busca_vinhos.py`, então trocar por WineAPI no futuro é só mudar esse arquivo.

Passo a passo para conseguir a chave do Gemini: [CHAVES_API.md](CHAVES_API.md).

## 8. Desenvolvimento de software seguro

Como as boas práticas da disciplina se aplicam ao Prova Virtual:

- **Minimização e anonimização de dados:** o servidor não tem cadastro nem banco de dados. Os vinhos que o usuário aprecia (que revelam
  hábitos de consumo de álcool, um dado sensível) ficam só no `localStorage` do navegador, como favoritos. Os dois vinhos
  comparados vão apenas no corpo da requisição, sem nome, e-mail ou identificador, e não são gravados no servidor. O log grava apenas o veredito e a semelhança, nunca os dados enviados.
  Numa versão com contas, o histórico deveria ser **pseudonimizado** (ID aleatório no lugar do e-mail), com os dados de
  consumo separados dos dados pessoais e agregados (*k-anonimato*) em qualquer análise.
- **Fotos de rótulo:** a imagem é processada em memória e descartada, sem gravar em disco. Uma foto pode conter rostos,
  ambientes ou metadados EXIF com localização; numa versão de produção, o EXIF deveria ser removido antes do envio ao Gemini
  e o usuário avisado de que a foto vai para um serviço externo (LGPD: transparência e finalidade).
- **Validação de entrada:** todos os campos passam por schemas Pydantic com limites físicos (ex.: pH entre 2 e 5, álcool
  até 25%). Valores absurdos retornam 422 e não chegam ao modelo. Uploads só aceitam JPG/PNG/WEBP até 5 MB (413 acima disso).
- **Dados vindos de IA e da internet:** os valores da ficha técnica só são aceitos se a busca devolver páginas de
  fonte (senão podem ter sido inventados pelo modelo), passam pelos mesmos limites físicos do schema antes de chegar ao
  modelo, não sobrescrevem o que está no rótulo e aparecem marcados na tela com os links das fontes.
  Títulos e links das fontes são montados com `textContent` e só com `https://`, sem risco de XSS.
- **Link de compra:** só é mostrado se for `https` e de um domínio que a busca do Google consultou, e a tela ainda recusa
  endereços com aspas, espaços ou `<>` antes de colocá-lo no `href` (abre em nova aba com `noopener`).
- **Busca por texto:** o termo digitado não vai para o log (só a quantidade de vinhos encontrados).
- **Sem SSRF:** o QR code pode conter qualquer URL. O back-end **não** acessa links lidos do QR; apenas mostra ao usuário.
  As chamadas externas vão só para endereços fixos (Open Food Facts e Gemini), com *timeout*.
- **XSS:** textos vindos de fora (nome do vinho do rótulo/API) são escapados antes de entrar no HTML.
- **Segredos:** a chave do Gemini fica no `.env` (fora do Git, com `.env.example` no repositório).
- **Integridade do modelo:** `pickle` executa código ao carregar, então o back-end só carrega o arquivo de `ml_model/`,
  versionado no repositório, nunca um modelo enviado por usuário. O PyTest funciona como "portão" para impedir a
  implantação de um modelo pior.
- **Dataset:** o Wine Quality é público e não tem dados pessoais (só medidas químicas), então não precisa de anonimização.

## 9. Limitações e próximos passos

- O dataset tem só vinhos verdes portugueses; vinhos de outras regiões podem ter outro perfil.
- Com apenas tipo e álcool, a previsão é aproximada (o app avisa quais campos foram estimados).
- A semelhança é uma regra de distância, não um modelo treinado com o gosto do usuário. Com mais avaliações (gostei / não gostei),
  daria para treinar um classificador pessoal.
- Sem as duplicatas, o desempenho é modesto (F1 ≈ 0,51 no binário): a nota de especialistas depende de fatores que as 11 medidas não capturam.
- O modelo binário atual é um KNN com k=1: a "confiança" mostrada é sempre 100%, porque ele olha um único vizinho.
- Na busca, vinhos sem dados de laboratório são classificados quase só pelo álcool e pelo tipo (o resto é estimado).

---

Projeto acadêmico · dados: Cortez, P. et al. *Modeling wine preferences by data mining from physicochemical properties*.
Decision Support Systems, 2009.
