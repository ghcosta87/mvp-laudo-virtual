// Prova Virtual - constantes usadas pelas telas (carregado antes dos outros scripts)

// ---------- API e navegador ----------
const URL_API = "http://127.0.0.1:5000"
const CHAVE_FAVORITOS = "prova_virtual_favoritos"
const DURACAO_TOAST_MS = 4000

// ---------- Telas (subtítulo do cabeçalho de cada uma) ----------
const TELAS = {
    inicio: "Descubra se vale abrir a garrafa antes de abrir a garrafa.",
    comparar: "Compare um vinho que você já aprecia com outro que quer experimentar e descubra se vale abrir a garrafa.",
    procurar: "Procure vinhos por nome, uva ou região. O modelo classifica cada um em qualidade baixa, média ou alta.",
}

// ---------- Vinho e modelo ----------
const NOMES_CAMPOS = {
    tipo: "Tipo", alcool: "Álcool (% vol.)", acucar_residual: "Açúcar (g/L)",
    acidez_fixa: "Acidez total (g/L)", ph: "pH",
}

// Como cada faixa de qualidade aparece na tela
const FAIXAS = {
    alta: { texto: "Alta", detalhe: "nota ≥ 7", classe: "badge-alta" },
    media: { texto: "Média", detalhe: "nota 6", classe: "badge-media" },
    baixa: { texto: "Baixa", detalhe: "nota ≤ 5", classe: "badge-baixa" },
}

// Medidas mostradas no cartão da busca
const CAMPOS_DO_CARTAO = [
    { id: "alcool", texto: "Álcool", unidade: "%" },
    { id: "acucar_residual", texto: "Açúcar", unidade: " g/L" },
    { id: "acidez_fixa", texto: "Acidez", unidade: " g/L" },
    { id: "ph", texto: "pH", unidade: "" },
]

// Os dois lados da comparação
const LADOS = {
    apreciado: "Vinho que eu aprecio",
    experimentar: "Vinho que quero experimentar",
}

// Medidas que o modelo usa: as que as fichas técnicas costumam publicar (todas opcionais)
const CAMPOS_MEDIDAS = [
    { id: "alcool", rotulo: "Álcool (% vol.)", passo: 0.1 },
    { id: "acucar_residual", rotulo: "Açúcar (g/L)", passo: 0.1 },
    { id: "acidez_fixa", rotulo: "Acidez total (g/L)", passo: 0.1 },
    { id: "ph", rotulo: "pH", passo: 0.01 },
]
const CAMPOS_NUMERICOS = CAMPOS_MEDIDAS.map(c => c.id)
// O álcool está no rótulo; estas três vêm da ficha técnica do produtor
const CAMPOS_FICHA = ["acucar_residual", "acidez_fixa", "ph"]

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
        "Procurando a ficha técnica do vinho", "Conferindo os dados de laboratório", "Quase lá"],
    rotulo: ["Enviando a foto", "Lendo o rótulo", "Identificando o vinho", "Procurando a ficha técnica",
        "Conferindo os dados de laboratório", "Quase lá"],
    ficha: ["Procurando a ficha técnica do vinho", "Abrindo as páginas encontradas",
        "Conferindo os dados de laboratório", "Convertendo as unidades", "Quase lá"],
    comparar: ["Analisando os dois vinhos", "Estimando os dados que faltam", "Calculando a semelhança",
        "Preparando o veredito"],
    busca: ["Procurando no Open Food Facts", "Pesquisando vinhos na internet", "Lendo as fichas técnicas",
        "Juntando os resultados", "Classificando com o modelo", "Organizando a lista"],
}
const INTERVALO_ESPERA_MS = 1800
