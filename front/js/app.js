// Prova Virtual - lógica da tela de comparação

const URL_API = "http://127.0.0.1:5000"
const CHAVE_FAVORITOS = "prova_virtual_favoritos"

// Os dois lados da comparação
const LADOS = {
    apreciado: "Vinho que eu aprecio",
    experimentar: "Vinho que quero experimentar",
}

// Atributos de laboratório: quase nunca estão no rótulo, por isso são opcionais
const CAMPOS_LABORATORIO = [
    { id: "acidez_fixa", rotulo: "Acidez fixa (g/L)", passo: 0.1 },
    { id: "acidez_volatil", rotulo: "Acidez volátil (g/L)", passo: 0.01 },
    { id: "acido_citrico", rotulo: "Ácido cítrico (g/L)", passo: 0.01 },
    { id: "cloretos", rotulo: "Cloretos (g/L)", passo: 0.001 },
    { id: "so2_livre", rotulo: "SO₂ livre (mg/L)", passo: 1 },
    { id: "so2_total", rotulo: "SO₂ total (mg/L)", passo: 1 },
    { id: "densidade", rotulo: "Densidade (g/cm³)", passo: 0.0001 },
    { id: "ph", rotulo: "pH", passo: 0.01 },
    { id: "sulfatos", rotulo: "Sulfatos (g/L)", passo: 0.01 },
]
const CAMPOS_NUMERICOS = ["alcool", "acucar_residual", ...CAMPOS_LABORATORIO.map(c => c.id)]

const NOMES_CAMPOS = {
    tipo: "Tipo", alcool: "Álcool (% vol.)", acucar_residual: "Açúcar (g/L)",
    acidez_fixa: "Acidez fixa", acidez_volatil: "Acidez volátil", acido_citrico: "Ácido cítrico",
    cloretos: "Cloretos", so2_livre: "SO₂ livre", so2_total: "SO₂ total", densidade: "Densidade",
    ph: "pH", sulfatos: "Sulfatos",
}

const VEREDITOS = {
    vai_gostar: "🍷😍",
    vale_arriscar: "🍷🤔",
    talvez: "🍷🙂",
    nao_e_pra_voce: "🍷🙅",
}

const formComparacao = document.getElementById("form-comparacao")

// Nome do vinho cuja ficha técnica já foi consultada no Gemini, por lado.
// Evita pesquisar de novo o mesmo vinho (cada busca gasta cota da API).
const fichaConsultada = { apreciado: null, experimentar: null }


// ---------- Utilidades ----------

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

const campo = (lado, id) => document.getElementById(`${lado}-${id}`)

const mostrarAviso = (lado, texto) => {
    const aviso = campo(lado, "aviso")
    aviso.textContent = texto
    aviso.classList.remove("d-none")
}

const esconderAviso = (lado) => campo(lado, "aviso").classList.add("d-none")

const atualizarLabels = (lado) => {
    document.querySelectorAll(`[data-lado=${lado}] .form-outline`)
        .forEach(el => mdb.Input.getOrCreateInstance(el).update())
}


// ---------- Formulário (um por lado) ----------

const htmlCampoNumerico = (lado, id, rotulo, passo, colunas = "col-sm-4") => `
    <div class="${colunas}">
        <div class="form-outline" data-mdb-input-init>
            <input type="number" id="${lado}-${id}" class="form-control" step="${passo}" min="0">
            <label class="form-label" for="${lado}-${id}">${rotulo}</label>
        </div>
    </div>`

