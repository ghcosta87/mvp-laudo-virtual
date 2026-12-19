// Prova Virtual - formulário do vinho, tela "Comparar vinhos" e favoritos (usa js/comum.js e js/camera.js)
//
// O formulário (campos, câmera, código de barras e ficha do vinho) é o mesmo nos dois lados da
// comparação e na tela "Esse vinho é bom?" (js/avaliar.js). Cada um é um "lado": avaliar, apreciado
// ou experimentar (FORMULARIOS, em constantes.js).

// Nome do vinho cuja ficha já foi consultada no Gemini, por lado.
// Evita pesquisar de novo o mesmo vinho (cada busca gasta cota da API).
const fichaConsultada = { avaliar: null, apreciado: null, experimentar: null }

// Nota do público (ex.: Vivino) encontrada na busca de cada lado, para mostrar no resultado
const notaPublico = { avaliar: null, apreciado: null, experimentar: null }


// ---------- Utilidades ----------

const campo = (lado, id) => document.getElementById(`${lado}-${id}`)

const mostrarAviso = (lado, texto) => {
    const aviso = campo(lado, "aviso")
    pararEspera(aviso)
    aviso.textContent = texto
    aviso.classList.remove("d-none")
}

const esconderAviso = (lado) => {
    pararEspera(campo(lado, "aviso"))
    campo(lado, "aviso").classList.add("d-none")
}

// Animação de espera no aviso de um lado (some quando chega a resposta)
const mostrarEspera = (lado, mensagens) => {
    const aviso = campo(lado, "aviso")
    aviso.classList.remove("d-none")
    iniciarEspera(aviso, mensagens)
}

const atualizarLabels = (lado) => {
    document.querySelectorAll(`[data-lado=${lado}] .form-outline`)
        .forEach(el => mdb.Input.getOrCreateInstance(el).update())
}


// ---------- Formulário (um por lado) ----------

// Um campo do formulário: <select> (país e as listas fixas) ou <input> (álcool e uva).
// As opções de país chegam da API depois (preencherListasDoModelo).
const htmlCampo = (lado, { id, rotulo, passo, lista }) => {
    const idCampo = `${lado}-${id}`
    let controle
    if (id === "pais" || lista) {
        const opcoes = Object.entries(lista || {})
            .map(([valor, texto]) => `<option value="${valor}">${texto}</option>`).join("")
        controle = `<select id="${idCampo}" class="form-select form-select-sm">
                <option value="">Não sei</option>${opcoes}
            </select>`
    } else if (passo) {
        controle = `<input type="number" id="${idCampo}" class="form-control form-control-sm" step="${passo}" min="0">`
    } else {
        controle = `<input type="text" id="${idCampo}" class="form-control form-control-sm" maxlength="60"
                list="lista-uvas" autocomplete="off" placeholder="Ex.: Malbec">`
    }
    return `
    <div class="col-6">
        <label class="form-label small text-muted mb-1" for="${idCampo}">${rotulo}</label>
        ${controle}
    </div>`
}

