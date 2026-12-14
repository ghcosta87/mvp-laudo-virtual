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

**Seleção de atributos:** o modelo usa só **álcool, açúcar residual, acidez total (`acidez_fixa`), pH e tipo**, os dados
que as fichas técnicas dos produtores costumam publicar. As outras 7 medidas (cloretos, SO₂, sulfatos, densidade...)
quase nunca estão disponíveis fora do laboratório. Num experimento feito à parte, com o mesmo holdout e o mesmo processo do notebook:

| Modelo | Dados que chegam no app | F1 macro no teste |
|---|---|---|
| treinado com os 12 atributos | todos os 12 (só em laboratório) | 0,546 |
| treinado com os 12 atributos | 4 medidas + tipo (7 completadas pelo `KNNImputer`) | 0,487 |
| **treinado com 4 medidas + tipo** | **4 medidas + tipo** | **0,530** |

Com valores completados pela média de vinhos parecidos, o modelo de 12 atributos recebe vinhos "médios demais" e erra
mais. Treinar só com o que vai estar disponível dá um modelo melhor no uso real e uma métrica de teste honesta.

**Resultado do notebook** (holdout de 20%, validação cruzada 10-fold e GridSearchCV em 12 pipelines:
4 algoritmos × dados originais, padronizados e normalizados, como no material da aula):

| Modelo | F1 macro (validação cruzada) |
|---|---|
| **KNN** (dados originais, k=21, manhattan, peso pela distância) ✅ | **0,547** |
| SVM (padronizado) | 0,542 |
| Árvore de Classificação (profundidade 6) | 0,519 |
| Naive Bayes | 0,511 |

KNN escolhido pela regra definida antes de olhar o teste (**maior F1 macro na validação cruzada**). No teste: acurácia
0,550, precisão 0,547, recall 0,521 e F1 macro 0,530.

O modelo exportado é um **pipeline** completo (`KNNImputer → passos do vencedor → KNN`), salvo com `pickle` em
`back/ml_model/modelo_vinho.pkl`.

O `KNNImputer` na frente do pipeline é o diferencial do projeto: quando a ficha técnica não traz açúcar, acidez ou pH,
ele completa com a média de vinhos parecidos do treino (veja a seção 2).

**Açúcar pela classificação do rótulo:** todo vinho brasileiro declara se é *seco* (até 4 g/L de açúcar),
*meio seco* (4 a 25 g/L) ou *suave/doce* (acima de 25 g/L). Se o açúcar não foi publicado mas o nome, o rótulo
ou a busca trazem essa classificação, o app usa um valor típico da faixa (2, 14 ou 45 g/L,
`ACUCAR_POR_CLASSIFICACAO` em `constantes.py`) em vez de deixar o `KNNImputer` adivinhar. O campo continua
marcado como estimado. "Extra seco", "brut" e "meio doce" são termos de espumante e são ignorados.

## 2. Como o app responde "vou gostar?"

O usuário informa **dois vinhos**:

1. **Vinho que eu aprecio**: a referência, um vinho que ele já provou e gostou (pode vir dos favoritos salvos).
2. **Vinho que quero experimentar**: o vinho que ele está pensando em comprar ou abrir.

O dataset tem medidas de **laboratório**, mas um rótulo normalmente só informa o **tipo** e o **teor alcoólico**.
Para fechar essa lacuna de forma honesta, a resposta é dividida em duas partes:

| Parte | Quem responde | Como |
|---|---|---|
| **Previsão dos especialistas** (dos dois vinhos) | modelo de ML treinado no notebook (a nota de especialistas do dataset) | Campos não informados chegam vazios e o primeiro passo do pipeline (`KNNImputer`) completa com a média dos 10 vinhos do treino mais parecidos (mesmo tipo, álcool próximo). Açúcar, acidez total e pH vêm da ficha técnica ou podem ser digitados. |
| **Nota do público** (quando existe) | busca na internet (Gemini + Google Search) | A nota média de consumidores publicada na internet (ex.: Vivino 4,1/5), com o site. Aparece ao lado da previsão, **sem entrar no cálculo**: o veredito é só do modelo. |
| **Semelhança entre os dois** | regra simples no back-end (não é ML treinado) | Compara os dois vinhos só nos campos informados nos dois, em desvios padrão de distância. Semelhança = 1 / (1 + distância média), de 0 a 1. |

A qualidade do vinho a experimentar e a semelhança viram um veredito:

| Qualidade prevista do vinho a experimentar | Semelhança ≥ 0,5 | Semelhança < 0,5 |
|---|---|---|
| Alta | 🍷😍 Você provavelmente vai gostar | 🍷🤔 Bem avaliado, mas diferente do que você aprecia: vale arriscar |
| Média | 🍷🙂 Parecido com o que você aprecia, mas qualidade média | 🍷🙅 Provavelmente não é para você |
| Baixa | 🍷🙅 Parecido, mas qualidade baixa: melhor evitar | 🍷🙅 Provavelmente não é para você |

A tela mostra uma tabela com os dois vinhos lado a lado (previsão dos especialistas, nota do público, tipo, álcool,
açúcar, acidez e pH). Os campos que o usuário não informou aparecem com o **valor estimado** pelo `KNNImputer`
(ex.: "~5,9 (estimado)"), para o usuário saber o quanto confiar no resultado.

