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

**Dataset:** [X-Wines](https://github.com/rogerioxavier/X-Wines) (de Azambuja, Morais e Filipe, 2023), versão Full:
**100.646 vinhos de 62 países** e **21 milhões de notas de 1 a 5** dadas por consumidores entre 2012 e 2021.
Cada vinho tem as características do rótulo e das fichas de venda: tipo, uvas, país, região, vinícola, teor alcoólico,
corpo, acidez e elaboração (varietal ou blend). Os arquivos são carregados pelo notebook direto da pasta pública dos
autores no Google Drive.

**Nota média por vinho:** as notas de cada vinho viram uma **nota média**. Só entram os vinhos com pelo menos
30 avaliações (média confiável) e com álcool entre 4% e 23%: sobram cerca de **69.500 vinhos**. O notebook treina
com uma **amostra de 20.000**, porque o SVM fica lento demais com todos (seção 4.5 do notebook).

**Problema de classificação (2 classes):** a nota média que o público dá ao vinho fica acima ou abaixo da média
dos vinhos (o corte é a média das notas médias, **3,82**)?

| Classe | Nome | Regra | Vinhos |
|---|---|---|---|
| 0 | abaixo | nota média < 3,82 | 51,1% |
| 1 | acima | nota média ≥ 3,82 | 48,9% |

A primeira versão usava 3 faixas (baixa, média e alta): a faixa do meio era estreita e o F1 macro ficava perto
de 0,51. Com 2 classes, chega a 0,71. Só entram vinhos com pelo menos 30 avaliações: um vinho com 2 notas 4 não é melhor
que um com 1.000 avaliações de média 4.

A métrica principal é o **F1 macro** (média simples do F1 das duas classes). O chute "sempre abaixo" acerta ~51%
e tem F1 macro de 0,34.

**Seleção de atributos:** o modelo usa só o que o app consegue obter do rótulo, do código de barras ou da busca na internet:

| Atributo | Valores | No pipeline |
|---|---|---|
| `tipo` | tinto, branco, rose, espumante, sobremesa, fortificado | categoria (one-hot) |
| `pais` | código do país (os 20 mais comuns; o resto vira `outros`) | categoria (one-hot) |
| `uva` | uva principal (as 30 mais comuns; o resto vira `outros`) | categoria (one-hot) |
| `regiao` | região de origem (as 50 mais comuns; o resto vira `outros`) | categoria (one-hot) |
| `elaboracao` | varietal (uma uva) ou blend (corte) | categoria (one-hot) |
| `alcool` | % vol. | número |
| `corpo` | 1 = muito leve ... 5 = muito encorpado | número (tem ordem) |
| `acidez` | 1 = baixa, 2 = média, 3 = alta | número (tem ordem) |

A vinícola (mais de 30 mil) fica de fora: tem valores demais para poucos exemplos de cada, e nos testes não ajudou
com vinícolas que o modelo não conhecia.

**Modelo do notebook** (holdout de 20%, validação cruzada 5-fold e GridSearchCV em 12 pipelines:
4 algoritmos × dados originais, padronizados e normalizados, como no material da aula):

| Modelo | F1 macro (validação cruzada) |
|---|---|
| **SVM** (padronizado, C=10) ✅ | **0,703** |
| KNN (dados originais, 21 vizinhos) | 0,702 |
| Árvore de Classificação (sem limite de profundidade, folhas com 10 vinhos) | 0,697 |
| Naive Bayes | 0,654 |

SVM escolhido pela regra definida antes de olhar o teste (**maior F1 macro na validação cruzada**). No teste: acurácia
0,715, precisão 0,715, recall 0,713 e F1 macro 0,714. O notebook traz uma lista de ideias para aprimorar o modelo
(seção 11); ao trocar o modelo, atualize esta tabela e os mínimos do PyTest.

O modelo exportado é um **pipeline** completo, salvo com `pickle` em `back/ml_model/modelo_vinho.pkl`:
`completar` (KNNImputer em álcool e corpo; categoria vazia vira "desconhecido") → `codificar` (one-hot) → escala → modelo.
O passo `completar` é o que permite classificar um vinho com dados faltando (veja a seção 2). A acidez vazia é
completada antes, no back-end, com a **média de acidez da uva** no treino (ou do tipo de vinho, sem uva conhecida):
cada uva tem uma tendência (Riesling quase sempre alta, Merlot mais média). As tabelas ficam nos metadados
(`acidez_por_uva` e `acidez_por_tipo`).

## 2. Como o app responde "vou gostar?"

O usuário informa **dois vinhos**:

1. **Vinho que eu aprecio**: a referência, um vinho que ele já provou e gostou (pode vir dos favoritos salvos).
2. **Vinho que quero experimentar**: o vinho que ele está pensando em comprar ou abrir.

O rótulo costuma trazer tipo, país, uva e álcool. Corpo e acidez quase sempre vêm da ficha do vinho na internet
(Vivino, lojas, site do produtor). A resposta tem três partes:

| Parte | Quem responde | Como |
|---|---|---|
| **Previsão do modelo** (dos dois vinhos) | modelo de ML treinado no notebook (nota média do público no X-Wines) | A acidez não informada recebe a média da uva (ou do tipo). Álcool e corpo não informados são completados pelo `KNNImputer` com a média dos 10 vinhos do treino mais parecidos. País, uva e elaboração não informados são ignorados (viram tudo 0 no one-hot). |
| **Nota do público** (quando existe) | busca na internet (Gemini + Google Search) | A nota média publicada para aquele vinho (ex.: Vivino 4,1/5), com o site. Aparece ao lado da previsão, **sem entrar no cálculo**: serve para o usuário comparar a previsão com a nota real. |
| **Semelhança entre os dois** | regra simples no back-end (não é ML treinado) | Compara os dois vinhos só nos campos informados nos dois. Números em desvios padrão de distância; tipo, país, uva e elaboração diferentes contam como 2 desvios (`DIFERENCA_CATEGORIA`). Semelhança = 1 / (1 + distância média), de 0 a 1. |

A previsão do modelo para o vinho a experimentar e a semelhança viram um veredito:

| Previsão para o vinho a experimentar | Semelhança ≥ 0,5 | Semelhança < 0,5 |
|---|---|---|
| Acima da média | 🍷😍 Você provavelmente vai gostar | 🍷🤔 Acima da média, mas diferente do que você aprecia: vale arriscar |
| Abaixo da média | 🍷🙂 Parecido com o que você aprecia, mas abaixo da média | 🍷🙅 Provavelmente não é para você |

A tela mostra uma tabela com os dois vinhos lado a lado (previsão do modelo, nota do público e as características).
Os números que o usuário não informou aparecem com o **valor estimado** (ex.: "~13,3% (estimado)",
"~Encorpado (estimado)"), para o usuário saber o quanto confiar no resultado.

País e uva são normalizados para os valores que o modelo conhece: "Shiraz" vira "Syrah/Shiraz", "Argentina" vira
"AR", e uma uva ou país que o modelo não conhece vira `outros`.

O modelo só classifica um vinho com **pelo menos uma característica além do tipo**. Só com o tipo, ele daria a mesma
resposta para qualquer tinto: a comparação responde 422 e a busca mostra o vinho como "sem classificação".

## 3. Estrutura do projeto

```
mvp2/
├── README.md                      # visão geral, andamento e como rodar
├── requirements.txt               # dependências do back-end e do notebook local
├── machine_leaning/
│   ├── notebooks/
│   │   └── prova_virtual_mvp2.ipynb   # notebook do modelo (roda sozinho no Colab; X-Wines por URL)
│   └── data/                      # dataset baixado para uso local (fora do git)
├── docs/
│   ├── DETALHES.md                # este arquivo
│   └── CHAVES_API.md              # como conseguir a chave do Gemini
├── back/
│   ├── app.py                     # rotas Flask
│   ├── modelo.py                  # carga do modelo, comparação e regras da recomendação
│   ├── busca_vinhos.py            # Open Food Facts (código e busca por texto) e Gemini (rótulo, ficha, busca)
│   ├── schemas.py                 # validação de entrada (Pydantic)
│   ├── constantes.py              # todas as constantes, em seções: modelo, regras, serviços, prompts e mensagens
│   ├── .env.example               # modelo do .env (chave do Gemini)
│   ├── pytest.ini
│   ├── ml_model/
│   │   ├── modelo_vinho.pkl       # pipeline exportado pelo notebook
│   │   └── metadados_modelo.json  # atributos, categorias conhecidas, cortes, métricas e desvios padrão
│   └── tests/
│       ├── golden_dataset.csv     # holdout de teste (dados nunca vistos no treino)
│       ├── conftest.py            # tabela de métricas no fim do pytest
│       └── test_modelo.py         # desempenho mínimo do modelo
└── front/
    ├── index.html                 # página única com as 4 telas: início, esse vinho é bom?, comparar e procurar (MDB)
    ├── css/estilo.css
    └── js/
        ├── elements.js            # elementos fixos do index.html (getElementById)
        ├── constantes.js          # endereço da API, campos, classes do modelo, telas e mensagens de espera
        ├── comum.js               # avisos, animação de espera, selos da previsão, favoritos
        ├── camera.js              # leitura de código/QR e foto do rótulo
        ├── comparar.js            # formulário do vinho (usado também pela avaliar.js), comparação e favoritos
        ├── avaliar.js             # tela "Esse vinho é bom?": o modelo prevê se um vinho fica acima ou abaixo da média (rota /predicao)
        ├── procurar.js            # busca, filtros, ordenação e atalhos (comparar, favoritar, comprar)
        └── app.js                 # troca de tela (#avaliar, #comparar, #procurar) e inicialização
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

Abra `machine_leaning/notebooks/prova_virtual_mvp2.ipynb` no Google Colab e use
**Ambiente de execução → Executar tudo** (cerca de 5 minutos). A primeira célula instala o scikit-learn 1.10.0, a
mesma versão do back-end. O dataset é carregado por URL, sem configuração (o arquivo de notas tem ~300 MB). No final,
ele baixa `modelo_vinho.pkl`, `metadados_modelo.json` (copiar para `back/ml_model/`) e `golden_dataset.csv` (copiar
para `back/tests/`).

## 5. Teste automatizado do modelo (PyTest)

```bash
source env/bin/activate
cd back
pytest -v
```

`tests/test_modelo.py` carrega o modelo de `ml_model/` e mede o desempenho no **golden dataset** (os 20% do holdout
que o modelo nunca viu). Se qualquer métrica ficar abaixo do mínimo, o teste falha e o modelo **não deve ser implantado**.

As métricas são em média macro (as duas classes pesam igual). Os mínimos ficam um pouco abaixo do resultado do
modelo, para tolerar a variação de um novo treino:

| Métrica (média macro) | Mínimo | Modelo (SVM padronizado, C = 10) |
|---|---|---|
| Acurácia | 0,69 | 0,715 (o chute "sempre abaixo" faz 0,514) |
| Precisão | 0,69 | 0,715 |
| Recall | 0,69 | 0,713 |
| F1 macro | 0,69 | 0,714 (métrica principal) |

No fim, o `pytest` mostra uma tabela com o valor de cada métrica ao lado do mínimo (feita em `tests/conftest.py`).

Também verifica se o modelo em `ml_model/` é o de acima/abaixo da média, se os tipos e elaborações do modelo são os que a API
aceita, se supera o chute da classe mais comum, se aceita entrada só com dados do rótulo (campos vazios) e com uva ou
país desconhecidos, e se os atributos do golden dataset batem com os do modelo.

**Para trocar o modelo:** gere os novos arquivos no notebook, copie para `back/ml_model/` e rode `pytest`.
Só substitua em produção se todos os testes passarem.

## 6. Rotas da API

| Método | Rota | O que faz |
|---|---|---|
| GET | `/modelo` | dataset, algoritmo, atributos, categorias conhecidas (países e uvas da tela), classes, cortes e métricas |
| POST | `/comparacao` | recebe `{apreciado, experimentar}` e devolve a previsão do modelo para os dois, a semelhança, o veredito e a tabela lado a lado |
| POST | `/predicao` | recebe `{vinho, favoritos}` e devolve a previsão (acima ou abaixo da média), confiança, afinidade e veredito |
| GET | `/vinhos/codigo/<codigo>` | busca o vinho pelo código de barras no Open Food Facts (ou na internet, via Gemini) e a ficha do vinho |
| GET | `/vinhos/busca?termo=` | procura vinhos por texto no Open Food Facts e na internet (Gemini) e classifica cada um com o modelo (acima/abaixo da média e confiança) |
| POST | `/vinhos/ficha` | pesquisa a ficha de um vinho digitado (país, uva, elaboração, álcool, corpo, acidez), antes de o modelo estimar |
| POST | `/vinhos/rotulo` | lê a foto do rótulo (campo `imagem`) e devolve nome, tipo, país, uva, álcool... |

Exemplo de `/comparacao` (usado pela tela):

```json
{
  "apreciado":    { "nome": "Meu Malbec preferido", "tipo": "tinto", "pais": "AR", "uva": "Malbec", "alcool": 13.5, "corpo": 4 },
  "experimentar": { "nome": "Espumante novo", "tipo": "espumante", "pais": "BR", "uva": "Chardonnay", "acidez": 3 }
}
```

Exemplo de `/predicao` (um vinho contra uma lista de favoritos):

```json
{
  "vinho": { "nome": "Tinto da casa", "tipo": "tinto", "alcool": 13.5 },
  "favoritos": [ { "tipo": "tinto", "uva": "Syrah", "alcool": 14.0, "corpo": 5 } ]
}
```

### Rotas da API

A entrada de cada rota é validada com Pydantic (`schemas.py`): o que vier fora das faixas recebe **422** com a
mensagem "Dados inválidos. Confira os campos (...)".

| Rota | Exemplo | Resposta esperada |
|---|---|---|
| `GET /modelo` | nada a preencher | 200 com algoritmo, categorias e métricas do modelo |
| `POST /comparacao` | `{"apreciado": {"tipo": "tinto", "alcool": 13.5, "corpo": 4}, "experimentar": {"tipo": "branco", "alcool": 11}}` | 200 com a previsão dos dois vinhos, semelhança e veredito |
| `POST /comparacao` | trocar `"corpo": 4` por `"corpo": 9` | 422: validação de entrada barra o valor fora da faixa |
| `POST /comparacao` | `{"apreciado": {"tipo": "tinto"}, ...}` | 422: só o tipo não basta para o modelo classificar |
| `GET /vinhos/busca` | `termo` = `malbec` | 200 com a lista de vinhos, a previsão de cada um e as fontes |
| `GET /vinhos/busca` | `termo` = `a` | 422: termo curto demais |
| `POST /vinhos/ficha` | `{"nome": "Esporão Reserva Branco 2022"}` (precisa da chave do Gemini) | 200 com as características encontradas e as fontes |
| `GET /vinhos/codigo/{codigo}` | `7804320559001` | 200 com o vinho do Open Food Facts |
| `GET /vinhos/codigo/{codigo}` | `abc` | 400: código inválido |
| `POST /vinhos/rotulo` | enviar a foto de um rótulo | 200 com os dados lidos (simulado sem a chave) |

## 7. Busca de dados do vinho (API externa)

Opções avaliadas: **WineAPI** (plano grátis de 100 req/dia, com reconhecimento de rótulo), **GrapeMinds**,
**Wine-Searcher API** (comercial, cara) e **Minha Adega Online**. Nenhuma delas traz as características no formato
que o modelo usa, e as que leem rótulo exigem cadastro e chave.

**Decisão para o MVP:**

| Entrada | Solução | Custo | Sem chave |
|---|---|---|---|
| Código de barras (EAN) | [Open Food Facts](https://world.openfoodfacts.org) (base pública de produtos, inclui vinhos com álcool e categoria: tinto, branco, rosé, espumante...) | grátis, sem cadastro | ✅ funciona |
| QR code | lido no navegador (`html5-qrcode`). Se for um código de produto, busca no Open Food Facts; se for um link (rótulo eletrônico), só mostra o link | grátis | ✅ funciona |
| Foto do rótulo | Google Gemini lê o rótulo e, com a busca do Google, procura a ficha do vinho para preencher país, uva, elaboração, corpo e acidez | camada grátis do AI Studio | ⚠️ modo simulado |

### Tela "Procurar vinhos"

A rota `GET /vinhos/busca` junta duas fontes, sem repetir vinhos (mesmo nome, produtor e safra, ignorando acentos e
maiúsculas; os campos que só uma das fontes tem são combinados):

1. **Open Food Facts**, pelo serviço de busca por texto (`search.openfoodfacts.org`, sem login), filtrando a categoria
   vinhos. Traz nome, marca, álcool e o tipo; a safra é lida do nome quando aparece. O país do Open Food Facts é onde
   o vinho é **vendido**, não onde foi feito, por isso não vai para o modelo.
2. **Internet**, com o Gemini + busca do Google: uma lista de vinhos reais com safra, país, uva, elaboração, álcool,
   corpo, acidez e nota do público. Se a busca não devolver páginas de fonte, a lista é descartada (pode ter sido inventada).

Cada vinho com tipo conhecido e pelo menos mais uma característica é classificado pelo modelo. Sem o tipo (vinho sem
álcool, culinário ou sem pista no nome), fica "sem classificação". A mesma busca fica 1 hora em cache na memória do
servidor, para não gastar a cota do Gemini. Filtros (qualidade, tipo, fonte, só com corpo ou acidez publicados) e
ordenação (previsão, nota do público, safra, nome, álcool, mais dados reais) rodam no navegador, sem nova busca.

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
- **Validação de entrada:** todos os campos passam por schemas Pydantic com limites e listas fechadas (ex.: tipo só
  entre os 6 conhecidos, corpo de 1 a 5, país com 2 letras, álcool até 25%). Valores absurdos retornam 422 e não
  chegam ao modelo. Uploads só aceitam JPG/PNG/WEBP até 5 MB (413 acima disso).
- **Dados vindos de IA e da internet:** as características da ficha do vinho só são aceitas se a busca devolver páginas
  de fonte (senão podem ter sido inventadas pelo modelo), passam pelos mesmos limites do schema antes de chegar ao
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
- **Dataset:** o X-Wines é público e já vem anonimizado pelos autores: as avaliações têm só um número de usuário,
  sem nome ou contato. O notebook nem lê essa coluna (só o vinho e a nota), e o modelo trabalha com a média de cada
  vinho, sem nenhuma informação de quem avaliou.

## 9. Limitações e próximos passos

- A nota é a média do **gosto do público** (consumidores), que não é igual ao gosto de cada pessoa. Por isso o app
  combina a previsão com a semelhança ao vinho que o usuário aprecia.
- Muitos vinhos diferentes têm as mesmas características e notas diferentes: a nota depende também da vinícola, da
  safra e do preço, que o modelo não vê. Isso limita o desempenho (F1 macro ≈ 0,71).
- Países e uvas fora dos mais comuns viram `outros`; vinhos de mesa brasileiros (ex.: uva Bordô) quase não aparecem
  no dataset.
- Sem nenhum número informado, o `KNNImputer` completa álcool e corpo com a média geral, sem olhar o tipo
  (um espumante pode aparecer como "~13,3%"). O notebook lista essa melhoria entre as ideias da seção 11.
- A semelhança é uma regra de distância, não um modelo treinado com o gosto do usuário. Com mais avaliações (gostei /
  não gostei), daria para treinar um classificador pessoal.

---

Projeto acadêmico · dados: de Azambuja, R.X.; Morais, A.J.; Filipe, V. *X-Wines: A Wine Dataset for Recommender
Systems and Machine Learning*. Big Data and Cognitive Computing, 7(1), 20, 2023. https://doi.org/10.3390/bdcc7010020