const montarFormulario = (container) => {
    const lado = container.dataset.lado
    const campos = CAMPOS_FORMULARIO.map(c => htmlCampo(lado, c)).join("")
    const tipos = Object.entries(TIPOS_VINHO)
        .map(([valor, texto]) => `<option value="${valor}">${texto}</option>`).join("")

    container.innerHTML = `
        <div class="d-flex flex-wrap gap-2 mb-3">
            <button type="button" class="btn btn-vinho btn-sm" data-acao="codigo" data-mdb-ripple-init>
                <i class="fas fa-qrcode me-1"></i> Código / QR
            </button>
            <button type="button" class="btn btn-vinho btn-sm" data-acao="foto" data-mdb-ripple-init>
                <i class="fas fa-camera me-1"></i> Foto do rótulo
            </button>
            <label class="btn btn-outline-secondary btn-sm mb-0" for="${lado}-arquivo" data-mdb-ripple-init>
                <i class="fas fa-upload me-1"></i> Enviar imagem
            </label>
            <input type="file" id="${lado}-arquivo" accept="image/*" capture="environment" hidden>
        </div>

        <!-- Código de barras digitado ou colado (sem câmera) -->
        <div class="input-group input-group-sm mb-3">
            <input type="text" id="${lado}-codigo" class="form-control" inputmode="numeric" maxlength="20"
                placeholder="Cole ou digite o código de barras (EAN)" aria-label="Código de barras">
            <button type="button" class="btn btn-outline-vinho" data-acao="buscar-codigo" data-mdb-ripple-init>
                <i class="fas fa-magnifying-glass me-1"></i> Buscar
            </button>
        </div>

        <div id="${lado}-aviso" class="alert alert-info py-2 small d-none"></div>

        <div class="row g-3">
            <div class="col-12">
                <div class="form-outline" data-mdb-input-init>
                    <input type="text" id="${lado}-nome" class="form-control" maxlength="120">
                    <label class="form-label" for="${lado}-nome">Nome do vinho (opcional)</label>
                </div>
            </div>
            <div class="col-12">
                <label class="form-label small text-muted mb-1" for="${lado}-tipo">Tipo</label>
                <select id="${lado}-tipo" class="form-select form-select-sm">${tipos}</select>
            </div>
            ${campos}
        </div>`

    container.querySelectorAll(".form-outline").forEach(el => new mdb.Input(el))

    // Botões de busca deste lado
    container.querySelector("[data-acao=codigo]").addEventListener("click", () => {
        abrirLeitorCodigo((texto) => tratarCodigoLido(lado, texto), FORMULARIOS[lado])
    })
    container.querySelector("[data-acao=foto]").addEventListener("click", () => {
        abrirCameraRotulo((foto) => enviarFotoRotulo(lado, foto), FORMULARIOS[lado])
    })
    campo(lado, "arquivo").addEventListener("change", (evento) => {
        const arquivo = evento.target.files[0]
        if (arquivo) {
            enviarFotoRotulo(lado, arquivo)
        }
        evento.target.value = ""
    })
    // Código de barras digitado/colado: aceita espaços e hífens ("789 1234-56789") e busca
    const buscarCodigoDigitado = () => {
        const codigo = campo(lado, "codigo").value.replace(/[\s-]/g, "")
        if (!codigo) {
            mostrarToast("Digite ou cole o código de barras.", "erro")
            return
        }
        tratarCodigoLido(lado, codigo)
    }
    container.querySelector("[data-acao=buscar-codigo]").addEventListener("click", buscarCodigoDigitado)
    campo(lado, "codigo").addEventListener("keydown", (evento) => {
        if (evento.key === "Enter") {
            evento.preventDefault()  // Enter aqui busca o código, não envia o formulário
            buscarCodigoDigitado()
        }
    })
}

// Opções que dependem do modelo em uso: países (select) e uvas (sugestões do campo de texto)
const preencherListasDoModelo = (categorias) => {
    const paises = categorias.pais.filter(c => c !== OUTROS)
        .map(codigo => ({ valor: codigo, texto: nomePais(codigo) }))
        .sort((a, b) => a.texto.localeCompare(b.texto, "pt-BR"))
    paises.push({ valor: OUTROS, texto: "Outro país" })
    Object.keys(FORMULARIOS).forEach(lado => {
        const select = campo(lado, "pais")
        const atual = select.value
        select.innerHTML = '<option value="">Não sei</option>'
        paises.forEach(({ valor, texto }) => select.add(new Option(texto, valor)))
        select.value = atual
    })
    listaUvas.innerHTML = ""
    categorias.uva.filter(u => u !== OUTROS).forEach(uva => listaUvas.append(new Option(uva)))
}

// Lê o formulário de um lado e devolve só os campos preenchidos
const lerFormulario = (lado) => {
    const vinho = { tipo: campo(lado, "tipo").value }
    const nome = campo(lado, "nome").value.trim()
    if (nome) {
        vinho.nome = nome
    }
    CAMPOS_VINHO.forEach(id => {
        const valor = campo(lado, id).value.trim()
        if (valor !== "") {
            vinho[id] = CAMPOS_NUMERICOS.includes(id) ? Number(valor) : valor
        }
    })
    return vinho
}

