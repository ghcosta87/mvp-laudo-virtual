// Prova Virtual - código usado por todas as páginas

const URL_API = "http://127.0.0.1:5000"
const CHAVE_FAVORITOS = "prova_virtual_favoritos"
// Vinho escolhido em "Procurar vinhos" para abrir já preenchido na comparação
const CHAVE_PARA_COMPARAR = "prova_virtual_para_comparar"

const NOMES_CAMPOS = {
    tipo: "Tipo", alcool: "Álcool (% vol.)", acucar_residual: "Açúcar (g/L)",
    acidez_fixa: "Acidez fixa", acidez_volatil: "Acidez volátil", acido_citrico: "Ácido cítrico",
    cloretos: "Cloretos", so2_livre: "SO₂ livre", so2_total: "SO₂ total", densidade: "Densidade",
    ph: "pH", sulfatos: "Sulfatos",
}

// Como cada faixa de qualidade aparece na tela. "comum" é do modelo antigo (binário).
const FAIXAS = {
    alta: { texto: "Alta", detalhe: "nota ≥ 7", classe: "badge-alta" },
    media: { texto: "Média", detalhe: "nota 6", classe: "badge-media" },
    baixa: { texto: "Baixa", detalhe: "nota ≤ 5", classe: "badge-baixa" },
    comum: { texto: "Comum", detalhe: "nota ≤ 6", classe: "badge-comum" },
}

const mostrarToast = (mensagem, tipo = "sucesso") => {
    const elemento = document.getElementById("toast")
    elemento.classList.remove("sucesso", "erro")
    elemento.classList.add(tipo)
    document.getElementById("toast-mensagem").textContent = mensagem
    mdb.Toast.getOrCreateInstance(elemento, { delay: 4000 }).show()
}

// Chamada à API que já trata o JSON de erro do back-end
const chamarApi = async (caminho, opcoes = {}) => {
    const resposta = await fetch(URL_API + caminho, opcoes)
    const dados = await resposta.json()
    if (!resposta.ok) {
        throw new Error(dados.error || "Dados inválidos. Confira os campos.")
    }
    return dados
}

// Evita que um nome vindo de fora (API, rótulo) injete HTML na página (XSS)
const escaparHtml = (texto) => {
    const div = document.createElement("div")
    div.textContent = texto
    return div.innerHTML
}

// Selo da faixa de qualidade prevista pelo modelo (com a confiança, se houver)
const htmlQualidade = (avaliacao, comDetalhe = true) => {
    const faixa = FAIXAS[avaliacao.faixa]
    if (!faixa) {
        return '<span class="badge badge-sem-faixa">Sem classificação</span>'
    }
    const detalhe = comDetalhe ? ` (${faixa.detalhe})` : ""
    const confianca = avaliacao.confianca !== null && avaliacao.confianca !== undefined
        ? ` · ${Math.round(avaliacao.confianca * 100)}%` : ""
    return `<span class="badge ${faixa.classe}">${faixa.texto}${detalhe}${confianca}</span>`
}

const carregarFavoritos = () => JSON.parse(localStorage.getItem(CHAVE_FAVORITOS) || "[]")

const guardarFavoritos = (favoritos) => {
    localStorage.setItem(CHAVE_FAVORITOS, JSON.stringify(favoritos))
    const contador = document.getElementById("contador-favoritos")
    if (contador) {
        contador.textContent = favoritos.length
    }
}

// Rodapé com o modelo em uso (aparece nas páginas que têm #info-modelo)
const carregarInfoModelo = async () => {
    const elemento = document.getElementById("info-modelo")
    try {
        const info = await chamarApi("/modelo")
        if (!elemento) {
            return info
        }
        const f1 = Math.round(info.metricas_teste.f1 * 100)
        const acuracia = Math.round(info.metricas_teste.acuracia * 100)
        const tresFaixas = info.classes.length > 2
        elemento.textContent =
            `Modelo: ${info.algoritmo} treinado com o dataset Wine Quality (UCI), ` +
            (tresFaixas ? "que classifica em 3 faixas (baixa, média e alta). " : "que separa alta qualidade de comum. ") +
            `No teste: acurácia ${acuracia}% e F1${tresFaixas ? " macro" : ""} ${f1}%.`
        return info
    } catch (erro) {
        mostrarToast("API fora do ar. Rode o back-end (python app.py).", "erro")
        return null
    }
}
