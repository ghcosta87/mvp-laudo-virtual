// Prova Virtual - tela "Procurar vinhos" (usa js/comum.js)
//
// A API faz a busca uma vez (Open Food Facts + internet) e classifica cada vinho com o modelo.
// Filtros e ordenação rodam aqui no navegador: mudar um filtro não gasta outra busca.

const CHAVE_ULTIMA_BUSCA = "prova_virtual_ultima_busca"

// Medidas que o modelo usa (fora o tipo). Serve para contar quantos dados são reais.
const ATRIBUTOS_NUMERICOS = ["alcool", "acucar_residual", "acidez_fixa", "ph"]
// As que vêm da ficha técnica (o álcool costuma estar no rótulo)
const ATRIBUTOS_FICHA = ["acucar_residual", "acidez_fixa", "ph"]

let resultado = null  // última resposta da API (/vinhos/busca)

const temValor = (valor) => valor !== null && valor !== undefined

// Quantos atributos do vinho vieram da fonte (o resto o modelo estima)
const contarDadosReais = (vinho) => ATRIBUTOS_NUMERICOS.filter(a => temValor(vinho[a])).length
const temLaboratorio = (vinho) => ATRIBUTOS_FICHA.some(a => temValor(vinho[a]))

const formatarNumero = (valor) => String(valor).replace(".", ",")

const nomeComSafra = (vinho) => {
    const safra = vinho.safra && !vinho.nome.includes(String(vinho.safra)) ? ` ${vinho.safra}` : ""
    return `${vinho.nome}${safra}`.slice(0, 120)
}


// ---------- Busca ----------

const procurar = async (termo) => {
    termo = termo.trim()
    if (termo.length < 2) {
        mostrarToast("Digite pelo menos 2 letras.", "erro")
        return
    }
    const botao = document.getElementById("btn-procurar")
    botao.disabled = true
    document.getElementById("carregando").classList.remove("d-none")
    iniciarEspera(document.getElementById("carregando-texto"), MENSAGENS_ESPERA.busca)
    document.getElementById("vazio").classList.add("d-none")
    document.getElementById("painel-filtros").classList.add("d-none")
    document.getElementById("resultados").innerHTML = ""
    document.getElementById("avisos").innerHTML = ""
    document.getElementById("fontes").textContent = ""

    try {
        resultado = await chamarApi(`/vinhos/busca?termo=${encodeURIComponent(termo)}`)
        sessionStorage.setItem(CHAVE_ULTIMA_BUSCA, JSON.stringify(resultado))
        // Deixa o termo no endereço: dá para voltar, recarregar ou compartilhar a busca
        history.replaceState(null, "", `?termo=${encodeURIComponent(termo)}`)
        mostrarResultado()
    } catch (erro) {
        mostrarToast(erro.message || "Erro na busca.", "erro")
        document.getElementById("vazio").classList.remove("d-none")
    } finally {
        botao.disabled = false
        document.getElementById("carregando").classList.add("d-none")
        pararEspera(document.getElementById("carregando-texto"))
    }
}


// ---------- Filtros e ordenação ----------

// Botões de qualidade: Alta, Média, Baixa e "Sem classificação"
const montarFiltroFaixas = (faixas) => {
    const container = document.getElementById("filtro-faixas")
    container.innerHTML = ""
    const opcoes = [...faixas].reverse().map(f => ({ valor: f, texto: FAIXAS[f]?.texto || f }))
    opcoes.push({ valor: "sem", texto: "Sem classificação" })
    opcoes.forEach(opcao => {
        const id = `faixa-${opcao.valor}`
        const input = document.createElement("input")
        Object.assign(input, { type: "checkbox", className: "btn-check filtro-faixa", id, value: opcao.valor, checked: true })
        const label = document.createElement("label")
        label.className = "btn btn-outline-vinho btn-sm"
        label.htmlFor = id
        label.textContent = opcao.texto
        container.append(input, label)
    })
}

const lerFiltros = () => ({
    faixas: [...document.querySelectorAll(".filtro-faixa:checked")].map(el => el.value),
    tipo: document.querySelector("input[name=filtro-tipo]:checked").value,
    fonte: document.getElementById("filtro-fonte").value,
    soLaboratorio: document.getElementById("filtro-laboratorio").checked,
    ordem: document.getElementById("ordenar").value,
})