// Coloca um valor num campo. Num <select>, um país que não está na lista vira "Outro país"
// (o modelo também o trata como "outros"); outro valor desconhecido deixa o campo em "Não sei".
const definirCampo = (lado, id, valor) => {
    const elemento = campo(lado, id)
    if (!temValor(valor)) {
        elemento.value = ""
        return
    }
    if (elemento.tagName !== "SELECT") {
        elemento.value = valor
        return
    }
    const existe = [...elemento.options].some(opcao => opcao.value === String(valor))
    elemento.value = existe ? String(valor) : (id === "pais" ? OUTROS : "")
}

// Preenche um lado com um vinho completo (ex.: favorito salvo)
const preencherComVinho = (lado, vinho) => {
    notaPublico[lado] = null
    campo(lado, "nome").value = vinho.nome || ""
    campo(lado, "tipo").value = TIPOS_VINHO[vinho.tipo] ? vinho.tipo : "tinto"
    CAMPOS_VINHO.forEach(id => definirCampo(lado, id, vinho[id]))
    atualizarLabels(lado)
}

// Preenche um lado com o que veio da API (rótulo ou código de barras)
const preencherComBusca = (lado, dados) => {
    if (dados.nome) {
        // Junta a safra ao nome, a não ser que o nome já traga o ano
        const safra = dados.safra && !String(dados.nome).includes(String(dados.safra)) ? dados.safra : null
        campo(lado, "nome").value = [dados.nome, safra].filter(Boolean).join(" ")
    }
    if (TIPOS_VINHO[dados.tipo]) {
        campo(lado, "tipo").value = dados.tipo
    }
    // Características do rótulo, da base pública ou da ficha do vinho (busca na internet)
    CAMPOS_VINHO.forEach(id => {
        if (temValor(dados[id])) {
            definirCampo(lado, id, dados[id])
        }
    })
    atualizarLabels(lado)
    notaPublico[lado] = notaPublicoDe(dados)
    const daFicha = dados.campos_ficha_tecnica || []

    let texto = `Dados encontrados via ${dados.fonte}.`
    if (dados.produtor) {
        texto += ` Produtor: ${dados.produtor}.`
    }
    if (daFicha.length) {
        const nomes = daFicha.map(id => NOMES_CAMPOS[id] || id).join(", ")
        texto += ` Da ficha do vinho: ${nomes}.`
    }
    if (dados.aviso) {
        texto += ` ${dados.aviso}`
    }
    if (!TIPOS_VINHO[dados.tipo]) {
        texto += " Confira o tipo do vinho."
    }
    mostrarAviso(lado, texto)
    mostrarFontesFicha(lado, dados.fontes || [])
    if (dados.ficha_consultada) {
        fichaConsultada[lado] = campo(lado, "nome").value.trim()
    }
}

// Corpo e acidez quase nunca estão no rótulo: sem eles, vale procurar a ficha do vinho
const temDadosDaFicha = (vinho) => CAMPOS_SO_DA_FICHA.some(id => vinho[id] !== undefined)

// Preenche só os campos vazios com o que veio da ficha do vinho
const aplicarFicha = (lado, dados) => {
    notaPublico[lado] = notaPublicoDe(dados)
    const preenchidos = []
    CAMPOS_VINHO.forEach(id => {
        if (temValor(dados[id]) && campo(lado, id).value === "") {
            definirCampo(lado, id, dados[id])
            preenchidos.push(NOMES_CAMPOS[id] || id)
        }
    })
    atualizarLabels(lado)
    const texto = preenchidos.length
        ? `Ficha do vinho encontrada: ${preenchidos.join(", ")}. ${dados.aviso || ""}`
        : `${dados.aviso || "Ficha do vinho não encontrada."} O que faltar será estimado pelo modelo.`
    mostrarAviso(lado, texto.trim())
    mostrarFontesFicha(lado, dados.fontes || [])
}

