// Laudo Virtual - funções de apoio (API, formatação e mensagens)

const mostrarToast = (mensagem, tipo = "sucesso") => {
    toast.classList.remove("sucesso", "erro")
    toast.classList.add(tipo)
    toastMensagem.textContent = mensagem
    mdb.Toast.getOrCreateInstance(toast, { delay: DURACAO_TOAST_MS }).show()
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

// POST com corpo JSON
const enviarJson = (caminho, corpo) => chamarApi(caminho, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corpo),
})

// Evita que um texto vindo de fora (API, campo digitado) injete HTML na página (XSS)
const escaparHtml = (texto) => {
    const div = document.createElement("div")
    div.textContent = texto
    return div.innerHTML
}

// Número no formato brasileiro, sem casas a mais: 0.9935 -> "0,9935", 12 -> "12"
const formatarNumero = (valor) => Number(valor).toLocaleString("pt-BR", { maximumFractionDigits: 5 })

// Nome da medida para a tela: "acidez_volatil" -> "Acidez volátil (g/L)"
const nomeMedida = (medida) => {
    const campo = CAMPOS[medida]
    if (!campo) {
        return medida
    }
    return campo.unidade ? `${campo.rotulo} (${campo.unidade})` : campo.rotulo
}

// Troca o nome técnico das medidas pelos da tela nos avisos da API ("alcool: 15.5 está fora..." -> "Álcool (% vol.): ...")
const traduzirAviso = (aviso) => {
    const [medida, ...resto] = aviso.split(": ")
    return CAMPOS[medida] ? `${nomeMedida(medida)}: ${resto.join(": ")}` : aviso
}

// Informações do modelo em uso (vindas de /modelo): o rodapé e as faixas dos campos usam
let infoDoModelo = null

const carregarInfoModelo = async () => {
    try {
        infoDoModelo = await chamarApi("/modelo")
        const { metricas_teste: m, nota_corte: corte } = infoDoModelo
        infoModelo.textContent =
            `Modelo: ${infoDoModelo.algoritmo} treinado com o dataset ${infoDoModelo.dataset} ` +
            `(vinhos verdes portugueses avaliados por especialistas). Bem recebido = nota ≥ ${corte}. ` +
            `No teste: acurácia ${Math.round(m.acuracia * 100)}% e F1 macro ${Math.round(m.f1 * 100)}%.`
        return infoDoModelo
    } catch (erro) {
        mostrarToast("API fora do ar. Rode o back-end (python app.py).", "erro")
        return null
    }
}