O modelo só classifica um vinho com **pelo menos uma medida** (álcool, açúcar, acidez, pH ou a classificação
seco/meio seco/suave do rótulo). Só com o tipo, ele daria a mesma resposta para qualquer tinto ou branco: a
comparação responde 422 e a busca mostra o vinho como "sem classificação".

## 3. Estrutura do projeto

```
mvp2/
├── README.md                      # visão geral, andamento e como rodar
├── requirements.txt               # dependências do back-end e do notebook local
├── docs/
│   ├── DETALHES.md                # este arquivo
│   └── CHAVES_API.md              # como conseguir a chave do Gemini
├── back/
│   ├── app.py                     # rotas Flask
│   ├── modelo.py                  # carga do modelo, comparação e regras da recomendação
│   ├── busca_vinhos.py            # Open Food Facts (código e busca por texto) e Gemini (rótulo, ficha, busca)
│   ├── schemas.py                 # validação de entrada e saída (Pydantic)
│   ├── constantes.py              # caminhos, limites e mensagens
│   ├── .env.example               # modelo do .env (chave do Gemini)
│   ├── pytest.ini
│   ├── machine_learning/
│   │   └── notebooks/             # o notebook lê o dataset por URL da UCI
│   │       └── prova_virtual_mvp2.ipynb   # notebook do modelo (roda sozinho no Colab)
│   ├── ml_model/
│   │   ├── modelo_vinho.pkl       # pipeline exportado pelo notebook
│   │   └── metadados_modelo.json  # atributos, métricas e desvios padrão
│   └── tests/
│       ├── golden_dataset.csv     # holdout de teste (dados nunca vistos no treino)
│       ├── conftest.py            # tabela de métricas no fim do pytest
│       └── test_modelo.py         # desempenho mínimo do modelo
└── front/
    ├── index.html                 # página única com as 3 telas: início, comparar e procurar (MDB)
    ├── css/estilo.css
    └── js/
        ├── elements.js            # elementos fixos do index.html (getElementById)
        ├── constantes.js          # endereço da API, campos, faixas, telas e mensagens de espera
        ├── comum.js               # avisos, animação de espera, selos de qualidade, favoritos
        ├── camera.js              # leitura de código/QR e foto do rótulo
        ├── comparar.js            # formulários, comparação e favoritos
        ├── procurar.js            # busca, filtros, ordenação e atalhos (comparar, favoritar, comprar)
        └── app.js                 # troca de tela (#comparar, #procurar) e inicialização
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

As métricas são em média macro (a faixa alta, a menor, pesa o mesmo que as outras). Os mínimos ficam um pouco abaixo
do resultado do modelo, para tolerar a variação de um novo treino:

| Métrica (média macro) | Mínimo | Modelo (4 medidas + tipo) |
|---|---|---|
| Acurácia | 0,52 | 0,550 (o chute "sempre média" faz 0,437) |
| Precisão | 0,52 | 0,547 |
| Recall | 0,49 | 0,521 |
| F1 macro | 0,50 | 0,530 (métrica principal) |

No fim, o `pytest` mostra uma tabela com o valor de cada métrica ao lado do mínimo (feita em `tests/conftest.py`).

Também verifica se o modelo em `ml_model/` é o de 3 faixas, se supera o chute "sempre média", se aceita entrada só com dados do rótulo (campos vazios)
e se os atributos do golden dataset batem com os do modelo.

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

### Rotas da API

A entrada de cada rota é validada com Pydantic (`schemas.py`): o que vier fora das faixas recebe **422** com a
mensagem "Dados inválidos. Confira os campos (...)".

| Rota | Exemplo | Resposta esperada |
|---|---|---|
| `GET /modelo` | nada a preencher | 200 com algoritmo e métricas do modelo |
| `POST /comparacao` | `{"apreciado": {"tipo": 1, "alcool": 13.5, "ph": 3.5}, "experimentar": {"tipo": 0, "alcool": 11}}` | 200 com qualidade dos dois vinhos, semelhança e veredito |
| `POST /comparacao` | trocar `"ph": 3.5` por `"ph": 35` | 422: validação de entrada barra o valor fora da faixa |
| `GET /vinhos/busca` | `termo` = `malbec` | 200 com a lista de vinhos, a faixa de cada um e as fontes |
| `GET /vinhos/busca` | `termo` = `a` | 422: termo curto demais |
| `POST /vinhos/ficha` | `{"nome": "Esporão Reserva Branco 2022"}` (precisa da chave do Gemini) | 200 com os dados de laboratório e as fontes |
| `GET /vinhos/codigo/{codigo}` | `7804320559001` | 200 com o vinho do Open Food Facts |
| `GET /vinhos/codigo/{codigo}` | `abc` | 400: código inválido |
| `POST /vinhos/rotulo` | enviar a foto de um rótulo | 200 com os dados lidos (simulado sem a chave) |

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
- O desempenho é modesto (F1 macro ≈ 0,53): a nota de especialistas depende de fatores que 4 medidas e o tipo não capturam.
- Na busca, vinhos sem dados de laboratório são classificados quase só pelo álcool e pelo tipo (o resto é estimado).

---

Projeto acadêmico · dados: Cortez, P. et al. *Modeling wine preferences by data mining from physicochemical properties*.
Decision Support Systems, 2009.
