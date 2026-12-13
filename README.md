# Prova Virtual 🍷

**MVP 2 · Pós-graduação em Engenharia de Software · PUC-Rio**

Aplicação que diz se você provavelmente vai gostar de um vinho **antes de abrir a garrafa**.
Você digita os dados, fotografa o rótulo ou lê o código de barras / QR code da garrafa. O app preenche o que
encontrar, um modelo de *machine learning* prevê se o vinho é de **alta qualidade** e o resultado é comparado com
os vinhos que **você marcou que gostou**.

- 📓 Notebook (Colab): [colab/prova_virtual_mvp2.ipynb](colab/prova_virtual_mvp2.ipynb) · _link do Colab: adicionar_
- 🎬 Vídeo de apresentação (até 3 min): _link: adicionar_

---

## Sumário

1. [O problema e o dataset](#1-o-problema-e-o-dataset)
2. [Como o app responde "vou gostar?"](#2-como-o-app-responde-vou-gostar)
3. [Estrutura do projeto](#3-estrutura-do-projeto)
4. [Como executar](#4-como-executar)
5. [Teste automatizado do modelo (PyTest)](#5-teste-automatizado-do-modelo-pytest)
6. [Rotas da API](#6-rotas-da-api)
7. [Busca de dados do vinho (API externa)](#7-busca-de-dados-do-vinho-api-externa)
8. [Desenvolvimento de software seguro](#8-desenvolvimento-de-software-seguro)
9. [Limitações e próximos passos](#9-limitações-e-próximos-passos)
10. [Plano de execução e critérios de avaliação](#10-plano-de-execução-e-critérios-de-avaliação)

---

## 1. O problema e o dataset

**Dataset:** [Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) (UCI Machine Learning Repository,
Cortez et al., 2009). São 6.497 vinhos verdes portugueses (1.599 tintos e 4.898 brancos), cada um com 11 medidas
físico-químicas (acidez, açúcar residual, cloretos, SO₂, densidade, pH, sulfatos, álcool...) e uma nota de qualidade
de 0 a 10 dada por especialistas.

**Problema de classificação:** o vinho é de **alta qualidade** (nota ≥ 7) ou **comum** (nota ≤ 6)?
Apenas ~20% dos vinhos são de alta qualidade, então as classes são desbalanceadas e a métrica principal é o **F1-score**
(a acurácia sozinha engana: chutar "comum" sempre já acerta 80%).

**Resultado do notebook** (holdout de 20%, validação cruzada 10-fold, GridSearchCV nos 4 algoritmos):

| Modelo | F1 (validação cruzada) | Acurácia (teste) | Precisão (teste) | Recall (teste) | F1 (teste) |
|---|---|---|---|---|---|
| **KNN** (padronizado, k=7, manhattan) ✅ | 0,648 | 0,884 | 0,731 | 0,648 | **0,687** |
| SVM (padronizado, balanced) | 0,629 | 0,852 | 0,605 | 0,723 | 0,658 |
| Árvore de Classificação (balanced) | 0,582 | 0,838 | 0,592 | 0,578 | 0,585 |
| Naive Bayes | 0,491 | 0,742 | 0,397 | 0,594 | 0,476 |

O modelo exportado é um **pipeline** completo (`KNNImputer → StandardScaler → KNN`), salvo com `pickle` em
`back/ml_model/modelo_vinho.pkl`.

## 2. Como o app responde "vou gostar?"

O dataset tem medidas de **laboratório**, mas um rótulo normalmente só informa o **tipo** e o **teor alcoólico**.
Para fechar essa lacuna de forma honesta, a resposta é dividida em duas partes:

| Parte | Quem responde | Como |
|---|---|---|
| **Qualidade prevista** | modelo de ML treinado no notebook | Campos não informados chegam vazios e o primeiro passo do pipeline (`KNNImputer`) completa com a média dos 10 vinhos do treino mais parecidos (mesmo tipo, álcool próximo). Quem tiver dados de laboratório pode preenchê-los na seção opcional. |
| **Afinidade com o seu gosto** | regra simples no back-end (não é ML treinado) | Compara o vinho com cada favorito do usuário, só nos campos informados nos dois, em desvios padrão de distância. Afinidade = 1 / (1 + distância média), de 0 a 1. |

As duas partes viram um veredito:

| Qualidade prevista | Afinidade ≥ 0,5 | Afinidade < 0,5 |
|---|---|---|
| Alta | 🍷😍 Você provavelmente vai gostar | 🍷🤔 Bem avaliado, mas diferente do seu gosto: vale arriscar |
| Comum | 🍷🙂 Parecido com seus favoritos, mas qualidade comum | 🍷🙅 Provavelmente não é para você |

Sem favoritos marcados, o app mostra só a qualidade prevista e convida o usuário a marcar vinhos.
A tela sempre lista quais campos foram estimados, para o usuário saber o quanto confiar no resultado.

## 3. Estrutura do projeto

```
mvp2/
├── README.md
├── requirements.txt               # dependências do back-end e do notebook local
├── colab/
│   └── prova_virtual_mvp2.ipynb   # notebook do modelo (roda sozinho no Colab)
├── dataset/                       # arquivos originais da UCI (lidos pelo notebook via URL raw)
├── back/
│   ├── app.py                     # rotas Flask (flask-openapi3)
│   ├── modelo.py                  # carga do modelo e regras da recomendação
│   ├── busca_vinhos.py            # Open Food Facts (código de barras) e Gemini (rótulo)
│   ├── schemas.py                 # validação de entrada e saída (Pydantic)
│   ├── constantes.py              # caminhos, limites e mensagens
│   ├── ml_model/
│   │   ├── modelo_vinho.pkl       # pipeline exportado pelo notebook
│   │   └── metadados_modelo.json  # atributos, métricas e desvios padrão
│   ├── tests/
│   │   ├── golden_dataset.csv     # holdout de teste (dados nunca vistos no treino)
│   │   ├── test_modelo.py         # desempenho mínimo do modelo
│   │   └── test_api.py            # integração modelo + API
│   ├── pytest.ini
│   └── .env.example
└── front/
    ├── index.html                 # SPA com MDB
    ├── css/estilo.css
    └── js/
        ├── app.js                 # formulário, predição e favoritos
        └── camera.js              # leitura de código/QR e foto do rótulo
```

## 4. Como executar

### Versões mínimas

| Item | Versão mínima | Por quê |
|---|---|---|
| Python | **3.12** | exigido pelo `scikit-learn` 1.10 e pelo `numpy` 2.5 |
| scikit-learn | **1.10.0** (exata) | o `.pkl` precisa ser carregado com a mesma versão usada no Colab para gerá-lo |
| pandas | 3.1 | requer Python 3.11+ |
| numpy | 2.5 | requer Python 3.12+ |

Testado no WSL (Ubuntu) com Python 3.12.16, scikit-learn 1.10.0, pandas 3.1.2 e numpy 2.5.5.

> O Ubuntu 22.04 vem com Python 3.10, que **não** instala o scikit-learn 1.10. Se `python3 --version` mostrar menos que 3.12,
> use o [uv](https://docs.astral.sh/uv/) para baixar o Python 3.12 sem mexer no Python do sistema
> (instale o uv com `pip install --user uv`, ou siga a página de instalação dele).

### Ambiente virtual

Na raiz do projeto (`mvp2/`):

```bash
uv python install 3.12
uv venv env --python 3.12 --seed      # ou: python3.12 -m venv env
source env/bin/activate
pip install -r requirements.txt ipykernel
```

No VS Code, selecione `env` como kernel do notebook (*Select Kernel*) e como interpretador Python.

### Back-end

```bash
source env/bin/activate     # se ainda não estiver ativo
cd back
cp .env.example .env        # opcional: coloque sua GEMINI_API_KEY para ler rótulos de verdade
python app.py
```

A API sobe em `http://127.0.0.1:5000` e a documentação Swagger fica em `http://127.0.0.1:5000/openapi`.

### Front-end

Abra `front/index.html` com a extensão **Live Server** do VS Code (ou `python -m http.server 5500` dentro de `front/`)
e acesse `http://127.0.0.1:5500`.

> A câmera só funciona em `localhost`/`127.0.0.1` ou em `https`. No computador sem câmera traseira, use
> **Enviar imagem**. Sem `GEMINI_API_KEY`, a leitura do rótulo devolve um vinho de demonstração (com aviso na tela).

### Notebook

Abra `colab/prova_virtual_mvp2.ipynb` no Google Colab e use **Ambiente de execução → Executar tudo**.
O dataset é carregado por URL, sem configuração. No final, ele baixa `modelo_vinho.pkl`, `metadados_modelo.json`
(copiar para `back/ml_model/`) e `golden_dataset.csv` (copiar para `back/tests/`).

## 5. Teste automatizado do modelo (PyTest)

```bash
cd back
pytest -v
```

`tests/test_modelo.py` carrega o modelo de `ml_model/` e mede o desempenho no **golden dataset** (os 20% do holdout
que o modelo nunca viu). Se qualquer métrica ficar abaixo do mínimo, o teste falha e o modelo **não deve ser implantado**.

| Métrica (classe "alta qualidade") | Mínimo | Modelo atual | Por quê |
|---|---|---|---|
| Acurácia | 0,85 | 0,884 | precisa superar com folga o chute "sempre comum" (~0,80) |
| Precisão | 0,65 | 0,731 | de cada 100 vinhos recomendados, ao menos 65 devem ser bons |
| Recall | 0,60 | 0,648 | o app deve encontrar ao menos 60% dos vinhos bons |
| F1 | 0,62 | 0,687 | métrica principal, equilibra precisão e recall |

Também verifica se o modelo supera o chute "sempre comum", se aceita entrada só com dados do rótulo (campos vazios)
e se os atributos do golden dataset batem com os do modelo. `tests/test_api.py` testa a rota `/predicao` com o modelo embarcado.

**Para trocar o modelo:** gere os novos arquivos no notebook, copie para `back/ml_model/` e rode `pytest`.
Só substitua em produção se todos os testes passarem.

## 6. Rotas da API

| Método | Rota | O que faz |
|---|---|---|
| GET | `/modelo` | algoritmo, atributos e métricas do modelo embarcado |
| POST | `/predicao` | recebe `{vinho, favoritos}` e devolve qualidade prevista, confiança, afinidade e veredito |
| GET | `/vinhos/codigo/<codigo>` | busca o vinho pelo código de barras no Open Food Facts |
| POST | `/vinhos/rotulo` | lê a foto do rótulo (campo `imagem`) e devolve nome, tipo, álcool... |

Exemplo de `/predicao`:

```json
{
  "vinho": { "nome": "Tinto da casa", "tipo": 1, "alcool": 13.5 },
  "favoritos": [ { "tipo": 1, "alcool": 13.0, "acucar_residual": 2.0 } ]
}
```

## 7. Busca de dados do vinho (API externa)

Opções avaliadas: **WineAPI** (plano grátis de 100 req/dia, com reconhecimento de rótulo), **GrapeMinds**,
**Wine-Searcher API** (comercial, cara) e **Minha Adega Online**. Nenhuma delas traz as medidas de laboratório do
dataset, e as que leem rótulo exigem cadastro e chave.

**Decisão para o MVP:**

| Entrada | Solução | Custo | Sem chave |
|---|---|---|---|
| Código de barras (EAN) | [Open Food Facts](https://world.openfoodfacts.org) (base pública de produtos, inclui vinhos com álcool, açúcar e categoria tinto/branco) | grátis, sem cadastro | ✅ funciona |
| QR code | lido no navegador (`html5-qrcode`). Se for um código de produto, busca no Open Food Facts; se for um link (rótulo eletrônico), só mostra o link | grátis | ✅ funciona |
| Foto do rótulo | Google Gemini lê o texto do rótulo e devolve JSON (mesma integração do MVP 1) | camada grátis do AI Studio | ⚠️ modo simulado |

O código de busca fica isolado em `busca_vinhos.py`, então trocar por WineAPI no futuro é só mudar esse arquivo.

## 8. Desenvolvimento de software seguro

Como as boas práticas da disciplina se aplicam ao Prova Virtual:

- **Minimização e anonimização de dados:** o servidor não tem cadastro nem banco de dados. Os vinhos favoritos (que revelam
  hábitos de consumo de álcool, um dado sensível) ficam só no `localStorage` do navegador e vão junto da requisição, sem
  nome, e-mail ou identificador. O log grava apenas o veredito e a quantidade de favoritos, nunca os dados enviados.
  Numa versão com contas, o histórico deveria ser **pseudonimizado** (ID aleatório no lugar do e-mail), com os dados de
  consumo separados dos dados pessoais e agregados (*k-anonimato*) em qualquer análise.
- **Fotos de rótulo:** a imagem é processada em memória e descartada, sem gravar em disco. Uma foto pode conter rostos,
  ambientes ou metadados EXIF com localização; numa versão de produção, o EXIF deveria ser removido antes do envio ao Gemini
  e o usuário avisado de que a foto vai para um serviço externo (LGPD: transparência e finalidade).
- **Validação de entrada:** todos os campos passam por schemas Pydantic com limites físicos (ex.: pH entre 2 e 5, álcool
  até 25%). Valores absurdos retornam 422 e não chegam ao modelo. Uploads só aceitam JPG/PNG/WEBP até 5 MB (413 acima disso).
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
- A afinidade é uma regra de distância, não um modelo treinado com o gosto do usuário. Com mais avaliações (gostei / não gostei),
  daria para treinar um classificador pessoal.
- Linhas duplicadas no dataset podem deixar a avaliação um pouco otimista (detalhes no notebook).

## 10. Plano de execução e critérios de avaliação

### 10.1 Cronograma (até 20/12)

**Etapa 1 — Escolha e validação do dataset (13/12 a 14/12)**

- Selecionar um dataset de classificação (UCI, Kaggle, Hugging Face ou Google Datasets) diferente dos trabalhados em aula
  e com carregamento direto via URL (`raw.githubusercontent.com` ou link público direto) dentro do Colab.
- Garantir que não haja dados sensíveis ou confidenciais sem tratamento adequado.

**Etapa 2 — Notebook de Machine Learning no Google Colab (14/12 a 16/12)**

- Montar o fluxo completo usando Python, Scikit-Learn, `Pipeline`, `cross_val_score` / `GridSearchCV` e divisão
  `train_test_split` (holdout).
- Incluir etapas de pré-processamento com normalização (`MinMaxScaler`) e padronização (`StandardScaler`) via
  `ColumnTransformer` / `Pipeline`.
- Treinar e comparar KNN, Árvore de Classificação (`DecisionTreeClassifier`), Naive Bayes e SVM (`SVC`), otimizando
  hiperparâmetros e comparando métricas (ex.: Acurácia, Precisão, Recall, F1-Score).
- Exportar o melhor modelo (joblib ou pickle) e redigir células de texto explicando cada decisão, análise de resultados
  e conclusão geral (vale 4,0 pontos no total).
- Salvar no GitHub via **Arquivo → Salvar uma cópia no GitHub** e testar a execução limpa
  (**Runtime → Restart and run all**).

**Etapa 3 — Aplicação Full Stack + Teste Automatizado com PyTest (16/12 a 18/12)**

- **Back-end:** criar endpoint que carrega o modelo exportado na inicialização e recebe as features de entrada para
  retornar a classe prevista.
- **Front-end:** criar interface simples com formulário para preenchimento dos atributos e exibição clara do resultado
  da predição.
- **PyTest:** criar suíte de testes carregando o modelo e o conjunto de avaliação, verificando métricas contra
  thresholds mínimos (ex.: `f1_macro >= 0.80` ou `accuracy >= 0.85`). Se um novo modelo ficar abaixo do limite,
  o teste falha e bloqueia o avanço.
- Essa parte soma 4,0 pontos na avaliação.

**Etapa 4 — Segurança, Revisão e Gravação do Vídeo (18/12 a 20/12)**

- Redigir a reflexão de Desenvolvimento de Software Seguro (aplicável no notebook, no README.md e/ou na apresentação):
  anonimização/pseudonimização de dados (ex.: remoção de identificadores diretos, k-anonimato, mascaramento),
  validação de entradas no back-end, prevenção contra injeção/payloads maliciosos e proteção da integridade do
  artefato de modelo.
- Gravar o vídeo de até 3 minutos (vale 2,0 pontos):

  | Tempo | Conteúdo |
  |---|---|
  | 0:00–0:45 | Problema, dataset escolhido e resumo do pipeline/comparação no Colab |
  | 0:45–1:45 | Demonstração da aplicação full stack rodando e fazendo predições em tempo real |
  | 1:45–2:30 | Execução do pytest mostrando os thresholds e o comportamento de aprovação/reprovação |
  | 2:30–3:00 | Práticas de Desenvolvimento de Software Seguro aplicadas ao projeto |

- Fazer o upload do vídeo, atualizar o README.md, conferir que o link público do GitHub abre sem restrições e
  entregar antes de 20/12.

### 10.2 Checklist rápido da nota (10,0 pts)

| Bloco | Critério | Peso |
|---|---|---|
| Colab | Execução do início ao fim sem erros no Google Colab | 1,0 pt |
| Colab | Etapas completas + documentação textual consistente | 2,0 pts |
| Colab | Análise crítica de resultados e conclusão | 1,0 pt |
| Full Stack | Integração modelo ↔ back-end ↔ front-end funcional | 2,0 pts |
| Full Stack | Teste automatizado com pytest e thresholds de desempenho | 1,0 pt |
| Full Stack | Código limpo, organizado e boas práticas em Python | 1,0 pt |
| Vídeo | Qualidade, clareza, objetividade e completude (até 3 min) | 2,0 pts |

---

Projeto acadêmico · dados: Cortez, P. et al. *Modeling wine preferences by data mining from physicochemical properties*.
Decision Support Systems, 2009.