const passaNosFiltros = (vinho, filtros) => {
    if (!filtros.faixas.includes(vinho.faixa || "sem")) {
        return false
    }
    if (filtros.tipo !== "" && vinho.tipo !== Number(filtros.tipo)) {
        return false
    }
    if (filtros.fonte && vinho.fonte !== filtros.fonte) {
        return false
    }
    return !filtros.soLaboratorio || temLaboratorio(vinho)
}

// Compara números deixando os vazios sempre no fim, em qualquer direção
const compararNumeros = (a, b, direcao) => {
    if (!temValor(a) && !temValor(b)) return 0
    if (!temValor(a)) return 1
    if (!temValor(b)) return -1
    return (a - b) * direcao
}

const ordenar = (vinhos, ordem) => {
    const posicaoFaixa = (vinho) => (vinho.faixa ? resultado.faixas.indexOf(vinho.faixa) : null)
    const porNome = (a, b) => a.nome.localeCompare(b.nome, "pt-BR", { sensitivity: "base" })
    const regras = {
        "qualidade": (a, b) => compararNumeros(posicaoFaixa(a), posicaoFaixa(b), -1)
            || compararNumeros(a.confianca, b.confianca, -1) || porNome(a, b),
        "safra-desc": (a, b) => compararNumeros(a.safra, b.safra, -1) || porNome(a, b),
        "safra-asc": (a, b) => compararNumeros(a.safra, b.safra, 1) || porNome(a, b),
        "nome-asc": porNome,
        "nome-desc": (a, b) => porNome(b, a),
        "alcool-desc": (a, b) => compararNumeros(a.alcool, b.alcool, -1) || porNome(a, b),
        "alcool-asc": (a, b) => compararNumeros(a.alcool, b.alcool, 1) || porNome(a, b),
        "dados-desc": (a, b) => contarDadosReais(b) - contarDadosReais(a) || porNome(a, b),
    }
    return [...vinhos].sort(regras[ordem] || regras.qualidade)
}


// ---------- Exibição ----------

