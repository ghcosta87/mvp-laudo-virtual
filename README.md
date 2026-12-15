# Prova Virtual 🍷

**MVP 2 · Pós-graduação em Engenharia de Software · PUC-Rio**

Descubra se vale abrir a garrafa antes de abrir a garrafa. A tela inicial leva a duas funções:

- **Comparar vinhos:** um vinho que você **já aprecia** × outro que você **quer experimentar**.
- **Procurar vinhos:** busca por nome, uva ou região no Open Food Facts e na internet. Cada vinho encontrado é
  classificado pelo modelo e pode ser filtrado por qualidade (baixa, média, alta), tipo e fonte, e ordenado por
  qualidade, nota do público, safra, nome ou álcool. Cada cartão tem atalhos para **comparar** com o seu vinho, **favoritar** e **comprar**
  (abre a página oficial, se a busca encontrou uma, ou uma pesquisa do Google com os dados do vinho).

Na comparação, você preenche os dois vinhos digitando, fotografando o rótulo ou lendo o código de barras / QR code. Um modelo de
*machine learning* (SVM treinado com o dataset [X-Wines](https://github.com/rogerioxavier/X-Wines): 100 mil vinhos de
62 países e 21 milhões de notas de consumidores) prevê a **faixa de qualidade** de cada vinho pela nota média que o
público tende a dar (baixa < 3,7, média de 3,7 a 3,99, alta ≥ 4,0, numa escala de 1 a 5), a partir do tipo, país,
uva, elaboração, álcool, corpo e acidez. O app também mede o quanto os dois se parecem e responde com um veredito:

| | Parecido com o que você aprecia | Diferente do que você aprecia |
|---|---|---|
| **Alta qualidade prevista** | 🍷😍 Você provavelmente vai gostar | 🍷🤔 Bem avaliado: vale arriscar |
| **Qualidade média** | 🍷🙂 Parecido, mas qualidade média | 🍷🙅 Provavelmente não é para você |
| **Qualidade baixa** | 🍷🙅 Parecido, mas melhor evitar | 🍷🙅 Provavelmente não é para você |

- 📓 Notebook: [machine_leaning/notebooks/prova_virtual_mvp2.ipynb](machine_leaning/notebooks/prova_virtual_mvp2.ipynb) · _link do Colab: adicionar_
- 🎬 Vídeo de apresentação (até 3 min): _link: adicionar_

---

## Andamento

Entrega até **20/12**.

**Etapa 1 — Dataset**
- [x] Dataset trocado para o **X-Wines** (vinhos do mundo todo), carregado por URL pública
- [x] Sem dados sensíveis (avaliações já anonimizadas pelos autores; o notebook usa só a nota média de cada vinho)

**Etapa 2 — Notebook (4,0 pts)**
- [x] Notebook base com o X-Wines: nota média por vinho, 3 faixas, 7 atributos do rótulo e da ficha do vinho
- [x] Holdout + validação cruzada + pipelines com codificação one-hot, `StandardScaler` e `MinMaxScaler`
- [x] KNN, Árvore, Naive Bayes e SVM comparados com `GridSearchCV` (F1 macro como métrica principal)
- [ ] Aprimorar o modelo (ideias na seção 11 do notebook), exportar e copiar para `back/ml_model/` e `back/tests/`
- [ ] Ajustar os mínimos do PyTest ao modelo final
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

**1. Back-end** (API em `http://127.0.0.1:5000`):

```bash
source env/bin/activate
cd back
python app.py
```

**2. Front-end:** abra `front/index.html` (tela inicial) com o **Live Server** do VS Code, ou rode
`python -m http.server 5500` dentro de `front/` e acesse `http://127.0.0.1:5500`.

**3. Testes automatizados:**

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

---

Projeto acadêmico · dados: de Azambuja, R.X.; Morais, A.J.; Filipe, V. *X-Wines: A Wine Dataset for Recommender
Systems and Machine Learning*. Big Data and Cognitive Computing, 7(1), 20, 2023. https://doi.org/10.3390/bdcc7010020
