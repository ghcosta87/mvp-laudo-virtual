// Prova Virtual - código usado pelas duas telas

// ---------- Animação de espera ----------
// Mostra a animação dentro de `elemento` (um botão, um aviso...). Guarda o conteúdo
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

// Evita que um texto vindo de fora (arquivo, API) injete HTML na página (XSS)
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

// Gera um arquivo para download a partir de um texto (ex.: CSV)
const baixarArquivo = (nome, conteudo, tipo = "text/csv;charset=utf-8") => {
    const url = URL.createObjectURL(new Blob(["\ufeff" + conteudo], { type: tipo }))
    const link = Object.assign(document.createElement("a"), { href: url, download: nome })
    link.click()
    URL.revokeObjectURL(url)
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
