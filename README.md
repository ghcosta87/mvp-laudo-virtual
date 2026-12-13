# Prova Virtual 🍷

**MVP 2 · Pós-graduação em Engenharia de Software · PUC-Rio**

Compare um vinho que você **já aprecia** com outro que você **quer experimentar** e descubra se vale abrir a garrafa.

Você preenche os dois vinhos digitando, fotografando o rótulo ou lendo o código de barras / QR code. Um modelo de
*machine learning* (KNN treinado com o dataset [Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) da UCI)
prevê se cada vinho é de **alta qualidade**. O app também mede o quanto os dois se parecem e responde com um veredito:

| | Parecido com o que você aprecia | Diferente do que você aprecia |
|---|---|---|
| **Alta qualidade prevista** | 🍷😍 Você provavelmente vai gostar | 🍷🤔 Bem avaliado: vale arriscar |
| **Qualidade comum** | 🍷🙂 Parecido, mas qualidade comum | 🍷🙅 Provavelmente não é para você |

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
- [ ] Preencher a análise dos resultados e a conclusão (seções 11 e 12 do notebook)
- [ ] Salvar no GitHub pelo Colab e testar **Executar tudo** do zero no Colab
- [ ] Adicionar o link do Colab neste README

**Etapa 3 — Full stack + PyTest (4,0 pts)**
- [x] Back-end Flask carregando o modelo na inicialização (`/comparacao`, `/predicao`, `/modelo`)
- [x] Front-end de comparação: vinho que aprecio × vinho que quero experimentar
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

**2. Front-end:** abra `front/index.html` com o **Live Server** do VS Code, ou rode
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
