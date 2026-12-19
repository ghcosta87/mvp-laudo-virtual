// Prova Virtual - tela "Procurar vinhos" (usa js/comum.js e, para comparar, js/comparar.js)
//
// A API faz a busca uma vez (Open Food Facts + internet) e classifica cada vinho com o modelo.
// Filtros e ordenação rodam aqui no navegador: mudar um filtro não gasta outra busca.
// Sem texto digitado, a busca usa o tipo escolhido ("vinho tinto", "espumante"...), e trocar
// o tipo faz uma busca nova; com texto, o tipo só filtra o resultado.

let resultadoBusca = null  // última resposta da API (/vinhos/busca)

// Tipo marcado nos botões ("" = Todos)
const tipoEscolhido = () => filtroTipo.querySelector(".filtro-tipo:checked")?.value ?? ""

// Quantas características do vinho vieram da fonte (o resto o modelo estima ou ignora)
const contarDadosReais = (vinho) => CAMPOS_VINHO.filter(a => temValor(vinho[a])).length
const publicouCorpoOuAcidez = (vinho) => CAMPOS_SO_DA_FICHA.some(a => temValor(vinho[a]))

const nomeComSafra = (vinho) => {
    const safra = vinho.safra && !vinho.nome.includes(String(vinho.safra)) ? ` ${vinho.safra}` : ""
    return `${vinho.nome}${safra}`.slice(0, 120)
}


// ---------- Busca ----------

const procurar = async (termo) => {
    termo = termo.trim()
    if (termo.length === 1) {
        mostrarToast("Digite pelo menos 2 letras, ou deixe vazio para procurar pelo tipo.", "erro")
        return
    }
    if (!termo) {
        termo = TERMOS_TIPO[tipoEscolhido()]
    }
    const botao = btnProcurar
    botao.disabled = true
    carregando.classList.remove("d-none")
    iniciarEspera(carregandoTexto, MENSAGENS_ESPERA.busca)
    buscaVazia.classList.add("d-none")
    listaResultados.innerHTML = ""
    avisosBusca.innerHTML = ""
    fontesBusca.textContent = ""

    try {
        resultadoBusca = await chamarApi(`/vinhos/busca?termo=${encodeURIComponent(termo)}`)
        mostrarResultadoBusca()
    } catch (erro) {
        mostrarToast(erro.message || "Erro na busca.", "erro")
        buscaVazia.classList.remove("d-none")
    } finally {
        botao.disabled = false
        carregando.classList.add("d-none")
        pararEspera(carregandoTexto)
    }
}


// ---------- Filtros e ordenação ----------

// Um botão de filtro (checkbox ou radio do Bootstrap com cara de botão)
const criarBotaoFiltro = (container, { tipo, classe, nome, valor, texto, marcado }) => {
    const id = `${classe}-${valor || "todos"}`
    const input = document.createElement("input")
    Object.assign(input, { type: tipo, className: `btn-check ${classe}`, id, value: valor, checked: marcado })
    if (nome) {
        input.name = nome
    }
    const label = document.createElement("label")
    label.className = "btn btn-outline-vinho btn-sm"
    label.htmlFor = id
    label.textContent = texto
    container.append(input, label)
}

// Botões de classe: Acima da média, Abaixo da média e "Sem classificação" (todos marcados no início)
const montarFiltroFaixas = () => {
    const opcoes = Object.entries(FAIXAS).map(([valor, faixa]) => ({ valor, texto: faixa.texto }))
    opcoes.push({ valor: "sem", texto: "Sem classificação" })
    opcoes.forEach(({ valor, texto }) => criarBotaoFiltro(filtroFaixas, {
        tipo: "checkbox", classe: "filtro-faixa", valor, texto, marcado: true,
    }))
}

