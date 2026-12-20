# Laudo Virtual 🍷🧪

**MVP 2 · Pós-graduação em Engenharia de Software · PUC-Rio**

Previsão laboratorial de aceitação de vinhos. O enólogo digita o resultado da análise de laboratório de uma amostra
(acidez, açúcar, sulfitos, álcool...) e um modelo de *machine learning* prevê se o vinho tende a ser **bem recebido**
pelos provadores, antes de o lote chegar ao mercado.

- **Nova análise:** tela única e compacta. Cada medida ocupa uma linha, com o valor, uma barra e setas − e +. Com as
  11 medidas preenchidas, a previsão se atualiza a cada mudança, e dá para ver na hora o efeito de subir o álcool ou
  baixar a acidez volátil. As duas medidas que mais pesam na nota (álcool e acidez volátil) ficam em
  destaque e explicam, ao passar o mouse, por que fazem tanta diferença. O laudo avisa quando uma medida está fora da faixa dos vinhos do treino.
- **Análise em lote:** envio de um CSV com várias amostras (aceita o arquivo original do Wine Quality), resultado por
  amostra e download em CSV. Se o arquivo tiver a nota real (`quality`), a tela confere quantas previsões acertaram.

O modelo (SVM com padronização) foi treinado com o dataset **Wine Quality** da UCI: 6.497 vinhos verdes portugueses,
tintos e brancos, com 11 medidas físico-químicas e a nota de especialistas em provas cegas. "Bem recebido" = nota
**6 ou mais** (a média é 5,8). No conjunto de teste: **acurácia 0,751 e F1 macro 0,728** (o chute faz 0,385).

- 📓 Notebook: [machine_leaning/notebooks/laudo_virtual_mvp2.ipynb](machine_leaning/notebooks/laudo_virtual_mvp2.ipynb) · _link do Colab: adicionar_
- 🎬 Vídeo de apresentação (até 3 min): _link: adicionar_

---

## Andamento

**Etapa 1 — Dataset**
- [x] Wine Quality (UCI) carregado por URL pública, sem dados pessoais

**Etapa 2 — Notebook (4,0 pts)**
- [x] Carga, visualização, correlação das medidas e remoção de duplicatas
- [x] Holdout + validação cruzada (10 partições) + pipelines com `StandardScaler` e `MinMaxScaler`
- [x] KNN, Árvore, Naive Bayes e SVM comparados com `GridSearchCV` (F1 macro como métrica principal)
- [x] Exportação direta para `back/ml_model/` e `back/tests/`
- [ ] Preencher a leitura do boxplot, a análise dos resultados e a conclusão (seções 6, 10 e 11)
- [ ] Salvar no GitHub pelo Colab, testar **Executar tudo** do zero e adicionar o link neste README

**Etapa 3 — Full stack + PyTest (4,0 pts)**
- [x] Back-end Flask carregando o modelo na inicialização (`/modelo`, `/predicao`, `/predicao/lote`)
- [x] Front-end de laboratório: análise de uma amostra com previsão automática e análise em lote por CSV
- [x] PyTest com thresholds mínimos de desempenho (acurácia, precisão, recall e F1) e testes da validação

**Etapa 4 — Segurança e vídeo (2,0 pts)**
- [x] Reflexão de desenvolvimento seguro ([docs/DETALHES.md](docs/DETALHES.md#7-desenvolvimento-de-software-seguro))
- [ ] Gravar o vídeo (até 3 min) e adicionar o link neste README

---

## Pré-requisitos

- **Python 3.12 ou mais novo** (o Ubuntu 22.04 vem com 3.10: veja [como instalar o 3.12](docs/DETALHES.md#python-312-no-ubuntu-2204-wsl))
- **Git**
- **Navegador** (Chrome, Edge ou Firefox) e, de preferência, o VS Code com a extensão **Live Server**

Não precisa de chave de API nem de `.env`.

## Como instalar

Na raiz do projeto (`mvp2/`):

```bash
python3.12 -m venv env              # ou: uv venv env --python 3.12 --seed
source env/bin/activate
pip install -r requirements.txt ipykernel
```

## Como rodar

**1. Back-end** (API em `http://127.0.0.1:5000`):

```bash
source env/bin/activate
cd back
python app.py
```

**2. Front-end:** abra `front/index.html` com o **Live Server** do VS Code, ou rode
`python -m http.server 5500` dentro de `front/` e acesse `http://127.0.0.1:5500`.

**3. Testes automatizados:**

```bash
cd back
pytest -v
```

---

## Documentação

[docs/DETALHES.md](docs/DETALHES.md): dataset e resultados do modelo, estrutura de pastas, versões, PyTest, rotas da
API, segurança e limitações.

---

Projeto acadêmico · dados: P. Cortez, A. Cerdeira, F. Almeida, T. Matos e J. Reis. *Modeling wine preferences by data
mining from physicochemical properties*. Decision Support Systems, 47(4):547-553, 2009.
https://archive.ics.uci.edu/dataset/186/wine+quality
