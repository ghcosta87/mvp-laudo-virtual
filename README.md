# Laudo Virtual 🍷🧪

**MVP 2 · Pós-graduação em Engenharia de Software · PUC-Rio**

Previsão laboratorial de aceitação de vinhos. O enólogo digita o resultado da análise de laboratório de uma amostra
(acidez, açúcar, sulfitos, álcool...) e um modelo de *machine learning* prevê se o vinho tende a ser **bem recebido**
pelos provadores, antes de o lote chegar ao mercado.

A tela é única e compacta:

- cada medida ocupa uma linha, com o valor, uma barra e setas − e +;
- com as 11 medidas preenchidas, a previsão se atualiza a cada mudança, e dá para ver na hora o efeito de subir o
  álcool ou baixar a acidez volátil;
- as duas medidas que mais pesam na nota (álcool e acidez volátil) ficam em destaque e, ao passar o mouse, explicam
  por que fazem tanta diferença;
- o laudo avisa quando uma medida está fora da faixa dos vinhos usados no treino.

O modelo (SVM com padronização) foi treinado com o dataset **Wine Quality** da UCI: 6.497 vinhos verdes portugueses,
tintos e brancos, com 11 medidas físico-químicas e a nota de especialistas em provas cegas. "Bem recebido" = nota
**6 ou mais** (a média é 5,8). No conjunto de teste: **acurácia 0,751 e F1 macro 0,728** (o chute faz 0,385).

### O álcool e o limite de 17%

O álcool é a medida que mais pesa na nota: quanto mais álcool, maior a chance de o vinho ser bem recebido. Mas esse
efeito não cresce para sempre. Nos 1.064 vinhos do teste, trocando só o álcool de cada um, a parte prevista como
bem recebida fica assim:

| Álcool | 10% | 12% | 14% a 16% | 17% | 18% | 19% | 20% a 22% |
|---|---|---|---|---|---|---|---|
| Previstos como bem recebidos | 66% | 96% | ~98% | 96% | 83% | 34% | 0% |

Ou seja, **acima de 17% o modelo entende que o excesso de álcool prejudica o vinho**, e com 20% ou mais nenhum vinho
é previsto como bem recebido. O app aceita até 22% (o teor máximo do vinho do Porto) e, acima de 17%, o laudo avisa
sobre esse comportamento.

**Por que o modelo faz isso:** o dataset de treino não tem nenhum vinho acima de 14,2% de álcool. A queda não foi
aprendida com exemplos de vinhos alcoólicos demais: o SVM decide pela semelhança com os vinhos que viu e, quanto mais
longe deles a amostra fica, mais a resposta tende para "não bem recebido". O resultado combina com a prática (álcool
demais deixa o vinho de mesa "quente" e desequilibrado), mas vem dessa distância, não de exemplos. Por isso, acima de
14,2%, o laudo também avisa que a medida está fora da faixa do treino e que a previsão é menos confiável.

- 📓 Notebook: [machine_leaning/notebooks/laudo_virtual_mvp2.ipynb](machine_leaning/notebooks/laudo_virtual_mvp2.ipynb) · [abrir no Colab](https://colab.research.google.com/github/ghcosta87/mvp-laudo-virtual/blob/main/machine_leaning/notebooks/laudo_virtual_mvp2.ipynb)
- 🎬 Vídeo de apresentação (até 3 min): [https://youtu.be/Jxhqn0z1LjE](https://youtu.be/Jxhqn0z1LjE)

---

## Andamento

**Etapa 1 — Dataset**
- [x] Wine Quality (UCI) carregado por URL pública, sem dados pessoais

**Etapa 2 — Notebook (4,0 pts)**
- [x] Carga, visualização, correlação das medidas e remoção de duplicatas
- [x] Holdout + validação cruzada (10 partições) + pipelines com `StandardScaler` e `MinMaxScaler`
- [x] KNN, Árvore, Naive Bayes e SVM comparados com `GridSearchCV` (F1 macro como métrica principal)
- [x] Exportação direta para `back/ml_model/` e `back/tests/`
- [x] Análise dos resultados e conclusão (seções 10 e 11)
- [x] Notebook no GitHub com as saídas e link do Colab neste README

**Etapa 3 — Full stack + PyTest (4,0 pts)**
- [x] Back-end Flask carregando o modelo na inicialização (`/modelo` e `/predicao`)
- [x] Front-end de laboratório: análise de uma amostra com previsão automática
- [x] PyTest com thresholds mínimos de desempenho (acurácia, precisão, recall e F1) e testes da validação

**Etapa 4 — Segurança e vídeo (2,0 pts)**
- [x] Reflexão de desenvolvimento seguro ([docs/DETALHES.md](docs/DETALHES.md#7-desenvolvimento-de-software-seguro))
- [x] Vídeo de apresentação gravado (até 3 min) e link neste README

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
pytest -v -s
```

O teste também roda a partir da raiz do projeto (`pytest -v -s`) ou executando o arquivo direto
(`python back/tests/test_modelo.py`).

---

## Documentação

[docs/DETALHES.md](docs/DETALHES.md): dataset e resultados do modelo, estrutura de pastas, versões, PyTest, rotas da
API, segurança e limitações.

---

Projeto acadêmico · dados: P. Cortez, A. Cerdeira, F. Almeida, T. Matos e J. Reis. *Modeling wine preferences by data
mining from physicochemical properties*. Decision Support Systems, 47(4):547-553, 2009.
https://archive.ics.uci.edu/dataset/186/wine+quality