const montarFormulario = (container) => {
    const lado = container.dataset.lado
    const camposLaboratorio = CAMPOS_LABORATORIO
        .map(c => htmlCampoNumerico(lado, c.id, c.rotulo, c.passo))
        .join("")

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
            <div class="col-sm-4">
                <div class="btn-group w-100" role="group" aria-label="Tipo do vinho">
                    <input type="radio" class="btn-check" name="${lado}-tipo" id="${lado}-tipo-tinto" value="1" checked>
                    <label class="btn btn-outline-vinho btn-sm" for="${lado}-tipo-tinto">Tinto</label>
                    <input type="radio" class="btn-check" name="${lado}-tipo" id="${lado}-tipo-branco" value="0">
                    <label class="btn btn-outline-vinho btn-sm" for="${lado}-tipo-branco">Branco</label>
                </div>
            </div>
            ${htmlCampoNumerico(lado, "alcool", "Álcool (% vol.)", 0.1)}
            ${htmlCampoNumerico(lado, "acucar_residual", "Açúcar (g/L)", 0.1)}
        </div>

        <!-- Dados de laboratório: opcionais, quase nunca estão no rótulo -->
        <button type="button" class="btn btn-link px-0 mt-3" data-acao="laboratorio">
            <i class="fas fa-flask me-1"></i> Dados de laboratório (opcional)
        </button>
        <div id="${lado}-laboratorio" class="row g-3 d-none">${camposLaboratorio}</div>`

    container.querySelectorAll(".form-outline").forEach(el => new mdb.Input(el))

    // Botões de busca deste lado
    container.querySelector("[data-acao=codigo]").addEventListener("click", () => {
        abrirLeitorCodigo((texto) => tratarCodigoLido(lado, texto), LADOS[lado])
    })
    container.querySelector("[data-acao=foto]").addEventListener("click", () => {
        abrirCameraRotulo((foto) => enviarFotoRotulo(lado, foto), LADOS[lado])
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
            evento.preventDefault()  // Enter aqui busca o código, não envia a comparação
            buscarCodigoDigitado()
        }
    })
    container.querySelector("[data-acao=laboratorio]").addEventListener("click", () => {
        campo(lado, "laboratorio").classList.toggle("d-none")
    })
}

// Lê o formulário de um lado e devolve só os campos preenchidos
const lerFormulario = (lado) => {
    const vinho = {
        tipo: Number(document.querySelector(`input[name=${lado}-tipo]:checked`).value),
    }
    const nome = campo(lado, "nome").value.trim()
    if (nome) {
        vinho.nome = nome
    }
    CAMPOS_NUMERICOS.forEach(id => {
        const valor = campo(lado, id).value
        if (valor !== "") {
            vinho[id] = Number(valor)
        }
    })
    return vinho
}

// Preenche um lado com um vinho completo (ex.: favorito salvo)
const preencherComVinho = (lado, vinho) => {
    campo(lado, "nome").value = vinho.nome || ""
    campo(lado, vinho.tipo === 0 ? "tipo-branco" : "tipo-tinto").checked = true
    CAMPOS_NUMERICOS.forEach(id => {
        campo(lado, id).value = vinho[id] ?? ""
    })
    // Se o favorito tem dados de laboratório, mostra a seção
    if (CAMPOS_LABORATORIO.some(c => vinho[c.id] !== undefined)) {
        campo(lado, "laboratorio").classList.remove("d-none")
    }
    atualizarLabels(lado)
}

// Preenche um lado com o que veio da API (rótulo ou código de barras)
const preencherComBusca = (lado, dados) => {
    if (dados.nome) {
        campo(lado, "nome").value = [dados.nome, dados.safra].filter(Boolean).join(" ")
    }
    if (dados.tipo === 0 || dados.tipo === 1) {
        campo(lado, dados.tipo === 1 ? "tipo-tinto" : "tipo-branco").checked = true
    }
    if (dados.alcool !== null && dados.alcool !== undefined) {
        campo(lado, "alcool").value = dados.alcool
    }
    if (dados.acucar_residual !== null && dados.acucar_residual !== undefined) {
        campo(lado, "acucar_residual").value = dados.acucar_residual
    }

    // Dados de laboratório vindos da ficha técnica (busca na internet)
    const daFicha = dados.campos_ficha_tecnica || []
    CAMPOS_LABORATORIO.forEach(c => {
        if (dados[c.id] !== null && dados[c.id] !== undefined) {
            campo(lado, c.id).value = dados[c.id]
        }
    })
    if (daFicha.some(id => CAMPOS_LABORATORIO.some(c => c.id === id))) {
        campo(lado, "laboratorio").classList.remove("d-none")
    }
    atualizarLabels(lado)

    let texto = `Dados encontrados via ${dados.fonte}.`
    if (dados.produtor) {
        texto += ` Produtor: ${dados.produtor}.`
    }
    if (daFicha.length) {
        const nomes = daFicha.map(id => NOMES_CAMPOS[id] || id).join(", ")
        texto += ` Da ficha técnica: ${nomes}.`
    }
    if (dados.aviso) {
        texto += ` ${dados.aviso}`
    }
    if (dados.tipo === null || dados.tipo === undefined) {
        texto += " Confira o tipo (tinto/branco)."
    }
    mostrarAviso(lado, texto)
    mostrarFontes(lado, dados.fontes || [])
    if (dados.ficha_consultada) {
        fichaConsultada[lado] = campo(lado, "nome").value.trim()
    }
}

const temDadosLaboratorio = (vinho) => CAMPOS_LABORATORIO.some(c => vinho[c.id] !== undefined)

// Preenche só os campos de laboratório que estão vazios com o que veio da ficha técnica
const aplicarFicha = (lado, dados) => {
    const preenchidos = []
    const ids = ["acucar_residual", ...CAMPOS_LABORATORIO.map(c => c.id)]
    ids.forEach(id => {
        if (dados[id] !== null && dados[id] !== undefined && campo(lado, id).value === "") {
            campo(lado, id).value = dados[id]
            preenchidos.push(NOMES_CAMPOS[id] || id)
        }
    })
    if (preenchidos.length) {
        campo(lado, "laboratorio").classList.remove("d-none")
    }
    atualizarLabels(lado)
    const texto = preenchidos.length
        ? `Ficha técnica encontrada: ${preenchidos.join(", ")}. ${dados.aviso || ""}`
        : `${dados.aviso || "Ficha técnica não encontrada."} Os dados de laboratório serão estimados pelo modelo.`
    mostrarAviso(lado, texto.trim())
    mostrarFontes(lado, dados.fontes || [])
}

// Antes de o modelo estimar: se o vinho tem nome e nenhum dado de laboratório,
// pesquisa a ficha técnica no Gemini (uma vez por nome)
const consultarFichaSeVazio = async (lado) => {
    const vinho = lerFormulario(lado)
    if (!vinho.nome || temDadosLaboratorio(vinho) || fichaConsultada[lado] === vinho.nome) {
        return
    }
    fichaConsultada[lado] = vinho.nome
    mostrarAviso(lado, "Buscando a ficha técnica do vinho antes de estimar...")
    try {
        const dados = await chamarApi("/vinhos/ficha", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ nome: vinho.nome, tipo: vinho.tipo, alcool: vinho.alcool }),
        })
        aplicarFicha(lado, dados)
    } catch (erro) {
        mostrarAviso(lado, `Não foi possível buscar a ficha técnica (${erro.message}). Os dados serão estimados.`)
    }
}

// Lista as páginas usadas na busca da ficha técnica. Monta os links com o DOM
// (textContent) e só aceita https, para um título ou endereço vindo de fora
// não conseguir injetar HTML ou javascript na página.
const mostrarFontes = (lado, fontes) => {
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

    try {
        const dados = await chamarApi(`/vinhos/codigo/${codigo}`)
        preencherComBusca(lado, dados)
        mostrarToast("Vinho encontrado!")
    } catch (erro) {
        mostrarToast(erro.message, "erro")
    }
}

const enviarFotoRotulo = async (lado, arquivo) => {
    const formData = new FormData()
    formData.append("imagem", arquivo, arquivo.name || "rotulo.jpg")

    mostrarAviso(lado, "Lendo o rótulo...")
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
    const botao = document.getElementById("btn-comparar")
    const textoBotao = botao.innerHTML
    botao.disabled = true

    try {
        // 1) Gemini antes do modelo: completa os vinhos sem nenhum dado de laboratório
        botao.innerHTML = '<i class="fas fa-magnifying-glass me-1"></i> Buscando fichas técnicas...'
        await Promise.all(Object.keys(LADOS).map(consultarFichaSeVazio))

        // 2) Comparação com o que foi informado + o que veio da ficha técnica
        botao.innerHTML = '<i class="fas fa-scale-balanced me-1"></i> Comparando...'
        const apreciado = lerFormulario("apreciado")
        const experimentar = lerFormulario("experimentar")
        const resultado = await chamarApi("/comparacao", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ apreciado, experimentar }),
        })
        mostrarResultado(resultado, apreciado, experimentar)
    } catch (erro) {
        mostrarToast(erro.message, "erro")
    } finally {
        botao.disabled = false
        botao.innerHTML = textoBotao
    }
}

const formatarValor = (atributo, valor, estimados) => {
    if (valor === null || valor === undefined) {
        return estimados.includes(atributo)
            ? '<span class="text-muted fst-italic">estimado</span>'
            : '<span class="text-muted">-</span>'
    }
    if (atributo === "tipo") {
        return valor === 1 ? "Tinto" : "Branco"
    }
    return escaparHtml(String(valor).replace(".", ","))
}

const htmlQualidade = (avaliacao) => {
    const confianca = avaliacao.confianca !== null ? ` · ${Math.round(avaliacao.confianca * 100)}%` : ""
    return avaliacao.alta_qualidade
        ? `<span class="badge badge-alta">Alta (nota ≥ 7)${confianca}</span>`
        : `<span class="badge badge-comum">Comum${confianca}</span>`
}

const mostrarResultado = (resultado, apreciado, experimentar) => {
    document.getElementById("resultado-vazio").classList.add("d-none")
    document.getElementById("resultado").classList.remove("d-none")

    document.getElementById("veredito-emoji").textContent = VEREDITOS[resultado.veredito] || "🍷"
    document.getElementById("veredito-mensagem").textContent = resultado.mensagem

    const afinidade = Math.round(resultado.afinidade * 100)
    document.getElementById("res-afinidade").textContent = `${afinidade}%`
    document.getElementById("barra-afinidade").style.width = `${afinidade}%`

    // Nomes e qualidade prevista no topo da tabela
    let html = `
        <tr>
            <th scope="row">Nome</th>
            <td class="text-center">${escaparHtml(apreciado.nome || "Sem nome")}</td>
            <td class="text-center">${escaparHtml(experimentar.nome || "Sem nome")}</td>
        </tr>
        <tr class="linha-qualidade">
            <th scope="row">Qualidade prevista</th>
            <td class="text-center">${htmlQualidade(resultado.apreciado)}</td>
            <td class="text-center">${htmlQualidade(resultado.experimentar)}</td>
        </tr>`

    // Atributos informados em pelo menos um dos vinhos
    resultado.atributos.forEach(linha => {
        html += `
        <tr>
            <th scope="row">${NOMES_CAMPOS[linha.atributo] || escaparHtml(linha.atributo)}</th>
            <td class="text-center">${formatarValor(linha.atributo, linha.apreciado, resultado.apreciado.campos_estimados)}</td>
            <td class="text-center">${formatarValor(linha.atributo, linha.experimentar, resultado.experimentar.campos_estimados)}</td>
        </tr>`
    })
    document.getElementById("tabela-comparacao").innerHTML = html

    const estimados = new Set([
        ...resultado.apreciado.campos_estimados,
        ...resultado.experimentar.campos_estimados,
    ])
    document.getElementById("res-estimados").textContent = estimados.size
        ? `${estimados.size} atributo(s) foram estimados a partir de vinhos parecidos do dataset. ` +
          "Quanto mais dados reais, mais confiável o resultado."
        : "Todos os dados foram informados por você."

    document.getElementById("card-resultado").scrollIntoView({ behavior: "smooth" })
}


// ---------- Favoritos (guardados só no navegador) ----------

const carregarFavoritos = () => JSON.parse(localStorage.getItem(CHAVE_FAVORITOS) || "[]")

const salvarFavoritos = (favoritos) => {
    localStorage.setItem(CHAVE_FAVORITOS, JSON.stringify(favoritos))
    document.getElementById("contador-favoritos").textContent = favoritos.length
    atualizarSelectFavoritos(favoritos)
}

const descreverVinho = (vinho) => {
    const tipo = vinho.tipo === 1 ? "Tinto" : "Branco"
    const alcool = vinho.alcool !== undefined ? ` · ${vinho.alcool}%` : ""
    return `${vinho.nome || "Sem nome"} (${tipo}${alcool})`
}

const atualizarSelectFavoritos = (favoritos) => {
    const select = document.getElementById("select-favorito")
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
    const lista = document.getElementById("lista-favoritos")
    if (!favoritos.length) {
        lista.innerHTML = '<li class="list-group-item text-muted">Nenhum favorito ainda. ' +
            'Preencha o "Vinho que eu aprecio" e clique em <strong>Salvar nos favoritos</strong>.</li>'
        return
    }
    let html = ""
    favoritos.forEach((vinho, indice) => {
        const tipo = vinho.tipo === 1 ? "Tinto" : "Branco"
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

const carregarInfoModelo = async () => {
    try {
        const info = await chamarApi("/modelo")
        const f1 = Math.round(info.metricas_teste.f1 * 100)
        const acuracia = Math.round(info.metricas_teste.acuracia * 100)
        document.getElementById("info-modelo").textContent =
            `Modelo: ${info.algoritmo} treinado com o dataset Wine Quality (UCI). ` +
            `No teste: acurácia ${acuracia}% e F1 ${f1}%.`
    } catch (erro) {
        mostrarToast("API fora do ar. Rode o back-end (python app.py).", "erro")
    }
}

document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".lado-vinho").forEach(montarFormulario)
    salvarFavoritos(carregarFavoritos())
    carregarInfoModelo()

    formComparacao.addEventListener("submit", compararVinhos)
    document.getElementById("btn-salvar-favorito").addEventListener("click", salvarApreciadoNosFavoritos)
    document.getElementById("select-favorito").addEventListener("change", (evento) => {
        if (evento.target.value !== "") {
            usarFavorito(Number(evento.target.value))
        }
        evento.target.value = ""
    })
    document.getElementById("btn-favoritos").addEventListener("click", () => {
        renderizarFavoritos()
        mdb.Modal.getOrCreateInstance(document.getElementById("modal-favoritos")).show()
    })
    document.getElementById("lista-favoritos").addEventListener("click", (evento) => {
        const remover = evento.target.closest(".btn-remover")
        if (remover) {
            removerFavorito(Number(remover.dataset.indice))
            return
        }
        const usar = evento.target.closest(".btn-usar")
        if (usar) {
            usarFavorito(Number(usar.dataset.indice))
            mdb.Modal.getInstance(document.getElementById("modal-favoritos")).hide()
            mostrarToast("Favorito carregado em \"Vinho que eu aprecio\".")
        }
    })
})
