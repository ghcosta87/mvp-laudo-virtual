"""Experimento: o modelo fica pior se for treinado só com os dados que costumam ser publicados?

No uso real, a ficha técnica de um vinho quase sempre traz só álcool, açúcar residual,
acidez total e pH (além do tipo). O modelo atual foi treinado com as 11 medidas + tipo,
e o KNNImputer estima as 7 que faltam.

Compara, no MESMO holdout do notebook (SEED 7, sem duplicatas):
  A) modelo atual (12 atributos) com todos os dados, só com os 4 dados + tipo e só com álcool + tipo
  B) modelo novo treinado só com os 4 dados + tipo, pelo mesmo processo do notebook
     (12 pipelines, GridSearchCV, escolha pelo maior F1 macro na validação cruzada)
  C) os dois modelos em vinhos reais, buscados pelo código de barras
     (Open Food Facts + ficha técnica do Gemini, igual ao app)

Rodar da raiz do projeto:  env/bin/python back/machine_learning/experimentos/comparar_atributos.py
Gera comparar_atributos_teste.csv e comparar_atributos_codigos.csv nesta pasta.
Não altera o modelo do app (back/ml_model/).
"""
import pickle
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.impute import KNNImputer
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore")

PASTA = Path(__file__).resolve().parent
PASTA_BACK = PASTA.parents[1]
SEED = 7
NOMES_FAIXAS = ["baixa", "media", "alta"]

TODOS = ["acidez_fixa", "acidez_volatil", "acido_citrico", "acucar_residual", "cloretos", "so2_livre",
         "so2_total", "densidade", "ph", "sulfatos", "alcool", "tipo"]
COMUNS = ["acidez_fixa", "acucar_residual", "ph", "alcool", "tipo"]  # acidez total ~ acidez fixa
SO_ROTULO = ["alcool", "tipo"]

CODIGOS = {
    "7772112000416": "Único Tannat – Campos de Solana",
    "3254565237389": "Chardonnay – Auchan",
    "80272687": "Vino rosso – Tavernello",
    "0085000017739": "Prosecco – LaMarca (espumante)",
    "3770016770330": "Le Petit Camarguais (rosé)",
    "3500610414688": "Chenet tinto sem álcool",
    "0012354001688": "Red Wine",
    "0060383029524": "President's Choice branco sem álcool",
    "9300830098811": "Stock Pot Red Wine (culinário)",
    "9310297009510": "Penfolds Red Wine",
    "1704314830009": "Glühwein IKEA (sem álcool)",
}


# ---------- 1. Mesma preparação do notebook ----------

def carregar_dataset():
    # Mesmos arquivos da UCI que o notebook lê por URL (cópia local em machine_learning/data)
    pasta_dados = PASTA.parent / "data"
    tinto = pd.read_csv(pasta_dados / "winequality-red.csv", sep=";")
    branco = pd.read_csv(pasta_dados / "winequality-white.csv", sep=";")
    tinto["tipo"], branco["tipo"] = 1, 0
    dataset = pd.concat([tinto, branco], ignore_index=True)
    dataset.columns = TODOS[:11] + ["qualidade", "tipo"]
    dataset["faixa_qualidade"] = 0
    dataset.loc[dataset["qualidade"] >= 6, "faixa_qualidade"] = 1
    dataset.loc[dataset["qualidade"] >= 7, "faixa_qualidade"] = 2
    return dataset.drop_duplicates().reset_index(drop=True)


def treinar_como_no_notebook(X_treino, y_treino):
    """12 pipelines (4 algoritmos x orig/padr/norm) + GridSearchCV, escolha pelo F1 macro na validação."""
    kfold = StratifiedKFold(n_splits=10, shuffle=True, random_state=SEED)
    algoritmos = {
        "KNN": (KNeighborsClassifier(), {"KNN__n_neighbors": [1, 3, 5, 7, 9, 11, 15, 21],
                                         "KNN__metric": ["euclidean", "manhattan"],
                                         "KNN__weights": ["uniform", "distance"]}),
        "CART": (DecisionTreeClassifier(random_state=SEED), {"CART__max_depth": [4, 6, 8, 12, None],
                                                             "CART__min_samples_leaf": [1, 3, 5]}),
        "NB": (GaussianNB(), {"NB__var_smoothing": [1e-9, 1e-7, 1e-5]}),
        "SVM": (SVC(random_state=SEED), {"SVM__C": [1, 10, 100], "SVM__gamma": ["scale", 0.1, 1]}),
    }
    visoes = {"orig": [], "padr": [("StandardScaler", StandardScaler())],
              "norm": [("MinMaxScaler", MinMaxScaler())]}
    melhor = None
    for nome, (algoritmo, grade) in algoritmos.items():
        for visao, passos in visoes.items():
            np.random.seed(SEED)
            busca = GridSearchCV(Pipeline(passos + [(nome, algoritmo)]), grade,
                                 scoring="f1_macro", cv=kfold, n_jobs=-1)
            busca.fit(X_treino, y_treino)
            print(f"  {nome}-{visao:4s} F1 macro (validação): {busca.best_score_:.3f} | {busca.best_params_}")
            if melhor is None or busca.best_score_ > melhor[1].best_score_:
                melhor = (f"{nome}-{visao}", busca)
    nome, busca = melhor
    print(f"  Escolhido: {nome} ({busca.best_score_:.3f})")
    # Igual ao notebook: KNNImputer na frente, para aceitar campos vazios
    modelo = Pipeline([("completar", KNNImputer(n_neighbors=10))] + busca.best_estimator_.steps)
    modelo.fit(X_treino, y_treino)
    return modelo, nome, busca.best_score_


