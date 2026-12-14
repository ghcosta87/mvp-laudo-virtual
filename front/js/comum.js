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

// Como cada faixa de qualidade aparece na tela
const FAIXAS = {
    alta: { texto: "Alta", detalhe: "nota ≥ 7", classe: "badge-alta" },
    media: { texto: "Média", detalhe: "nota 6", classe: "badge-media" },
    baixa: { texto: "Baixa", detalhe: "nota ≤ 5", classe: "badge-baixa" },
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

// Mostra a animação dentro de `elemento` (um aviso, um botão...). Guarda o conteúdo
// original e devolve uma função que para a animação e o restaura.
const iniciarEspera = (elemento, mensagens) => {
    pararEspera(elemento)
    const original = elemento.innerHTML
    elemento.innerHTML = '<span class="espera"><span class="spinner-border spinner-border-sm me-2" role="status"></span>' +
        '<span class="espera-texto" aria-live="polite"></span></span>'
    const texto = elemento.querySelector(".espera-texto")
    let indice = 0
    const trocar = () => {
        texto.textContent = mensagens[indice]
        texto.classList.remove("espera-troca")
        void texto.offsetWidth  // reinicia a animação de entrada do texto
        texto.classList.add("espera-troca")
        indice = indice + 1 < mensagens.length ? indice + 1 : Math.min(1, mensagens.length - 1)
    }
    trocar()
    const relogio = setInterval(trocar, INTERVALO_ESPERA_MS)
    elemento.pararEspera = () => {
        clearInterval(relogio)
        elemento.pararEspera = null
        elemento.innerHTML = original
    }
    return elemento.pararEspera
}

// Para a animação de um elemento, se houver uma rodando
const pararEspera = (elemento) => {
    if (elemento && elemento.pararEspera) {
        elemento.pararEspera()
    }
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
        elemento.textContent =
            `Modelo: ${info.algoritmo} treinado com o dataset Wine Quality (UCI), ` +
            "que classifica em 3 faixas (baixa, média e alta). " +
            `No teste: acurácia ${acuracia}% e F1 macro ${f1}%.`
        return info
    } catch (erro) {
        mostrarToast("API fora do ar. Rode o back-end (python app.py).", "erro")
        return null
    }
}
