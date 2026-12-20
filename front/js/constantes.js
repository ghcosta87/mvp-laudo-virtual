// Laudo Virtual - constantes usadas pela página (carregado antes dos outros scripts)

// ---------- API e navegador ----------
const URL_API = "http://127.0.0.1:5000"
const DURACAO_TOAST_MS = 4000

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
        // A barra vai de vinhos leves (5%) até os fortificados, como o Porto (22%), e não só a faixa dos vinhos
        // verdes do treino (8% a 14,2%). Fora dessa faixa o laudo avisa que a previsão é menos confiável e, acima
        // de 17%, que o modelo passa a prever que o vinho não será bem recebido.
        barra: [5, 22],
        destaque: {
            titulo: "Álcool: a medida que mais pesa",
            texto: "Vem do açúcar da uva transformado na fermentação: uvas mais maduras dão vinhos com mais álcool, " +
                "mais corpo e aroma. É a medida mais ligada à nota (correlação +0,44).",
            dados: "Nos vinhos do dataset: até 9,5% de álcool, 41% foram bem recebidos; acima de 12,5%, 94%.",
            limite: "Mas a relação não cresce para sempre: acima de 17%, o modelo entende que o excesso de álcool " +
                "prejudica o vinho. Nos vinhos do teste, com 17% ainda 96% saem como bem recebidos; com 18%, 83%; " +
                "com 19%, 34%; com 20% ou mais, nenhum. Acima de 17% também estão os vinhos fortificados, como o " +
                "Porto (19% a 22%), que o modelo não conheceu.",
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
    sim: { titulo: "Tende a ser bem recebido", icone: "fa-circle-check", classe: "veredito-sim" },
    nao: { titulo: "Tende a não ser bem recebido", icone: "fa-circle-xmark", classe: "veredito-nao" },
}