// Antes de o modelo estimar: se o vinho tem nome e não tem corpo nem acidez,
// pesquisa a ficha do vinho no Gemini (uma vez por nome)
const consultarFichaSeVazio = async (lado) => {
    const vinho = lerFormulario(lado)
    if (!vinho.nome || temDadosDaFicha(vinho) || fichaConsultada[lado] === vinho.nome) {
        return
    }
    fichaConsultada[lado] = vinho.nome
    mostrarEspera(lado, MENSAGENS_ESPERA.ficha)
    try {
        const dados = await chamarApi("/vinhos/ficha", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                nome: vinho.nome, tipo: vinho.tipo, pais: vinho.pais, uva: vinho.uva, alcool: vinho.alcool,
            }),
        })
        aplicarFicha(lado, dados)
    } catch (erro) {
        mostrarAviso(lado, `Não foi possível buscar a ficha do vinho (${erro.message}). O que faltar será estimado.`)
    }
}

// Lista as páginas usadas na busca da ficha do vinho. Monta os links com o DOM
// (textContent) e só aceita https, para um título ou endereço vindo de fora
// não conseguir injetar HTML ou javascript na página.
const mostrarFontesFicha = (lado, fontes) => {
    const aviso = campo(lado, "aviso")
    const validas = fontes.filter(f => typeof f.url === "string" && f.url.startsWith("https://"))
    if (!validas.length) {
        return
    }
    const lista = document.createElement("div")
    lista.className = "mt-1"
    lista.append("Fontes: ")
    validas.forEach((fonte, indice) => {
        const link = document.createElement("a")
        link.href = fonte.url
        link.target = "_blank"
        link.rel = "noopener noreferrer"
        link.textContent = fonte.titulo || `fonte ${indice + 1}`
        lista.append(link)
        if (indice < validas.length - 1) {
            lista.append(" · ")
        }
    })
    aviso.appendChild(lista)
}


// ---------- Busca do vinho ----------

const tratarCodigoLido = async (lado, texto) => {
    const codigo = texto.trim()

    // QR code de rótulo eletrônico costuma ser um link: só mostramos, não abrimos sozinhos
    if (codigo.startsWith("http")) {
        mostrarAviso(lado, `O QR code aponta para ${codigo}. Abra o link para ver os dados e digite-os abaixo.`)
        return
    }
    if (!/^\d{8,14}$/.test(codigo)) {
        mostrarAviso(lado, `Código lido: "${codigo}". Não é um código de barras de produto.`)
        return
    }

    mostrarEspera(lado, MENSAGENS_ESPERA.codigo)
    try {
        const dados = await chamarApi(`/vinhos/codigo/${codigo}`)
        preencherComBusca(lado, dados)
        mostrarToast("Vinho encontrado!")
    } catch (erro) {
        mostrarAviso(lado, erro.message)
        mostrarToast(erro.message, "erro")
    }
}

const enviarFotoRotulo = async (lado, arquivo) => {
    const formData = new FormData()
    formData.append("imagem", arquivo, arquivo.name || "rotulo.jpg")

    mostrarEspera(lado, MENSAGENS_ESPERA.rotulo)
    try {
        const dados = await chamarApi("/vinhos/rotulo", { method: "POST", body: formData })
        preencherComBusca(lado, dados)
        mostrarToast("Rótulo lido!")
    } catch (erro) {
        esconderAviso(lado)
        mostrarToast(erro.message, "erro")
    }
}


// ---------- Comparação ----------

const compararVinhos = async (evento) => {
    evento.preventDefault()
    const botao = btnComparar
    botao.disabled = true

    try {
        // 1) Gemini antes do modelo: completa os vinhos sem corpo nem acidez
        iniciarEspera(botao, MENSAGENS_ESPERA.ficha)
        await Promise.all(Object.keys(LADOS).map(consultarFichaSeVazio))

        // 2) Comparação com o que foi informado + o que veio da ficha do vinho
        iniciarEspera(botao, MENSAGENS_ESPERA.comparar)
        const apreciado = lerFormulario("apreciado")
        const experimentar = lerFormulario("experimentar")
        const resultado = await chamarApi("/comparacao", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ apreciado, experimentar }),
        })
        mostrarResultadoComparacao(resultado, apreciado, experimentar)
    } catch (erro) {
        mostrarToast(erro.message, "erro")
    } finally {
        botao.disabled = false
        pararEspera(botao)
    }
}

