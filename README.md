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
│   ├── requirements.txt
│   └── .env.example
└── front/
    ├── index.html                 # SPA com MDB
    ├── css/estilo.css
    └── js/
        ├── app.js                 # formulário, predição e favoritos
        └── camera.js              # leitura de código/QR e foto do rótulo
```

## 4. Como executar

> Feito para rodar no WSL (Ubuntu) com Python 3.10 ou mais novo. A versão do `scikit-learn` precisa ser a mesma usada no Colab para
> carregar o `.pkl` (o notebook imprime a versão na exportação).

### Back-end

```bash
cd back
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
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

---

Projeto acadêmico · dados: Cortez, P. et al. *Modeling wine preferences by data mining from physicochemical properties*.
Decision Support Systems, 2009.