// Botões de tipo: Todos + os tipos que o modelo conhece (só um marcado por vez)
const montarFiltroTipos = () => {
    const opcoes = [["", "Todos"], ...Object.entries(TIPOS_VINHO)]
    opcoes.forEach(([valor, texto]) => criarBotaoFiltro(filtroTipo, {
        tipo: "radio", classe: "filtro-tipo", nome: "tipo", valor, texto, marcado: valor === "",
    }))
}

const lerFiltros = () => ({
    faixas: [...document.querySelectorAll(".filtro-faixa:checked")].map(el => el.value),
    tipo: tipoEscolhido(),
    fonte: filtroFonte.value,
    soFicha: filtroFicha.checked,
    ordem: selectOrdenar.value,
})

const passaNosFiltros = (vinho, filtros) => {
    if (!filtros.faixas.includes(vinho.faixa || "sem")) {
        return false
    }
    if (filtros.tipo !== "" && vinho.tipo !== filtros.tipo) {
        return false
    }
    if (filtros.fonte && vinho.fonte !== filtros.fonte) {
        return false
    }
    return !filtros.soFicha || publicouCorpoOuAcidez(vinho)
}

// Compara números deixando os vazios sempre no fim, em qualquer direção
const compararNumeros = (a, b, direcao) => {
    if (!temValor(a) && !temValor(b)) return 0
    if (!temValor(a)) return 1
    if (!temValor(b)) return -1
    return (a - b) * direcao
}

const notaProporcional = (vinho) => (temValor(vinho.nota_publico) ? vinho.nota_publico / vinho.nota_publico_escala : null)