// Link do atalho "Comprar": a página oficial/loja que a busca encontrou ou,
// se não houver, uma pesquisa do Google já com nome, produtor e safra do vinho.
const linkCompra = (vinho) => {
    // Só https e sem aspas/espaços/<>: o endereço entra num atributo href (evita XSS)
    if (typeof vinho.url_compra === "string" && /^https:\/\/[^\s"'<>]+$/.test(vinho.url_compra)) {
        return { url: vinho.url_compra, oficial: true }
    }
    const termos = [nomeComSafra(vinho), vinho.produtor, "vinho comprar"].filter(Boolean).join(" ")
    return { url: `https://www.google.com/search?q=${encodeURIComponent(termos)}`, oficial: false }
}

const htmlCartao = (vinho) => {
    const detalhes = [vinho.produtor, vinho.pais, vinho.safra].filter(temValor).map(escaparHtml).join(" · ")
    const tipo = vinho.tipo === 1 ? "Tinto" : vinho.tipo === 0 ? "Branco" : "Tipo desconhecido"
    const fonte = vinho.fonte === "Open Food Facts" ? "Open Food Facts" : "Internet"

    const dados = []
    if (temValor(vinho.alcool)) dados.push(`Álcool ${formatarNumero(vinho.alcool)}%`)
    if (temValor(vinho.acucar_residual)) {
        dados.push(`Açúcar ${formatarNumero(vinho.acucar_residual)} g/L`)
    } else if (vinho.classificacao_acucar) {
        // sem o número, o modelo usa o valor típico da classificação do rótulo
        dados.push(`${escaparHtml(vinho.classificacao_acucar)} (açúcar pela classificação)`)
    }
    if (temValor(vinho.acidez_fixa)) dados.push(`Acidez ${formatarNumero(vinho.acidez_fixa)} g/L`)
    if (temValor(vinho.ph)) dados.push(`pH ${formatarNumero(vinho.ph)}`)

    const compra = linkCompra(vinho)
    const tituloCompra = compra.oficial
        ? "Abrir a página do vinho encontrada na busca"
        : "Pesquisar onde comprar no Google"

    const reais = contarDadosReais(vinho)
    let explicacao = `${reais} de ${ATRIBUTOS_NUMERICOS.length} dados publicados; o modelo estimou o resto.`
    if (vinho.faixa && !temValor(vinho.alcool)) {
        explicacao = "Sem o teor alcoólico: classificado só pelo tipo, resultado pouco confiável."
    }
    explicacao = vinho.faixa
        ? explicacao
        : escaparHtml(vinho.motivo || "O modelo não classificou este vinho.")

    return `
        <div class="col-md-6 col-xl-4">
            <article class="card h-100 shadow-1 card-resultado faixa-${escaparHtml(vinho.faixa || "sem")}">
                <div class="card-body d-flex flex-column">
                    <div class="d-flex align-items-start gap-2 mb-2">
                        <div class="d-flex flex-wrap gap-1 flex-grow-1">
                            ${htmlQualidade(vinho, false)}
                            <span class="badge badge-tipo">${tipo}</span>
                            <span class="badge badge-fonte">${fonte}</span>
                        </div>
                        <a class="btn btn-outline-vinho btn-sm btn-comprar text-nowrap" href="${escaparHtml(compra.url)}"
                            target="_blank" rel="noopener noreferrer" title="${tituloCompra}">
                            <i class="fas ${compra.oficial ? "fa-cart-shopping" : "fa-magnifying-glass"} me-1"></i>Comprar
                        </a>
                    </div>
                    <h2 class="h6 mb-1">${escaparHtml(vinho.nome)}</h2>
                    <p class="small text-muted mb-2">${detalhes || "&nbsp;"}</p>
                    <p class="small mb-1">${dados.join(" · ") || '<span class="text-muted">Sem dados publicados</span>'}</p>
                    <p class="small text-muted mb-3">${explicacao}</p>
                    <div class="mt-auto d-flex gap-2">
                        <button type="button" class="btn btn-vinho btn-sm flex-grow-1 btn-comparar"
                            data-indice="${vinho.indice}">
                            <i class="fas fa-scale-balanced me-1"></i> Comparar com meu vinho
                        </button>
                        <button type="button" class="btn btn-outline-vinho btn-sm btn-favoritar"
                            data-indice="${vinho.indice}" title="Salvar nos favoritos" aria-label="Salvar nos favoritos">
                            <i class="fas fa-heart"></i>
                        </button>
                    </div>
                </div>
            </article>
        </div>`
}

// Páginas usadas pela busca na internet. Montadas com o DOM e só https (evita XSS).
const mostrarFontes = (fontes) => {
    const elemento = document.getElementById("fontes")
    elemento.textContent = ""
    const validas = (fontes || []).filter(f => typeof f.url === "string" && f.url.startsWith("https://"))
    if (!validas.length) {
        return
    }
    elemento.append("Fontes da busca na internet: ")
    validas.forEach((fonte, indice) => {
        const link = document.createElement("a")
        link.href = fonte.url
        link.target = "_blank"
        link.rel = "noopener noreferrer"
        link.textContent = fonte.titulo || `fonte ${indice + 1}`
        elemento.append(link)
        if (indice < validas.length - 1) {
            elemento.append(" · ")
        }
    })
}

const mostrarAvisos = (avisos) => {
    const container = document.getElementById("avisos")
    container.innerHTML = ""
    avisos.forEach(texto => {
        const aviso = document.createElement("div")
        aviso.className = "alert alert-warning py-2 small mb-2"
        aviso.textContent = texto
        container.append(aviso)
    })
}

// Desenha os cartões com os filtros e a ordem escolhidos
const atualizarLista = () => {
    if (!resultado) {
        return
    }
    const filtros = lerFiltros()
    const visiveis = ordenar(resultado.vinhos.filter(v => passaNosFiltros(v, filtros)), filtros.ordem)

    document.getElementById("resultados").innerHTML = visiveis.map(htmlCartao).join("")
    document.getElementById("contagem").textContent =
        `${visiveis.length} de ${resultado.total} vinho(s) para "${resultado.termo}"`

    const vazio = document.getElementById("vazio")
    vazio.classList.toggle("d-none", visiveis.length > 0)
    if (!visiveis.length) {
        vazio.innerHTML = resultado.total
            ? '<i class="fas fa-filter fa-3x mb-3"></i><p class="mb-0">Nenhum vinho com esses filtros.</p>'
            : '<i class="fas fa-wine-bottle fa-3x mb-3"></i><p class="mb-0">Nenhum vinho encontrado. Tente outro termo.</p>'
    }
}

const mostrarResultado = () => {
    // Guarda a posição original: os botões dos cartões apontam para ela
    resultado.vinhos.forEach((vinho, indice) => { vinho.indice = indice })
    document.getElementById("termo").value = resultado.termo
    montarFiltroFaixas(resultado.faixas)
    mostrarAvisos(resultado.avisos || [])
    mostrarFontes(resultado.fontes)
    document.getElementById("painel-filtros").classList.toggle("d-none", resultado.total === 0)
    atualizarLista()
}


// ---------- Ações dos cartões ----------

// Só os campos que a comparação e os favoritos usam
const vinhoParaFormulario = (vinho) => {
    const dados = { nome: nomeComSafra(vinho), tipo: vinho.tipo }
    ATRIBUTOS_NUMERICOS.forEach(a => {
        if (temValor(vinho[a])) {
            dados[a] = vinho[a]
        }
    })
    return dados
}

const compararComMeuVinho = (vinho) => {
    const dados = {
        ...vinhoParaFormulario(vinho),
        produtor: vinho.produtor,
        fonte: vinho.fonte === "Open Food Facts" ? "Open Food Facts" : "busca na internet",
        aviso: vinho.fonte === "Open Food Facts" ? null : "Confira as fontes na tela de busca.",
    }
    sessionStorage.setItem(CHAVE_PARA_COMPARAR, JSON.stringify(dados))
    window.location.href = "comparar.html"
}

const favoritar = (vinho) => {
    if (!temValor(vinho.tipo)) {
        mostrarToast("Tipo desconhecido: abra em \"Comparar\", escolha tinto ou branco e salve de lá.", "erro")
        return
    }
    const favoritos = carregarFavoritos()
    const dados = vinhoParaFormulario(vinho)
    if (favoritos.some(f => f.nome === dados.nome && f.tipo === dados.tipo)) {
        mostrarToast("Esse vinho já está nos favoritos.")
        return
    }
    favoritos.push(dados)
    guardarFavoritos(favoritos)
    mostrarToast("Salvo nos favoritos!")
}


// ---------- Inicialização ----------

document.addEventListener("DOMContentLoaded", () => {
    guardarFavoritos(carregarFavoritos())
    carregarInfoModelo()

    document.getElementById("form-busca").addEventListener("submit", (evento) => {
        evento.preventDefault()
        procurar(document.getElementById("termo").value)
    })
    document.querySelectorAll(".sugestao").forEach(botao => {
        botao.addEventListener("click", () => procurar(botao.textContent))
    })

    // Qualquer filtro alterado redesenha a lista (sem nova busca)
    document.getElementById("painel-filtros").addEventListener("change", atualizarLista)

    document.getElementById("resultados").addEventListener("click", (evento) => {
        const botao = evento.target.closest("[data-indice]")
        if (!botao) {
            return
        }
        const vinho = resultado.vinhos[Number(botao.dataset.indice)]
        if (botao.classList.contains("btn-comparar")) {
            compararComMeuVinho(vinho)
        } else if (botao.classList.contains("btn-favoritar")) {
            favoritar(vinho)
        }
    })

    // Ao voltar da comparação, mostra de novo a última busca (sem gastar outra consulta)
    const termoDaUrl = new URLSearchParams(window.location.search).get("termo")
    const ultima = JSON.parse(sessionStorage.getItem(CHAVE_ULTIMA_BUSCA) || "null")
    if (ultima && (!termoDaUrl || ultima.termo === termoDaUrl.trim())) {
        resultado = ultima
        mostrarResultado()
    } else if (termoDaUrl) {
        procurar(termoDaUrl)
    }
})
