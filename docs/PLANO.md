# Plano de execução e critérios de avaliação

[← voltar ao README](../README.md)

## Cronograma (até 20/12)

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

## Checklist rápido da nota (10,0 pts)

| Bloco | Critério | Peso |
|---|---|---|
| Colab | Execução do início ao fim sem erros no Google Colab | 1,0 pt |
| Colab | Etapas completas + documentação textual consistente | 2,0 pts |
| Colab | Análise crítica de resultados e conclusão | 1,0 pt |
| Full Stack | Integração modelo ↔ back-end ↔ front-end funcional | 2,0 pts |
| Full Stack | Teste automatizado com pytest e thresholds de desempenho | 1,0 pt |
| Full Stack | Código limpo, organizado e boas práticas em Python | 1,0 pt |
| Vídeo | Qualidade, clareza, objetividade e completude (até 3 min) | 2,0 pts |
