// Prova Virtual - lógica da tela

const URL_API = "http://127.0.0.1:5000"
const CHAVE_FAVORITOS = "prova_virtual_favoritos"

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
    alcool: "álcool", acucar_residual: "açúcar", acidez_fixa: "acidez fixa",
    acidez_volatil: "acidez volátil", acido_citrico: "ácido cítrico", cloretos: "cloretos",
    so2_livre: "SO₂ livre", so2_total: "SO₂ total", densidade: "densidade", ph: "pH",
    sulfatos: "sulfatos",
}

const VEREDITOS = {
    vai_gostar: "🍷😍",
    vale_arriscar: "🍷🤔",
    talvez: "🍷🙂",
    nao_e_pra_voce: "🍷🙅",
    boa_aposta: "🍷👍",
    comum: "🍷😐",
}

const formVinho = document.getElementById("form-vinho")
const avisoFonte = document.getElementById("aviso-fonte")
let ultimoVinhoAvaliado = null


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

const mostrarAviso = (texto) => {
    avisoFonte.textContent = texto
    avisoFonte.classList.remove("d-none")
}


// ---------- Formulário ----------

const montarCamposLaboratorio = () => {
    let html = ""
    CAMPOS_LABORATORIO.forEach(campo => {
        html += `
            <div class="col-sm-4">
                <div class="form-outline" data-mdb-input-init>
                    <input type="number" id="${campo.id}" class="form-control" step="${campo.passo}" min="0">
                    <label class="form-label" for="${campo.id}">${campo.rotulo}</label>
                </div>
            </div>`
    })
    const container = document.getElementById("campos-laboratorio")
    container.innerHTML = html
    container.querySelectorAll(".form-outline").forEach(el => new mdb.Input(el))
}

// Lê o formulário e devolve só os campos preenchidos
const lerFormulario = () => {
    const vinho = {
        tipo: Number(formVinho.querySelector("input[name=tipo]:checked").value),
    }
    const nome = document.getElementById("nome").value.trim()
    if (nome) {
        vinho.nome = nome
    }
    CAMPOS_NUMERICOS.forEach(id => {
        const valor = document.getElementById(id).value
        if (valor !== "") {
            vinho[id] = Number(valor)
        }
    })
    return vinho
}

// Preenche o formulário com o que veio da API (rótulo ou código de barras)
const preencherFormulario = (dados) => {
    if (dados.nome) {
        document.getElementById("nome").value = [dados.nome, dados.safra].filter(Boolean).join(" ")
    }
    if (dados.tipo === 0 || dados.tipo === 1) {
        document.getElementById(dados.tipo === 1 ? "tipo-tinto" : "tipo-branco").checked = true
    }
    if (dados.alcool !== null && dados.alcool !== undefined) {
        document.getElementById("alcool").value = dados.alcool
    }
    if (dados.acucar_residual !== null && dados.acucar_residual !== undefined) {
        document.getElementById("acucar_residual").value = dados.acucar_residual
    }
    // Atualiza a posição dos labels do MDB nos campos preenchidos
    formVinho.querySelectorAll(".form-outline").forEach(el => mdb.Input.getOrCreateInstance(el).update())

    let texto = `Dados encontrados via ${dados.fonte}.`
    if (dados.produtor) {
        texto += ` Produtor: ${dados.produtor}.`
    }
    if (dados.aviso) {
        texto += ` ${dados.aviso}`
    }
    if (dados.tipo === null || dados.tipo === undefined) {
        texto += " Confira o tipo (tinto/branco)."
    }
    mostrarAviso(texto)
}


// ---------- Busca do vinho ----------

const tratarCodigoLido = async (texto) => {
    const codigo = texto.trim()

    // QR code de rótulo eletrônico costuma ser um link: só mostramos, não abrimos sozinhos
    if (codigo.startsWith("http")) {
        mostrarAviso(`O QR code aponta para ${codigo}. Abra o link para ver os dados e digite-os abaixo.`)
        return
    }
    if (!/^\d{8,14}$/.test(codigo)) {
        mostrarAviso(`Código lido: "${codigo}". Não é um código de barras de produto.`)
        return
    }

    try {
        const dados = await chamarApi(`/vinhos/codigo/${codigo}`)
        preencherFormulario(dados)
        mostrarToast("Vinho encontrado!")
    } catch (erro) {
        mostrarToast(erro.message, "erro")
    }
}

const enviarFotoRotulo = async (arquivo) => {
    const formData = new FormData()
    formData.append("imagem", arquivo, arquivo.name || "rotulo.jpg")

    mostrarAviso("Lendo o rótulo...")
    try {
        const dados = await chamarApi("/vinhos/rotulo", { method: "POST", body: formData })
        preencherFormulario(dados)
        mostrarToast("Rótulo lido!")
    } catch (erro) {
        avisoFonte.classList.add("d-none")
        mostrarToast(erro.message, "erro")
    }
}


