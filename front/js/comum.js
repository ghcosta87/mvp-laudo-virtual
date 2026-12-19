// Prova Virtual - código usado por todas as telas

// ---------- Animação de espera ----------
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
    const elemento = toast
    elemento.classList.remove("sucesso", "erro")
    elemento.classList.add(tipo)
    toastMensagem.textContent = mensagem
    mdb.Toast.getOrCreateInstance(elemento, { delay: DURACAO_TOAST_MS }).show()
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

const temValor = (valor) => valor !== null && valor !== undefined

const formatarNumero = (valor) => String(valor).replace(".", ",")

// Nome do país em português a partir do código: "AR" -> "Argentina"
const nomesRegioes = new Intl.DisplayNames(["pt-BR"], { type: "region" })
const nomePais = (codigo) => {
    if (codigo === OUTROS) {
        return "Outro país"
    }
    try {
        return nomesRegioes.of(String(codigo).toUpperCase())
    } catch (erro) {
        return String(codigo)  // código que o navegador não conhece
    }
}

// Texto de uma característica para a tela: ("corpo", 4) -> "Encorpado", ("pais", "AR") -> "Argentina".
// Corpo e acidez estimados chegam quebrados (3,6): ficam com o texto do valor mais próximo.
const textoAtributo = (atributo, valor) => {
    const textos = {
        tipo: () => TIPOS_VINHO[valor] || valor,
        pais: () => nomePais(valor),
        uva: () => (valor === OUTROS ? "Outra uva" : valor),
        elaboracao: () => ELABORACOES[valor] || valor,
        alcool: () => `${formatarNumero(Math.round(valor * 10) / 10)}%`,
        corpo: () => CORPOS[Math.round(valor)] || valor,
        acidez: () => ACIDEZES[Math.round(valor)] || valor,
    }
    return String(textos[atributo] ? textos[atributo]() : valor)
}

// Selo da previsão do modelo: se a nota que o público tende a dar ao vinho fica acima ou abaixo da média
// (dataset X-Wines), com a confiança, se o algoritmo calcular
const htmlQualidade = (avaliacao, comDetalhe = true, rotulo = "") => {
    const faixa = FAIXAS[avaliacao.faixa]
    if (!faixa) {
        return '<span class="badge badge-sem-faixa">Sem classificação</span>'
    }
    const detalhe = comDetalhe ? ` (${faixa.detalhe})` : ""
    const confianca = temValor(avaliacao.confianca) ? ` · ${Math.round(avaliacao.confianca * 100)}%` : ""
    return `<span class="badge ${faixa.classe}" title="Previsão do modelo para a nota média do público">` +
        `${rotulo}${faixa.texto}${detalhe}${confianca}</span>`
}

// Nota do público (ex.: Vivino) encontrada na internet, ou null
const notaPublicoDe = (dados) => (temValor(dados.nota_publico)
    ? { nota: dados.nota_publico, escala: dados.nota_publico_escala, fonte: dados.nota_publico_fonte }
    : null)

// Selo da nota do público: "Público 3,9/5 · Vivino"
const htmlNotaPublico = (nota) => (nota
    ? `<span class="badge badge-publico" title="Nota média dada pelo público, encontrada na internet">` +
      `Público ${formatarNumero(nota.nota)}/${nota.escala} · ${escaparHtml(nota.fonte)}</span>`
    : '<span class="text-muted small">sem nota do público</span>')

const carregarFavoritos = () => JSON.parse(localStorage.getItem(CHAVE_FAVORITOS) || "[]")

const guardarFavoritos = (favoritos) => {
    localStorage.setItem(CHAVE_FAVORITOS, JSON.stringify(favoritos))
    const contador = contadorFavoritos
    if (contador) {
        contador.textContent = favoritos.length
    }
}

// Corte da média com uma casa, ou duas se precisar: 4 -> "4,0", 3.82 -> "3,82"
const formatarCorte = (valor) => {
    const arredondado = Math.round(valor * 100) / 100
    const casas = Number.isInteger(arredondado * 10) ? 1 : 2
    return formatarNumero(arredondado.toFixed(casas))
}

// Corte do modelo em uso: a média das notas dos vinhos do dataset (ex.: 3.82), vindo da API em /modelo
let corteModelo = null

// Classe da nota do público, com o mesmo corte do modelo: 4,3 de 5 -> "acima".
// Notas em outra escala (ex.: 92 de 100) são levadas para a escala de 1 a 5.
const faixaDaNota = (nota) => {
    if (!nota || corteModelo === null) {
        return null
    }
    const naEscalaDe5 = (nota.nota / nota.escala) * 5
    return naEscalaDe5 >= corteModelo ? "acima" : "abaixo"
}

// Detalhe de cada classe com o corte do modelo em uso (ex.: "nota ≥ 3,82")
const atualizarFaixas = (corte) => {
    corteModelo = corte
    const texto = formatarCorte(corte)
    FAIXAS.acima.detalhe = `nota ≥ ${texto}`
    FAIXAS.abaixo.detalhe = `nota < ${texto}`
}

// Rodapé com o modelo em uso. Devolve as informações (categorias que o modelo conhece, corte...)
const carregarInfoModelo = async () => {
    const elemento = infoModelo
    try {
        const info = await chamarApi("/modelo")
        atualizarFaixas(info.corte)
        const f1 = Math.round(info.metricas_teste.f1 * 100)
        const acuracia = Math.round(info.metricas_teste.acuracia * 100)
        elemento.textContent =
            `Modelo: ${info.algoritmo} treinado com o dataset ${info.dataset}, de notas de consumidores, ` +
            `que diz se o vinho tende a ficar acima ou abaixo da média das notas (${formatarCorte(info.corte)} de 5). ` +
            `No teste: acurácia ${acuracia}% e F1 macro ${f1}%.`
        return info
    } catch (erro) {
        mostrarToast("API fora do ar. Rode o back-end (python app.py).", "erro")
        return null
    }
}