// Valor informado ou, em cinza, o valor que o modelo estimou para o número vazio
// (país, uva e elaboração vazios o modelo não estima: decide sem eles)
const formatarValor = (atributo, valor, avaliacao) => {
    if (temValor(valor)) {
        return escaparHtml(textoAtributo(atributo, valor))
    }
    const estimado = (avaliacao.valores_estimados || {})[atributo]
    return temValor(estimado)
        ? `<span class="text-muted fst-italic">~${escaparHtml(textoAtributo(atributo, estimado))} (estimado)</span>`
        : '<span class="text-muted">não informado</span>'
}

const mostrarResultadoComparacao = (resultado, apreciado, experimentar) => {
    resultadoVazio.classList.add("d-none")
    resultadoComparacao.classList.remove("d-none")

    vereditoEmoji.textContent = VEREDITOS[resultado.veredito] || "🍷"
    vereditoMensagem.textContent = resultado.mensagem

    const afinidade = Math.round(resultado.afinidade * 100)
    resAfinidade.textContent = `${afinidade}%`
    barraAfinidade.style.width = `${afinidade}%`

    // Nomes, previsão do modelo e nota do público no topo da tabela
    let html = `
        <tr>
            <th scope="row">Nome</th>
            <td class="text-center">${escaparHtml(apreciado.nome || "Sem nome")}</td>
            <td class="text-center">${escaparHtml(experimentar.nome || "Sem nome")}</td>
        </tr>
        <tr class="linha-qualidade">
            <th scope="row">Previsão do modelo</th>
            <td class="text-center">${htmlQualidade(resultado.apreciado)}</td>
            <td class="text-center">${htmlQualidade(resultado.experimentar)}</td>
        </tr>`
    if (notaPublico.apreciado || notaPublico.experimentar) {
        html += `
        <tr>
            <th scope="row">Nota do público</th>
            <td class="text-center">${htmlNotaPublico(notaPublico.apreciado)}</td>
            <td class="text-center">${htmlNotaPublico(notaPublico.experimentar)}</td>
        </tr>`
    }

    // Atributos do modelo: informados ou estimados
    resultado.atributos.forEach(linha => {
        html += `
        <tr>
            <th scope="row">${NOMES_CAMPOS[linha.atributo] || escaparHtml(linha.atributo)}</th>
            <td class="text-center">${formatarValor(linha.atributo, linha.apreciado, resultado.apreciado)}</td>
            <td class="text-center">${formatarValor(linha.atributo, linha.experimentar, resultado.experimentar)}</td>
        </tr>`
    })
    tabelaComparacao.innerHTML = html

    const estimados = new Set([
        ...resultado.apreciado.campos_estimados,
        ...resultado.experimentar.campos_estimados,
    ])
    resEstimados.textContent = estimados.size
        ? `${estimados.size} característica(s) foram estimadas a partir de vinhos parecidos do dataset. ` +
          "Quanto mais dados reais, mais confiável o resultado."
        : "Álcool, corpo e acidez foram informados nos dois vinhos."

    cardResultado.scrollIntoView({ behavior: "smooth" })
}


// ---------- Favoritos (guardados só no navegador) ----------

const salvarFavoritos = (favoritos) => {
    guardarFavoritos(favoritos)
    atualizarSelectFavoritos(favoritos)
}

const descreverVinho = (vinho) => {
    const tipo = textoAtributo("tipo", vinho.tipo)
    const alcool = vinho.alcool !== undefined ? ` · ${vinho.alcool}%` : ""
    return `${vinho.nome || "Sem nome"} (${tipo}${alcool})`
}

const atualizarSelectFavoritos = (favoritos) => {
    const select = selectFavorito
    select.innerHTML = '<option value="">Usar um favorito salvo…</option>'
    favoritos.forEach((vinho, indice) => {
        const opcao = document.createElement("option")
        opcao.value = indice
        opcao.textContent = descreverVinho(vinho)  // textContent: sem risco de XSS
        select.appendChild(opcao)
    })
    select.disabled = favoritos.length === 0
}

