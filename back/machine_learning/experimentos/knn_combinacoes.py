"""Testa cada combinação do KNN individualmente (sem GridSearch), igual ao notebook:
dataset sem duplicatas, holdout 80/20 estratificado (SEED 7), validação cruzada 10-fold."""
import itertools, warnings
warnings.filterwarnings("ignore")
import pandas as pd
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_validate, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

SEED = 7
d = "/home/gabriel/pos/mvp2/back/machine_learning/data/"
tinto = pd.read_csv(d + "winequality-red.csv", sep=";"); tinto["tipo"] = 1
branco = pd.read_csv(d + "winequality-white.csv", sep=";"); branco["tipo"] = 0
ds = pd.concat([tinto, branco], ignore_index=True)
ds.columns = ["acidez_fixa", "acidez_volatil", "acido_citrico", "acucar_residual", "cloretos", "so2_livre",
              "so2_total", "densidade", "ph", "sulfatos", "alcool", "qualidade", "tipo"]
ds["alta_qualidade"] = (ds["qualidade"] >= 7).astype(int)
ds = ds.drop_duplicates().reset_index(drop=True)
ATR = ["acidez_fixa", "acidez_volatil", "acido_citrico", "acucar_residual", "cloretos", "so2_livre",
       "so2_total", "densidade", "ph", "sulfatos", "alcool", "tipo"]
X, y = ds[ATR], ds["alta_qualidade"]
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.20, shuffle=True, random_state=SEED, stratify=y)
kfold = StratifiedKFold(n_splits=10, shuffle=True, random_state=SEED)

VISOES = {"orig": [], "padr": [("StandardScaler", StandardScaler())], "norm": [("MinMaxScaler", MinMaxScaler())]}
VIZINHOS = [1, 3, 4, 7, 9]
METRICAS = ["euclidean", "manhattan"]
PESOS = ["uniform", "distance"]
scoring = {"acuracia": "accuracy", "precisao": "precision", "recall": "recall", "f1": "f1"}

linhas = []
for visao, k, metrica, peso in itertools.product(VISOES, VIZINHOS, METRICAS, PESOS):
    pipe = Pipeline(VISOES[visao] + [("KNN", KNeighborsClassifier(n_neighbors=k, metric=metrica, weights=peso))])
    cv = cross_validate(pipe, Xtr, ytr, cv=kfold, scoring=scoring, n_jobs=-1)
    pipe.fit(Xtr, ytr); p = pipe.predict(Xte)
    linhas.append({
        "visao": visao, "n_neighbors": k, "metric": metrica, "weights": peso,
        "cv_f1_media": cv["test_f1"].mean(), "cv_f1_desvio": cv["test_f1"].std(),
        "cv_acuracia": cv["test_acuracia"].mean(), "cv_precisao": cv["test_precisao"].mean(),
        "cv_recall": cv["test_recall"].mean(),
        "teste_acuracia": accuracy_score(yte, p), "teste_precisao": precision_score(yte, p),
        "teste_recall": recall_score(yte, p), "teste_f1": f1_score(yte, p),
    })
res = pd.DataFrame(linhas).sort_values("cv_f1_media", ascending=False).reset_index(drop=True)
res.insert(0, "posicao", range(1, len(res) + 1))
num = res.select_dtypes("float").columns
res[num] = res[num].round(4)
saida = "/home/gabriel/pos/mvp2/back/machine_learning/experimentos/knn_combinacoes.csv"
res.to_csv(saida, index=False, sep=";", decimal=",")
print(f"{len(res)} combinações salvas em {saida}\n")
print(res.to_string(index=False))

# Conferência: o GridSearch acha a mesma combinação vencedora?
print("\n--- Conferência com GridSearchCV (mesma grade, visão padr) ---")
grade = {"KNN__n_neighbors": VIZINHOS, "KNN__metric": METRICAS, "KNN__weights": PESOS}
for visao in VISOES:
    g = GridSearchCV(Pipeline(VISOES[visao] + [("KNN", KNeighborsClassifier())]), grade, scoring="f1", cv=kfold, n_jobs=-1).fit(Xtr, ytr)
    melhor = res[res.visao == visao].iloc[0]
    print(f"{visao}: GridSearch {g.best_score_:.4f} {g.best_params_} | individual {melhor.cv_f1_media:.4f} "
          f"k={melhor.n_neighbors} {melhor.metric} {melhor.weights}")
