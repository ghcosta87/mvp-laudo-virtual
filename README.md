# Prova Virtual 🍷

**MVP 2 · Pós-graduação em Engenharia de Software · PUC-Rio**

Descubra se vale abrir a garrafa antes de abrir a garrafa. A tela inicial leva a duas funções:

- **Comparar vinhos:** um vinho que você **já aprecia** × outro que você **quer experimentar**.
- **Procurar vinhos:** busca por nome, uva ou região no Open Food Facts e na internet. Cada vinho encontrado é
  classificado pelo modelo e pode ser filtrado por qualidade (baixa, média, alta), tipo e fonte, e ordenado por
  qualidade, safra, nome ou álcool. Cada cartão tem atalhos para **comparar** com o seu vinho, **favoritar** e **comprar**
  (abre a página oficial, se a busca encontrou uma, ou uma pesquisa do Google com os dados do vinho).

Na comparação, você preenche os dois vinhos digitando, fotografando o rótulo ou lendo o código de barras / QR code. Um modelo de
*machine learning* (KNN treinado com o dataset [Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) da UCI)
prevê a **faixa de qualidade** de cada vinho (baixa ≤ 5, média = 6, alta ≥ 7). O app também mede o quanto os dois se parecem e responde com um veredito:

| | Parecido com o que você aprecia | Diferente do que você aprecia |
|---|---|---|
| **Alta qualidade prevista** | 🍷😍 Você provavelmente vai gostar | 🍷🤔 Bem avaliado: vale arriscar |
| **Qualidade média** | 🍷🙂 Parecido, mas qualidade média | 🍷🙅 Provavelmente não é para você |
| **Qualidade baixa** | 🍷🙅 Parecido, mas melhor evitar | 🍷🙅 Provavelmente não é para você |

- 📓 Notebook: [back/machine_learning/notebooks/prova_virtual_mvp2.ipynb](back/machine_learning/notebooks/prova_virtual_mvp2.ipynb) · _link do Colab: adicionar_
- 🎬 Vídeo de apresentação (até 3 min): _link: adicionar_

---

## Andamento

Entrega até **20/12**. Cronograma completo e critérios de nota em [docs/PLANO.md](docs/PLANO.md).

**Etapa 1 — Dataset**
- [x] Dataset de classificação escolhido (Wine Quality, UCI) e carregado por URL pública
- [x] Sem dados sensíveis (só medidas químicas)

**Etapa 2 — Notebook (4,0 pts)**
- [x] Holdout + validação cruzada + pipelines com `StandardScaler` e `MinMaxScaler`
- [x] KNN, Árvore, Naive Bayes e SVM comparados com `GridSearchCV` (F1 como métrica principal)
- [x] Melhor modelo exportado com `pickle` (`back/ml_model/`)
- [x] Notebook alterado para **3 faixas** de qualidade (baixa, média, alta) com F1 macro
- [x] Notebook de 3 faixas executado, modelo copiado para `back/ml_model/` e mínimos do PyTest calibrados
- [x] Seleção de atributos: só álcool, açúcar, acidez total, pH e tipo (experimento em `experimentos/comparar_atributos.py`)
- [ ] Rodar o notebook com os 5 atributos e copiar os 3 arquivos (`ml_model/` e `tests/`)
- [ ] Preencher a análise dos resultados e a conclusão (seções 11 e 12 do notebook)
- [ ] Salvar no GitHub pelo Colab e testar **Executar tudo** do zero no Colab
- [ ] Adicionar o link do Colab neste README

**Etapa 3 — Full stack + PyTest (4,0 pts)**
- [x] Back-end Flask carregando o modelo na inicialização (`/comparacao`, `/predicao`, `/modelo`)
- [x] Front-end de comparação: vinho que aprecio × vinho que quero experimentar
- [x] Tela inicial e tela **Procurar vinhos** (filtros por qualidade, ordenação e atalho de compra)
- [x] Busca de dados por código de barras (Open Food Facts) e foto do rótulo (Gemini)
- [x] PyTest com thresholds mínimos de desempenho (acurácia, precisão, recall e F1)

**Etapa 4 — Segurança e vídeo (2,0 pts)**
- [x] Reflexão de desenvolvimento seguro ([docs/DETALHES.md](docs/DETALHES.md#8-desenvolvimento-de-software-seguro))
- [ ] Gravar o vídeo (até 3 min) e adicionar o link neste README
- [ ] Conferir que o repositório público abre sem restrições e entregar

---

## Pré-requisitos

- [ ] **Python 3.12 ou mais novo** (o Ubuntu 22.04 vem com 3.10: veja [como instalar o 3.12](docs/DETALHES.md#python-312-no-ubuntu-2204-wsl))
- [ ] **Git**
- [ ] **Navegador** (Chrome, Edge ou Firefox) e, de preferência, o VS Code com a extensão **Live Server**
- [ ] *Opcional:* **chave do Google Gemini**, para ler fotos de rótulos de verdade. Veja [docs/CHAVES_API.md](docs/CHAVES_API.md)

## Como instalar

Na raiz do projeto (`mvp2/`):

```bash
python3.12 -m venv env              # ou: uv venv env --python 3.12 --seed
source env/bin/activate
pip install -r requirements.txt ipykernel
cp back/.env.example back/.env      # opcional: coloque sua GEMINI_API_KEY
```

## Como rodar

**1. Back-end** (API em `http://127.0.0.1:5000`; abrir esse endereço leva ao **Swagger**, onde dá para testar as rotas):

```bash
source env/bin/activate
cd back
python app.py
```

**2. Front-end:** abra `front/index.html` (tela inicial) com o **Live Server** do VS Code, ou rode
`python -m http.server 5500` dentro de `front/` e acesse `http://127.0.0.1:5500`.

**3. Testar as APIs pelo Swagger:** com o back-end rodando, abra `http://127.0.0.1:5000/openapi/swagger`,
escolha uma rota, clique em **Try it out** (os campos já vêm com um exemplo válido) e em **Execute**.
Passo a passo em [docs/DETALHES.md](docs/DETALHES.md#testando-as-apis-pelo-swagger).

**4. Testes automatizados:**

```bash
cd back
pytest -v
```

> Sem a chave do Gemini, a foto do rótulo devolve um vinho de demonstração (com aviso na tela).
> O código de barras e a digitação manual funcionam normalmente.

---

## Documentação

| Arquivo | O que tem |
|---|---|
| [docs/DETALHES.md](docs/DETALHES.md) | dataset e resultados do modelo, como o veredito é calculado, estrutura de pastas, versões, rotas da API, segurança e limitações |
| [docs/CHAVES_API.md](docs/CHAVES_API.md) | passo a passo para conseguir a chave do Gemini e configurar o `.env` |
| [docs/PLANO.md](docs/PLANO.md) | cronograma até 20/12 e checklist de critérios da nota |

---

Projeto acadêmico · dados: Cortez, P. et al. *Modeling wine preferences by data mining from physicochemical properties*.
Decision Support Systems, 2009.
