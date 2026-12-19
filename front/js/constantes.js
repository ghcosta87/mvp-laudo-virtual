// Prova Virtual - constantes usadas pelas telas (carregado antes dos outros scripts)

// ---------- API e navegador ----------
const URL_API = "http://127.0.0.1:5000"
const CHAVE_FAVORITOS = "prova_virtual_favoritos"
const DURACAO_TOAST_MS = 4000

// ---------- Telas (subtítulo do cabeçalho de cada uma) ----------
const TELAS = {
    inicio: "Descubra se vale abrir a garrafa antes de abrir a garrafa.",
    avaliar: "Informe um vinho e o modelo de machine learning prevê a nota que o público tende a dar a ele.",
    comparar: "Compare um vinho que você já aprecia com outro que quer experimentar e descubra se vale abrir a garrafa.",
    procurar: "Procure vinhos por tipo, nome, uva ou região. O modelo diz se cada um tende a ficar acima ou abaixo da média.",
}

// ---------- Vinho e modelo ----------
// Os valores (tinto, AR, 4...) são os que o modelo usa; os textos são os que aparecem na tela
const NOMES_CAMPOS = {
    tipo: "Tipo", pais: "País", uva: "Uva", elaboracao: "Elaboração",
    alcool: "Álcool (% vol.)", corpo: "Corpo", acidez: "Acidez",
}
const TIPOS_VINHO = {
    tinto: "Tinto", branco: "Branco", rose: "Rosé", espumante: "Espumante",
    sobremesa: "Sobremesa", fortificado: "Fortificado (ex.: Porto)",
}
const CORPOS = { 1: "Muito leve", 2: "Leve", 3: "Médio", 4: "Encorpado", 5: "Muito encorpado" }
const ACIDEZES = { 1: "Baixa", 2: "Média", 3: "Alta" }
const ELABORACOES = { varietal: "Varietal (uma uva)", blend: "Blend (corte de uvas)" }
const OUTROS = "outros"  // país ou uva que o modelo não conhece

// Como cada classe do modelo aparece na tela (o detalhe usa o corte que vem da API, em /modelo)
const FAIXAS = {
    acima: { texto: "Acima da média", detalhe: "nota ≥ 3,82", classe: "badge-acima" },
    abaixo: { texto: "Abaixo da média", detalhe: "nota < 3,82", classe: "badge-abaixo" },
}

// Busca sem texto digitado: o que procurar para cada tipo escolhido ("" = Todos)
const TERMOS_TIPO = {
    "": "vinho",
    tinto: "vinho tinto",
    branco: "vinho branco",
    rose: "vinho rosé",
    espumante: "espumante",
    sobremesa: "vinho de sobremesa",
    fortificado: "vinho do porto",
}

// Características mostradas no cartão da busca (o país aparece junto do produtor)
const CAMPOS_DO_CARTAO = ["uva", "alcool", "corpo", "acidez"]

// Telas em que a câmera pode ficar ligada (código de barras e foto do rótulo)
const TELAS_COM_CAMERA = ["avaliar", "comparar"]

// Os dois lados da comparação
const LADOS = {
    apreciado: "Vinho que eu aprecio",
    experimentar: "Vinho que quero experimentar",
}

// Todos os formulários de vinho da página: os dois da comparação e o da tela "Esse vinho é bom?".
// A chave é o prefixo dos campos (avaliar-tipo, apreciado-tipo...); o texto aparece na área da câmera.
const FORMULARIOS = {
    avaliar: "Esse vinho é bom?",
    ...LADOS,
}
const FORMULARIO_AVALIAR = "avaliar"

// Resposta da tela "Esse vinho é bom?" para cada classe prevista pelo modelo
const RESPOSTAS_FAIXA = {
    acima: { emoji: "🍷😍", titulo: "Sim! O público tende a avaliar esse vinho acima da média." },
    abaixo: { emoji: "🍷😕", titulo: "Provavelmente não: o público tende a avaliar esse vinho abaixo da média." },
}

// Campos do formulário de cada vinho, além do nome e do tipo (todos opcionais).
// "lista": as opções de um <select>; país e uva vêm da API (valores que o modelo conhece).
const CAMPOS_FORMULARIO = [
    { id: "pais", rotulo: "País" },
    { id: "uva", rotulo: "Uva principal" },
    { id: "elaboracao", rotulo: "Elaboração", lista: ELABORACOES },
    { id: "alcool", rotulo: "Álcool (% vol.)", passo: 0.1 },
    { id: "corpo", rotulo: "Corpo", lista: CORPOS },
    { id: "acidez", rotulo: "Acidez", lista: ACIDEZES },
]
const CAMPOS_VINHO = CAMPOS_FORMULARIO.map(c => c.id)
// Números (o modelo estima quando faltam); os outros são categorias
const CAMPOS_NUMERICOS = ["alcool", "corpo", "acidez"]
// Só a ficha do vinho na internet costuma trazer corpo e acidez
const CAMPOS_SO_DA_FICHA = ["corpo", "acidez"]

const VEREDITOS = {
    vai_gostar: "🍷😍",
    vale_arriscar: "🍷🤔",
    talvez: "🍷🙂",
    nao_e_pra_voce: "🍷🙅",
}

// ---------- Animação de espera ----------
// Enquanto a API trabalha, as frases vão se trocando (com reticências animadas),
// para o usuário ver que algo está acontecendo. Depois da última, volta para a segunda.
const MENSAGENS_ESPERA = {
    codigo: ["Lendo o código de barras", "Procurando no Open Food Facts", "Pesquisando o código na internet",
        "Procurando a ficha do vinho", "Conferindo as características", "Quase lá"],
    rotulo: ["Enviando a foto", "Lendo o rótulo", "Identificando o vinho", "Procurando a ficha do vinho",
        "Conferindo as características", "Quase lá"],
    ficha: ["Procurando a ficha do vinho", "Abrindo as páginas encontradas",
        "Conferindo as características", "Quase lá"],
    avaliar: ["Enviando os dados do vinho", "Estimando os dados que faltam", "Rodando o modelo",
        "Preparando a resposta"],
    comparar: ["Analisando os dois vinhos", "Estimando os dados que faltam", "Calculando a semelhança",
        "Preparando o veredito"],
    busca: ["Procurando no Open Food Facts", "Pesquisando vinhos na internet", "Lendo as fichas dos vinhos",
        "Juntando os resultados", "Classificando com o modelo", "Organizando a lista"],
}
const INTERVALO_ESPERA_MS = 1800