// ---------- Predição ----------

const provarVinho = async (evento) => {
    evento.preventDefault()
    const vinho = lerFormulario()
    const botao = document.getElementById("btn-provar")
    botao.disabled = true

    try {
        const resultado = await chamarApi("/predicao", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ vinho, favoritos: carregarFavoritos() }),
        })
        ultimoVinhoAvaliado = vinho
        mostrarResultado(resultado)
    } catch (erro) {
        mostrarToast(erro.message, "erro")
    } finally {
        botao.disabled = false
    }
}

const mostrarResultado = (resultado) => {
    document.getElementById("resultado-vazio").classList.add("d-none")
    document.getElementById("resultado").classList.remove("d-none")

    document.getElementById("veredito-emoji").textContent = VEREDITOS[resultado.veredito]
    document.getElementById("veredito-mensagem").textContent = resultado.mensagem
    document.getElementById("res-qualidade").textContent =
        resultado.alta_qualidade ? "Alta (nota ≥ 7)" : "Comum"
    document.getElementById("res-confianca").textContent =
        resultado.confianca !== null ? `${Math.round(resultado.confianca * 100)}%` : "-"

    const afinidade = resultado.afinidade
    document.getElementById("res-afinidade").textContent =
        afinidade !== null ? `${Math.round(afinidade * 100)}%` : "sem favoritos"
    document.getElementById("barra-afinidade").style.width = `${Math.round((afinidade || 0) * 100)}%`

    const estimados = resultado.campos_estimados.map(c => NOMES_CAMPOS[c]).filter(Boolean)
    document.getElementById("res-estimados").textContent = estimados.length
        ? `Estimados a partir de vinhos parecidos do dataset: ${estimados.join(", ")}. Quanto mais dados reais, mais confiável o resultado.`
        : "Todos os dados foram informados por você."
}


// ---------- Favoritos (guardados só no navegador) ----------

const carregarFavoritos = () => JSON.parse(localStorage.getItem(CHAVE_FAVORITOS) || "[]")

const salvarFavoritos = (favoritos) => {
    localStorage.setItem(CHAVE_FAVORITOS, JSON.stringify(favoritos))
    document.getElementById("contador-favoritos").textContent = favoritos.length
}

const marcarGostei = () => {
    if (!ultimoVinhoAvaliado) {
        return
    }
    const favoritos = carregarFavoritos()
    favoritos.push(ultimoVinhoAvaliado)
    salvarFavoritos(favoritos)
    mostrarToast("Adicionado aos favoritos!")
}

const renderizarFavoritos = () => {
    const favoritos = carregarFavoritos()
    const lista = document.getElementById("lista-favoritos")
    if (!favoritos.length) {
        lista.innerHTML = '<li class="list-group-item text-muted">Nenhum favorito ainda.</li>'
        return
    }
    let html = ""
    favoritos.forEach((vinho, indice) => {
        const tipo = vinho.tipo === 1 ? "Tinto" : "Branco"
        const alcool = vinho.alcool !== undefined ? ` · ${vinho.alcool}%` : ""
        html += `
            <li class="list-group-item d-flex justify-content-between align-items-center">
                <span><strong>${escaparHtml(vinho.nome || "Sem nome")}</strong><br>
                <small class="text-muted">${tipo}${alcool}</small></span>
                <button type="button" class="btn btn-link text-danger btn-remover" data-indice="${indice}">
                    <i class="fas fa-trash"></i>
                </button>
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
    montarCamposLaboratorio()
    salvarFavoritos(carregarFavoritos())
    carregarInfoModelo()

    formVinho.addEventListener("submit", provarVinho)
    document.getElementById("btn-ler-codigo").addEventListener("click", () => abrirLeitorCodigo(tratarCodigoLido))
    document.getElementById("btn-foto-rotulo").addEventListener("click", () => abrirCameraRotulo(enviarFotoRotulo))
    document.getElementById("input-arquivo-rotulo").addEventListener("change", (evento) => {
        const arquivo = evento.target.files[0]
        if (arquivo) {
            enviarFotoRotulo(arquivo)
        }
        evento.target.value = ""
    })
    document.getElementById("btn-laboratorio").addEventListener("click", () => {
        document.getElementById("campos-laboratorio").classList.toggle("d-none")
    })
    document.getElementById("btn-gostei").addEventListener("click", marcarGostei)
    document.getElementById("btn-favoritos").addEventListener("click", () => {
        renderizarFavoritos()
        mdb.Modal.getOrCreateInstance(document.getElementById("modal-favoritos")).show()
    })
    document.getElementById("lista-favoritos").addEventListener("click", (evento) => {
        const botao = evento.target.closest(".btn-remover")
        if (botao) {
            removerFavorito(Number(botao.dataset.indice))
        }
    })
})
