// Laudo Virtual - constantes usadas pelas telas (carregado antes dos outros scripts)

// ---------- API e navegador ----------
const URL_API = "http://127.0.0.1:5000"
const DURACAO_TOAST_MS = 4000
const INTERVALO_ESPERA_MS = 1800

// ---------- Telas da página única (#analise e #lote) ----------
const TELAS = ["analise", "lote"]

// ---------- Medidas da análise de laboratório ----------
// Na mesma ordem e com os mesmos nomes do notebook e da API. `passo` é o incremento do campo numérico.
// `destaque`: as medidas que mais pesam na nota (notebook, seção 3.2) ficam em negrito e mostram esta explicação
// ao passar o mouse.
const CAMPOS = {
    acidez_fixa: { rotulo: "Acidez fixa", unidade: "g/L", passo: 0.1, grupo: "acidez" },
    acidez_volatil: {
        rotulo: "Acidez volátil", unidade: "g/L", passo: 0.01, grupo: "acidez",
        destaque: {
            titulo: "Acidez volátil: o “gosto de vinagre”",
            texto: "É quase toda ácido acético, produzido por bactérias ou pelo contato com o ar durante a produção. " +
                "Em excesso, deixa cheiro e gosto de vinagre, que os provadores tratam como defeito. É a acidez que " +
                "mais derruba a nota (correlação −0,27).",
            dados: "Nos vinhos do dataset: até 0,2 g/L, 81% foram bem recebidos; acima de 0,6 g/L, só 33%.",
        },
    },
    acido_citrico: { rotulo: "Ácido cítrico", unidade: "g/L", passo: 0.01, grupo: "acidez" },
    ph: { rotulo: "pH", unidade: "", passo: 0.01, grupo: "acidez" },
    acucar_residual: { rotulo: "Açúcar residual", unidade: "g/L", passo: 0.1, grupo: "corpo" },
    alcool: {
        rotulo: "Álcool", unidade: "% vol.", passo: 0.1, grupo: "corpo",
        // A barra cobre os vinhos de mesa em geral (5% a 17%), não só a faixa dos vinhos verdes do treino (8% a 14,2%).
        // Fora da faixa do treino o modelo ainda prevê, e o laudo avisa que a previsão é menos confiável.
        barra: [5, 17],
        destaque: {
            titulo: "Álcool: a medida que mais pesa",
            texto: "Vem do açúcar da uva transformado na fermentação: uvas mais maduras dão vinhos com mais álcool, " +
                "mais corpo e aroma. É a medida mais ligada à nota (correlação +0,44).",
            dados: "Nos vinhos do dataset: até 9,5% de álcool, 41% foram bem recebidos; acima de 12,5%, 94%.",
        },
    },
    densidade: { rotulo: "Densidade", unidade: "g/cm³", passo: 0.0001, grupo: "corpo" },
    so2_livre: { rotulo: "SO₂ livre", unidade: "mg/L", passo: 1, grupo: "conservantes" },
    so2_total: { rotulo: "SO₂ total", unidade: "mg/L", passo: 1, grupo: "conservantes" },
    sulfatos: { rotulo: "Sulfatos", unidade: "g/L", passo: 0.01, grupo: "conservantes" },
    cloretos: { rotulo: "Cloretos", unidade: "g/L", passo: 0.001, grupo: "conservantes" },
}
const GRUPOS = {
    acidez: "Acidez",
    corpo: "Açúcar, álcool e densidade",
    conservantes: "Conservantes e sais",
}
const MEDIDAS = Object.keys(CAMPOS)

// Amostras reais do conjunto de teste (o modelo acerta as duas): um tinto bem recebido e um branco que não foi
const EXEMPLOS = {
    tinto: {
        acidez_fixa: 7.6, acidez_volatil: 0.31, acido_citrico: 0.34, ph: 3.22, acucar_residual: 2.5,
        alcool: 12.5, densidade: 0.99356, so2_livre: 26, so2_total: 35, sulfatos: 0.59, cloretos: 0.082,
    },
    branco: {
        acidez_fixa: 6.8, acidez_volatil: 0.26, acido_citrico: 0.4, ph: 3.2, acucar_residual: 7.5,
        alcool: 9.3, densidade: 0.99583, so2_livre: 45, so2_total: 179, sulfatos: 0.49, cloretos: 0.046,
    },
}

// ---------- Respostas do modelo ----------
const CLASSES = {
    sim: { titulo: "Tende a ser bem recebido", curto: "Bem recebido", icone: "fa-circle-check", classe: "veredito-sim" },
    nao: { titulo: "Tende a não ser bem recebido", curto: "Não bem recebido", icone: "fa-circle-xmark", classe: "veredito-nao" },
}

// ---------- Arquivo CSV (análise em lote) ----------
// Nomes de coluna aceitos (em minúsculas) -> nome usado pela API
const COLUNAS_CSV = {
    "fixed acidity": "acidez_fixa", "volatile acidity": "acidez_volatil", "citric acid": "acido_citrico",
    "residual sugar": "acucar_residual", "chlorides": "cloretos", "free sulfur dioxide": "so2_livre",
    "total sulfur dioxide": "so2_total", "density": "densidade", "ph": "ph", "sulphates": "sulfatos",
    "alcohol": "alcool", "quality": "qualidade", "qualidade": "qualidade", "tipo": "tipo", "type": "tipo",
    "identificacao": "identificacao", "id": "identificacao", "amostra": "identificacao",
    ...Object.fromEntries(MEDIDAS.map(m => [m, m])),
}
const TIPOS_CSV = { tinto: "tinto", red: "tinto", "1": "tinto", branco: "branco", white: "branco", "0": "branco" }
// Valores usados só se a API não responder /modelo (ela informa os do modelo em uso)
const NOTA_CORTE_PADRAO = 6
const MAX_AMOSTRAS_PADRAO = 5000
const LINHAS_TABELA_LOTE = 500  // a tela mostra até aqui; o CSV baixado tem todas

const MENSAGENS_ESPERA_LOTE = ["Lendo o arquivo", "Enviando as amostras", "Rodando o modelo", "Montando a tabela"]