const ordenar = (vinhos, ordem) => {
    const posicaoFaixa = (vinho) => (vinho.faixa ? resultadoBusca.faixas.indexOf(vinho.faixa) : null)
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
        // escalas diferentes (de 5 ou de 100): compara a nota proporcional
        "publico-desc": (a, b) => compararNumeros(notaProporcional(a), notaProporcional(b), -1) || porNome(a, b),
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
    const pais = temValor(vinho.pais) ? nomePais(vinho.pais) : null
    const detalhes = [vinho.produtor, pais, vinho.safra].filter(temValor).map(escaparHtml).join(" · ")
    const tipo = TIPOS_VINHO[vinho.tipo] || "Tipo desconhecido"
    const fonte = vinho.fonte === "Open Food Facts" ? "Open Food Facts" : "Internet"

    // Valor publicado ou, em cinza, o valor que o modelo estimou
    const estimados = vinho.valores_estimados || {}
    const dados = CAMPOS_DO_CARTAO.map(id => {
        const rotulo = NOMES_CAMPOS[id].replace(" (% vol.)", "")
        if (temValor(vinho[id])) {
            return `${rotulo} ${escaparHtml(textoAtributo(id, vinho[id]))}`
        }
        if (!temValor(estimados[id])) {
            return null
        }
        return `<span class="text-muted">${rotulo} ~${escaparHtml(textoAtributo(id, estimados[id]))} (estimado)</span>`
    }).filter(Boolean)

    const compra = linkCompra(vinho)
    const tituloCompra = compra.oficial
        ? "Abrir a página do vinho encontrada na busca"
        : "Pesquisar onde comprar no Google"

    const reais = contarDadosReais(vinho)
    let explicacao = `${reais} de ${CAMPOS_VINHO.length} características publicadas; o modelo estimou o resto.`
    if (vinho.faixa && !temValor(vinho.alcool)) {
        explicacao = "Sem o teor alcoólico: resultado pouco confiável."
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
                            ${htmlQualidade(vinho, false, "Modelo: ")}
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
                    <p class="mb-2">${htmlNotaPublico(notaPublicoDe(vinho))}</p>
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
const mostrarFontesBusca = (fontes) => {
    const elemento = fontesBusca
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
    const container = avisosBusca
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
    if (!resultadoBusca) {
        return
    }
    const filtros = lerFiltros()
    const visiveis = ordenar(resultadoBusca.vinhos.filter(v => passaNosFiltros(v, filtros)), filtros.ordem)

    listaResultados.innerHTML = visiveis.map(htmlCartao).join("")
    contagem.textContent =
        `${visiveis.length} de ${resultadoBusca.total} vinho(s) para "${resultadoBusca.termo}"`

    const vazio = buscaVazia
    vazio.classList.toggle("d-none", visiveis.length > 0)
    if (!visiveis.length) {
        vazio.innerHTML = resultadoBusca.total
            ? '<i class="fas fa-filter fa-3x mb-3"></i><p class="mb-0">Nenhum vinho com esses filtros.</p>'
            : '<i class="fas fa-wine-bottle fa-3x mb-3"></i><p class="mb-0">Nenhum vinho encontrado. Tente outro termo.</p>'
    }
}

const mostrarResultadoBusca = () => {
    // Guarda a posição original: os botões dos cartões apontam para ela
    resultadoBusca.vinhos.forEach((vinho, indice) => { vinho.indice = indice })
    mostrarAvisos(resultadoBusca.avisos || [])
    mostrarFontesBusca(resultadoBusca.fontes)
    atualizarLista()
}


// ---------- Ações dos cartões ----------

// Só os campos que a comparação e os favoritos usam
const vinhoParaFormulario = (vinho) => {
    const dados = { nome: nomeComSafra(vinho), tipo: vinho.tipo }
    CAMPOS_VINHO.forEach(a => {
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
        nota_publico: vinho.nota_publico,
        nota_publico_escala: vinho.nota_publico_escala,
        nota_publico_fonte: vinho.nota_publico_fonte,
        fonte: vinho.fonte === "Open Food Facts" ? "Open Food Facts" : "busca na internet",
        aviso: vinho.fonte === "Open Food Facts" ? null : "Confira as fontes na tela de busca.",
    }
    receberVinhoDaBusca(dados)
    location.hash = "comparar"
}

const favoritar = (vinho) => {
    if (!temValor(vinho.tipo)) {
        mostrarToast("Tipo desconhecido: abra em \"Comparar\", escolha o tipo e salve de lá.", "erro")
        return
    }
    const favoritos = carregarFavoritos()
    const dados = vinhoParaFormulario(vinho)
    if (favoritos.some(f => f.nome === dados.nome && f.tipo === dados.tipo)) {
        mostrarToast("Esse vinho já está nos favoritos.")
        return
    }
    favoritos.push(dados)
    salvarFavoritos(favoritos)
    mostrarToast("Salvo nos favoritos!")
}


// ---------- Inicialização ----------

document.addEventListener("DOMContentLoaded", () => {
    montarFiltroTipos()
    montarFiltroFaixas()

    formBusca.addEventListener("submit", (evento) => {
        evento.preventDefault()
        procurar(inputTermo.value)
    })
    document.querySelectorAll(".sugestao").forEach(botao => {
        botao.addEventListener("click", () => {
            inputTermo.value = botao.textContent
            procurar(botao.textContent)
        })
    })

    // Tipo: sem texto digitado, procura vinhos do tipo escolhido; com texto, só filtra o resultado
    filtroTipo.addEventListener("change", () => {
        if (inputTermo.value.trim()) {
            atualizarLista()
        } else {
            procurar("")
        }
    })

    // Qualquer outro filtro alterado redesenha a lista (sem nova busca)
    painelFiltros.addEventListener("change", atualizarLista)

    listaResultados.addEventListener("click", (evento) => {
        const botao = evento.target.closest("[data-indice]")
        if (!botao) {
            return
        }
        const vinho = resultadoBusca.vinhos[Number(botao.dataset.indice)]
        if (botao.classList.contains("btn-comparar")) {
            compararComMeuVinho(vinho)
        } else if (botao.classList.contains("btn-favoritar")) {
            favoritar(vinho)
        }
    })
})