def metricas(modelo, X, y):
    previsto = modelo.predict(X)
    return {
        "acuracia": accuracy_score(y, previsto),
        "precisao": precision_score(y, previsto, average="macro", zero_division=0),
        "recall": recall_score(y, previsto, average="macro", zero_division=0),
        "f1_macro": f1_score(y, previsto, average="macro", zero_division=0),
        **{f"f1_{f}": f1_score(y, previsto, labels=[i], average="macro", zero_division=0)
           for i, f in enumerate(NOMES_FAIXAS)},
    }


def so_com(X_teste, disponiveis, atributos_do_modelo):
    """Teste como o app recebe: só os atributos disponíveis, o resto vazio (NaN)."""
    entrada = X_teste.copy()
    for coluna in TODOS:
        if coluna not in disponiveis:
            entrada[coluna] = np.nan
    return entrada[atributos_do_modelo].astype(float)


# ---------- 2. Vinhos reais pelo código de barras ----------

def buscar_codigos():
    sys.path.insert(0, str(PASTA_BACK))
    from dotenv import load_dotenv
    load_dotenv(PASTA_BACK / ".env")
    import busca_vinhos  # import aqui: só depois de achar o back/ e o .env

    vinhos = {}
    for codigo, descricao in CODIGOS.items():
        print(f"  {codigo} {descricao}...", flush=True)
        try:
            vinhos[codigo] = busca_vinhos.buscar_por_codigo(codigo)
        except busca_vinhos.ErroBusca as erro:
            print(f"    erro: {erro}")
            vinhos[codigo] = None
    return vinhos


def prever(modelo, atributos, vinho):
    linha = pd.DataFrame([{a: vinho.get(a) for a in atributos}], columns=atributos).astype(float)
    classe = int(modelo.predict(linha)[0])
    confianca = modelo.predict_proba(linha)[0][list(modelo.classes_).index(classe)]
    return f"{NOMES_FAIXAS[classe]} ({confianca:.0%})"


def main():
    dataset = carregar_dataset()
    y = dataset["faixa_qualidade"]
    X_treino, X_teste, y_treino, y_teste = train_test_split(
        dataset[TODOS], y, test_size=0.20, shuffle=True, random_state=SEED, stratify=y)
    print(f"Treino {len(X_treino)} | teste {len(X_teste)} (mesmo holdout do notebook)\n")

    with open(PASTA_BACK / "ml_model" / "modelo_vinho.pkl", "rb") as arquivo:
        atual = pickle.load(arquivo)

    print("Treinando o modelo só com os dados comuns (álcool, açúcar, acidez, pH + tipo):")
    novo, nome_novo, f1_validacao = treinar_como_no_notebook(X_treino[COMUNS], y_treino)

    cenarios = [("todos os 12 dados", TODOS), ("4 dados comuns + tipo", COMUNS), ("só álcool + tipo", SO_ROTULO)]
    linhas = []
    for nome_cenario, disponiveis in cenarios:
        for nome_modelo, modelo, atributos in (("atual (12 atributos)", atual, TODOS),
                                               (f"novo (5 atributos, {nome_novo})", novo, COMUNS)):
            if nome_cenario == "todos os 12 dados" and atributos == COMUNS:
                continue  # o modelo novo nem usa os outros 7: daria o mesmo que o cenário seguinte
            entrada = so_com(X_teste, disponiveis, atributos)
            linhas.append({"modelo": nome_modelo, "dados_disponiveis": nome_cenario,
                           **{k: round(v, 3) for k, v in metricas(modelo, entrada, y_teste).items()}})
    tabela = pd.DataFrame(linhas)
    tabela.to_csv(PASTA / "comparar_atributos_teste.csv", sep=";", decimal=",", index=False)
    print("\nNo conjunto de teste (1.064 vinhos que nenhum modelo viu):")
    print(tabela.to_string(index=False))
    chute = y_teste.value_counts(normalize=True).max()
    print(f"Chute 'sempre média': acurácia {chute:.3f}")

    print("\nBuscando os vinhos pelo código de barras (Open Food Facts + ficha técnica):")
    vinhos = buscar_codigos()
    linhas = []
    for codigo, descricao in CODIGOS.items():
        vinho = vinhos.get(codigo)
        linha = {"codigo": codigo, "vinho": descricao}
        if not vinho:
            linha["situacao"] = "não encontrado"
        else:
            linha.update({c: vinho.get(c) for c in COMUNS})
            linha["outros_dados"] = ", ".join(c for c in TODOS if c not in COMUNS and vinho.get(c) is not None) or "-"
            if vinho.get("tipo") is None:
                linha["situacao"] = "sem tipo (rosé/espumante?): não classifica"
            else:
                linha["situacao"] = "ok"
                linha["previsao_atual"] = prever(atual, TODOS, vinho)
                linha["previsao_novo"] = prever(novo, COMUNS, vinho)
        linhas.append(linha)
    codigos = pd.DataFrame(linhas)
    codigos.to_csv(PASTA / "comparar_atributos_codigos.csv", sep=";", decimal=",", index=False)
    print(codigos.to_string(index=False))


if __name__ == "__main__":
    main()
