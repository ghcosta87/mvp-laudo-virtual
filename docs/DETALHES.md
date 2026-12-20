# Detalhes técnicos do Laudo Virtual

[← voltar ao README](../README.md)

## Sumário

1. [O problema e o dataset](#1-o-problema-e-o-dataset)
2. [Como o app responde](#2-como-o-app-responde)
3. [Estrutura do projeto](#3-estrutura-do-projeto)
4. [Ambiente e versões](#4-ambiente-e-versões)
5. [Teste automatizado do modelo (PyTest)](#5-teste-automatizado-do-modelo-pytest)
6. [Rotas da API](#6-rotas-da-api)
7. [Desenvolvimento de software seguro](#7-desenvolvimento-de-software-seguro)
8. [Limitações e próximos passos](#8-limitações-e-próximos-passos)

## 1. O problema e o dataset

Antes de engarrafar e lançar um lote, a vinícola manda amostras para o laboratório, que mede as características
físico-químicas do vinho. O Laudo Virtual usa essas medidas para prever se o vinho tende a ser **bem recebido** pelos
provadores.

**Dataset:** [Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) (UCI, Cortez et al., 2009),
6.497 vinhos verdes portugueses (1.599 tintos e 4.898 brancos), carregado por URL no notebook. Cada vinho tem 11
medidas de laboratório e a nota de especialistas em provas cegas (de 0 a 10; na prática, de 3 a 9).

**Duplicatas:** 1.177 linhas são cópias exatas de outras (mesmas medidas, tipo e nota). Elas foram removidas antes de
separar treino e teste, para que nenhuma cópia caia nos dois conjuntos e infle o resultado. Sobram **5.320 vinhos**
(1.359 tintos e 3.961 brancos).

**Problema de classificação (2 classes):**

| Classe | Nome | Regra | Vinhos |
|---|---|---|---|
| 0 | nao | nota < 6 | 37,4% |
| 1 | sim | nota ≥ 6 (bem recebido) | 62,6% |

A média das notas é 5,8: "bem recebido" é ficar acima da média. O corte em nota ≥ 7 também foi testado, mas deixa só
19% dos vinhos na classe positiva e os modelos erravam mais os vinhos bons.

**Atributos:** todas as 11 medidas + o tipo, todas obrigatórias.

| Atributo | Unidade | Faixa no treino |
|---|---|---|
| `acidez_fixa` | g/L (ácido tartárico) | 3,8 a 15,6 |
| `acidez_volatil` | g/L (ácido acético) | 0,08 a 1,58 |
| `acido_citrico` | g/L | 0 a 1,66 |
| `acucar_residual` | g/L | 0,6 a 65,8 |
| `cloretos` | g/L (cloreto de sódio) | 0,009 a 0,611 |
| `so2_livre` | mg/L | 1 a 289 |
| `so2_total` | mg/L | 6 a 440 |
| `densidade` | g/cm³ | 0,98711 a 1,03898 |
| `ph` | — | 2,72 a 4,01 |
| `sulfatos` | g/L (sulfato de potássio) | 0,22 a 2 |
| `alcool` | % vol. | 8 a 14,2 |
| `tipo` | 1 = tinto, 0 = branco | — |

**O que mais pesa na nota (notebook, seção 3.2):** a correlação de Pearson mede, de -1 a +1, se uma medida sobe junto
com a nota (+), no sentido contrário (-) ou sem relação (perto de 0). O álcool é a medida mais ligada à nota (+0,44):
com até 9,5% de álcool, 41% dos vinhos são bem recebidos; acima de 12,5%, 94%. Depois vêm a densidade (-0,31, que cai
quando o álcool sobe), a acidez volátil (-0,27, o "gosto de vinagre") e os cloretos (-0,20, o sal). As outras medidas
ficam perto de zero sozinhas, mas o modelo usa as 12 juntas e pode achar combinações que a correlação, uma medida por
vez e só em linha reta, não mostra. Correlação também não é causa: somar álcool a um vinho não garante nota melhor.

**Modelo do notebook** (holdout de 20%, validação cruzada estratificada com 10 partições e GridSearchCV em 12
pipelines: 4 algoritmos × dados originais, padronizados e normalizados, como no material da aula). A métrica principal
é o **F1 macro** (média simples do F1 das duas classes):

| Modelo (melhor visão dos dados) | F1 macro (validação cruzada) |
|---|---|
| **SVM** (padronizado, C = 1, gamma = 0,1) ✅ | **0,746** |
| KNN (padronizado, 21 vizinhos, manhattan, peso pela distância) | 0,742 |
| Árvore de Classificação (profundidade 4) | 0,718 |
| Naive Bayes | 0,672 |

A escala faz muita diferença nos algoritmos de distância: sem escala, o SVM cai para 0,42 e o KNN para 0,60, porque o
SO₂ total (até 440) domina a densidade (perto de 1). Na Árvore e no Naive Bayes, a escala quase não muda nada. No teste, o SVM teve **acurácia 0,751, precisão 0,735, recall 0,723 e F1 macro 0,728**.
O chute "sempre bem recebido" acerta 62,6%, com F1 macro de 0,385.

Na matriz de confusão do teste (1.064 vinhos), o modelo acertou 799: reconhece 83% dos vinhos bem recebidos, mas só
61% dos demais. Quase todos os erros (241 de 265) são vinhos com nota 5 ou 6, a fronteira entre as classes.

O modelo exportado é o **pipeline** completo (`StandardScaler` → `SVC`), salvo com `pickle` em
`back/ml_model/modelo_vinho.pkl`. Os metadados (`metadados_modelo.json`) guardam atributos, classes, nota de corte,
métricas e a faixa (mínimo e máximo) de cada medida no treino.

## 2. Como o app responde

1. O enólogo informa o tipo e as 11 medidas, digitando ou usando a barra e as setas de cada linha. A barra vai do
   menor ao maior valor dos vinhos do treino; o álcool é a exceção e vai de 5% a 22%, dos vinhos
   leves até os fortificados, como o Porto.
   Ao passar o mouse sobre uma linha, aparece a faixa do treino.
2. O álcool e a acidez volátil, as medidas que mais pesam na nota, ficam em negrito. Ao passar o mouse, abrem uma
   explicação da medida e de por que ela faz tanta diferença.
3. A tela cabe em um monitor de notebook sem rolagem. No celular, a barra de cada medida desce para uma segunda linha.
4. Com as 11 medidas preenchidas, a tela chama `/predicao` a cada mudança (com um atraso de 0,25 s, para não chamar a
   API a cada movimento da barra). Respostas antigas que chegam depois de uma mais nova são ignoradas.
5. O laudo mostra a previsão (bem recebido ou não), a hora em que foi emitido e os avisos de medidas fora da faixa do
   treino. Quando a previsão muda de classe, o veredito pisca. Erros de validação (como SO₂ livre maior que o total)
   aparecem no próprio laudo e somem quando o valor é corrigido.

## 3. Estrutura do projeto

```
mvp2/
├── machine_leaning/notebooks/
│   └── laudo_virtual_mvp2.ipynb   # notebook (Colab): carga, modelagem, avaliação e exportação
├── back/
│   ├── app.py                     # rotas Flask, validação e log
│   ├── modelo.py                  # carga do modelo, previsão e avisos de faixa
│   ├── schemas.py                 # schemas Pydantic (limites de cada medida)
│   ├── constantes.py              # caminhos, limite de tamanho da requisição e mensagens
│   ├── ml_model/                  # modelo_vinho.pkl e metadados_modelo.json (exportados pelo notebook)
│   └── tests/                     # test_modelo.py, conftest.py e golden_dataset.csv
├── front/
│   ├── index.html                 # página única
│   ├── css/estilo.css
│   └── js/
│       ├── elements.js            # elementos do HTML
│       ├── constantes.js          # medidas, explicações em destaque, exemplos e textos
│       ├── comum.js               # API, toast, formatação e rodapé do modelo
│       ├── analise.js             # barras, setas, explicações e previsão automática
│       └── app.js                 # início da página
├── docs/DETALHES.md
└── requirements.txt
```

## 4. Ambiente e versões

### Versões mínimas

| Item | Versão mínima | Por quê |
|---|---|---|
| Python | **3.12** | exigido pelo `scikit-learn` 1.10 e pelo `numpy` 2.5 |
| scikit-learn | **1.10.0** (exata) | o `.pkl` precisa ser carregado com a mesma versão usada para gerá-lo |
| pandas | 3.1 | requer Python 3.11+ |
| numpy | 2.5 | requer Python 3.12+ |

### Python 3.12 no Ubuntu 22.04 (WSL)

O Ubuntu 22.04 vem com Python 3.10, que **não** instala o scikit-learn 1.10. Use o [uv](https://docs.astral.sh/uv/)
para baixar o Python 3.12 sem mexer no Python do sistema:

```bash
pip install --user uv
uv python install 3.12
uv venv env --python 3.12 --seed
```

### Kernel do notebook no VS Code

Abra a pasta `mvp2/` (**File → Open Folder**) para o `env` aparecer em **Select Kernel**, ou escolha
**Enter interpreter path** e informe `env/bin/python`.

### Notebook no Colab

Abra o notebook no Google Colab e use **Ambiente de execução → Executar tudo** (menos de 1 minuto). A primeira célula
instala o scikit-learn 1.10.0, a mesma versão do back-end. O dataset é carregado por URL. No final, ele baixa
`modelo_vinho.pkl` e `metadados_modelo.json` (copiar para `back/ml_model/`) e `golden_dataset.csv` (copiar para
`back/tests/`). Rodando na máquina do projeto, os arquivos já são salvos direto nessas pastas.

## 5. Teste automatizado do modelo (PyTest)

```bash
source env/bin/activate
cd back
pytest -v -s
```

O teste também roda a partir da raiz do projeto ou executando o arquivo direto (`python back/tests/test_modelo.py`).

`tests/test_modelo.py` carrega o modelo de `ml_model/` e mede o desempenho no **golden dataset** (os 20% do holdout
que o modelo nunca viu). Se qualquer métrica ficar abaixo do mínimo, o teste falha e o modelo **não deve ser implantado**.

| Métrica (média macro) | Mínimo | Modelo (SVM padronizado) |
|---|---|---|
| Acurácia | 0,73 | 0,751 (o chute "sempre bem recebido" faz 0,626) |
| Precisão | 0,71 | 0,735 |
| Recall | 0,70 | 0,723 |
| F1 macro | 0,70 | 0,728 (métrica principal) |

No fim, o `pytest` mostra uma tabela com o valor de cada métrica ao lado do mínimo (feita em `tests/conftest.py`).

O teste também verifica se o modelo é o de bem recebido/não, se a API monta a entrada nas colunas e na ordem do treino, se o
modelo supera o chute, se uma amostra sem alguma medida ou com SO₂ livre maior que o total é recusada, se uma medida
fora da faixa do treino gera aviso, e se o álcool acima de 17% (vinho fortificado) gera o aviso próprio.

**Para trocar o modelo:** gere os novos arquivos no notebook e rode `pytest`. Só substitua em produção se todos os
testes passarem.

## 6. Rotas da API

| Método | Rota | O que faz |
|---|---|---|
| GET | `/modelo` | algoritmo, atributos, classes, nota de corte, faixa de cada medida no treino e métricas do teste |
| POST | `/predicao` | recebe uma amostra e devolve a classe, a descrição e os avisos de faixa |

Exemplos para testar:

| Rota | Entrada | Resultado esperado |
|---|---|---|
| `POST /predicao` | `{"tipo": "tinto", "acidez_fixa": 7.6, "acidez_volatil": 0.31, "acido_citrico": 0.34, "acucar_residual": 2.5, "cloretos": 0.082, "so2_livre": 26, "so2_total": 35, "densidade": 0.99356, "ph": 3.22, "sulfatos": 0.59, "alcool": 12.5}` | 200, classe `sim` |
| `POST /predicao` | a mesma amostra sem `ph` | 422: `Dados inválidos. Confira os campos (ph)` |
| `POST /predicao` | `"so2_livre": 50` | 422: SO₂ livre maior que o total |
| `POST /predicao` | `"alcool": 15.5` | 200 com aviso de álcool fora da faixa do treino |

## 7. Desenvolvimento de software seguro

- **Validação de entrada:** todas as medidas passam por schemas Pydantic com limites físicos (ex.: pH de 2,5 a 4,5,
  álcool de 5% a 22%, o teor máximo do vinho do Porto) e uma regra entre campos (SO₂ livre não pode passar do total).
  Valores fora disso recebem 422 e não chegam ao modelo. Cada requisição aceita no máximo 16 KB (413 acima disso).
- **Valores plausíveis, mas fora do treino:** são aceitos, mas a resposta avisa que a previsão é menos confiável, em
  vez de esconder a extrapolação. Álcool acima de 17% recebe um aviso a mais: é teor de vinho fortificado, uma
  categoria que o modelo não conheceu.
- **Minimização de dados:** o servidor não tem cadastro nem banco de dados. As análises vão só no corpo da requisição e
  não são gravadas. O log grava apenas a classe prevista e a quantidade de avisos, nunca as medidas. A identificação
  da amostra fica só na tela e nem é enviada à API.
- **Textos na tela:** o que vem da API ou é digitado pelo usuário (como a identificação da amostra) é escapado
  antes de entrar no HTML (sem XSS).
- **Sem segredos:** o app não usa chaves de API nem serviços externos.
- **Integridade do modelo:** `pickle` executa código ao carregar, então o back-end só carrega o arquivo de `ml_model/`,
  versionado no repositório, nunca um modelo enviado por usuário. O PyTest funciona como "portão" para impedir a
  implantação de um modelo pior.
- **Dataset:** o Wine Quality é público e não tem dados pessoais (só medidas de laboratório e notas de especialistas
  anônimos).

## 8. Limitações e próximos passos

- A nota vem de especialistas em provas cegas, que podem não refletir o consumidor comum.
- O app aceita vinhos tintos e brancos de 5% a 22% de álcool, mas o modelo aprendeu com **vinhos verdes
  portugueses**, que têm de 8% a 14,2% de álcool. Ele ainda prevê fora disso, e o laudo avisa que a medida está fora
  da faixa do treino. Até cerca de 17%, a previsão segue a tendência aprendida (mais álcool, mais chance de ser bem
  recebido). A relação, porém, não cresce para sempre: as leveduras comuns param de fermentar perto de 15%, e álcool
  demais deixa o vinho de mesa "quente" e desequilibrado. Acima de 17%, o teor vem de aguardente adicionada (vinhos
  fortificados, como o Porto, de 19% a 22%), e a previsão não vale: com 20%, o modelo já inverte a resposta, sem
  nunca ter visto um vinho assim. Para avaliar
  bem vinhos de outras regiões, o próximo passo é treinar com análises de laboratório desses vinhos (o X-Wines, por
  exemplo, tem o teor alcoólico, mas não as outras medidas).
- O SVM exportado não calcula probabilidade, então o laudo não mostra um grau de confiança. Uma próxima versão pode
  usar `SVC(probability=True)` ou um modelo que calcule probabilidades.
- Ideias de melhoria: grades maiores no GridSearch, Random Forest e Gradient Boosting, um modelo por tipo e
  três classes (ruim, médio, excelente).

---

Projeto acadêmico · dados: P. Cortez, A. Cerdeira, F. Almeida, T. Matos e J. Reis. *Modeling wine preferences by data
mining from physicochemical properties*. Decision Support Systems, 47(4):547-553, 2009.
https://archive.ics.uci.edu/dataset/186/wine+quality