const salvarApreciadoNosFavoritos = () => {
    const vinho = lerFormulario("apreciado")
    if (vinho.alcool === undefined && !vinho.nome) {
        mostrarToast("Preencha pelo menos o nome ou o álcool antes de salvar.", "erro")
        return
    }
    const favoritos = carregarFavoritos()
    favoritos.push(vinho)
    salvarFavoritos(favoritos)
    mostrarToast("Salvo nos favoritos!")
}

const usarFavorito = (indice) => {
    const vinho = carregarFavoritos()[indice]
    if (vinho) {
        preencherComVinho("apreciado", vinho)
        esconderAviso("apreciado")
    }
}

const renderizarFavoritos = () => {
    const favoritos = carregarFavoritos()
    const lista = listaFavoritos
    if (!favoritos.length) {
        lista.innerHTML = '<li class="list-group-item text-muted">Nenhum favorito ainda. ' +
            'Preencha o "Vinho que eu aprecio" e clique em <strong>Salvar nos favoritos</strong>.</li>'
        return
    }
    let html = ""
    favoritos.forEach((vinho, indice) => {
        const tipo = escaparHtml(textoAtributo("tipo", vinho.tipo))
        const alcool = vinho.alcool !== undefined ? ` · ${vinho.alcool}%` : ""
        html += `
            <li class="list-group-item d-flex justify-content-between align-items-center">
                <span><strong>${escaparHtml(vinho.nome || "Sem nome")}</strong><br>
                <small class="text-muted">${tipo}${escaparHtml(alcool)}</small></span>
                <span class="text-nowrap">
                    <button type="button" class="btn btn-outline-vinho btn-sm btn-usar" data-indice="${indice}">
                        Usar
                    </button>
                    <button type="button" class="btn btn-link text-danger btn-remover" data-indice="${indice}"
                        aria-label="Remover">
                        <i class="fas fa-trash"></i>
                    </button>
                </span>
            </li>`
    })
    lista.innerHTML = html
}

const removerFavorito = (indice) => {
    const favoritos = carregarFavoritos()
    favoritos.splice(indice, 1)
    salvarFavoritos(favoritos)
    renderizarFavoritos()
}


// ---------- Inicialização ----------

// Vinho escolhido na tela "Procurar vinhos": entra como "Vinho que quero experimentar".
// Os dados vieram da busca, por isso a ficha dele não é pesquisada de novo.
const receberVinhoDaBusca = (vinho) => {
    const camposDaBusca = CAMPOS_VINHO.filter(id => temValor(vinho[id]))
    preencherComBusca("experimentar", { ...vinho, campos_ficha_tecnica: camposDaBusca })
    fichaConsultada.experimentar = campo("experimentar", "nome").value.trim()
    mostrarToast("Vinho da busca carregado. Agora preencha o vinho que você aprecia.")
}

document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".lado-vinho").forEach(montarFormulario)
    salvarFavoritos(carregarFavoritos())

    formComparacao.addEventListener("submit", compararVinhos)
    btnSalvarFavorito.addEventListener("click", salvarApreciadoNosFavoritos)
    selectFavorito.addEventListener("change", (evento) => {
        if (evento.target.value !== "") {
            usarFavorito(Number(evento.target.value))
        }
        evento.target.value = ""
    })
    btnFavoritos.addEventListener("click", () => {
        renderizarFavoritos()
        mdb.Modal.getOrCreateInstance(modalFavoritos).show()
    })
    listaFavoritos.addEventListener("click", (evento) => {
        const remover = evento.target.closest(".btn-remover")
        if (remover) {
            removerFavorito(Number(remover.dataset.indice))
            return
        }
        const usar = evento.target.closest(".btn-usar")
        if (usar) {
            usarFavorito(Number(usar.dataset.indice))
            mdb.Modal.getInstance(modalFavoritos).hide()
            location.hash = "comparar"
            mostrarToast("Favorito carregado em \"Vinho que eu aprecio\".")
        }
    })
})
