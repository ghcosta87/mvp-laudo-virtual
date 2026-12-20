// Prova Virtual - tela "Nova análise": as medidas de laboratório de uma amostra vão para a rota /predicao,
// e o modelo responde se o vinho tende a ser bem recebido (nota dos especialistas >= 6).
//
// Cada medida tem um campo numérico, uma barra (de mínimo a máximo dos vinhos do treino) e setas − e +.
// Com as 11 medidas preenchidas, qualquer mudança refaz a previsão sozinha: dá para ver na hora
// o efeito de subir o álcool ou baixar a acidez volátil.

let ultimaRequisicao = 0   // número da última previsão pedida: respostas antigas que chegam depois são ignoradas
let relogioPrevisao = null // atraso curto para não chamar a API a cada pixel da barra

// Campos das medidas, agrupados (Acidez; Açúcar, álcool e densidade; Conservantes e sais)
const montarCampos = () => {
    camposMedidas.innerHTML = Object.entries(GRUPOS).map(([grupo, titulo]) => `
        <fieldset class="mt-3">
            <legend class="legenda-grupo">${titulo}</legend>
            <div class="row g-2">
                ${MEDIDAS.filter(m => CAMPOS[m].grupo === grupo).map(htmlCampo).join("")}
            </div>
        </fieldset>`).join("")
}

const htmlCampo = (medida) => {
    const { rotulo, unidade, passo } = CAMPOS[medida]
    return `
        <div class="col-12">
            <div class="medida" data-medida="${medida}">
                <div class="d-flex justify-content-between align-items-center mb-1">
                    <label class="rotulo-medida" for="campo-${medida}">${rotulo}</label>
                    <div class="valor-medida">
                        <input type="number" class="form-control form-control-sm campo-numero" id="campo-${medida}"
                            name="${medida}" step="${passo}" min="0" inputmode="decimal" required>
                        <span class="unidade">${unidade}</span>
                    </div>
                </div>
                <div class="controle-medida">
                    <button type="button" class="btn-passo" data-passo="-1" aria-label="Diminuir ${rotulo}">
                        <i class="fas fa-minus"></i>
                    </button>
                    <input type="range" class="form-range barra-medida" id="barra-${medida}" step="${passo}"
                        aria-label="${rotulo}" tabindex="-1">
                    <button type="button" class="btn-passo" data-passo="1" aria-label="Aumentar ${rotulo}">
                        <i class="fas fa-plus"></i>
                    </button>
                </div>
                <div class="faixa-campo" id="faixa-${medida}"></div>
            </div>
        </div>`
}

// Faixa de cada medida nos vinhos do treino (vinda da API): limites da barra e texto embaixo dela
const mostrarFaixasNosCampos = (faixas) => {
    MEDIDAS.forEach(medida => {
        const [minimo, maximo] = faixas[medida]
        const barra = document.getElementById(`barra-${medida}`)
        barra.min = minimo
        barra.max = maximo
        sincronizarBarra(medida)
        document.getElementById(`faixa-${medida}`).innerHTML =
            `<span>mín. ${formatarNumero(minimo)}</span><span>máx. ${formatarNumero(maximo)}</span>`
        document.getElementById(`faixa-${medida}`).title = "Menor e maior valor desta medida nos vinhos do treino"
    })
}

// Casas decimais do passo ou do mínimo da barra, o que for maior: 0.001 -> 3 (para o + e o − não gerarem
// 0,30000000000000004, e para a barra da densidade, que começa em 0,98711, não perder a última casa)
const casas = (numero) => (String(numero).split(".")[1] || "").length
const casasDoPasso = (medida) => Math.max(casas(CAMPOS[medida].passo), casas(document.getElementById(`barra-${medida}`).min))

const campoDe = (medida) => document.getElementById(`campo-${medida}`)

// A barra acompanha o número; sem número, ela fica apagada no meio
const sincronizarBarra = (medida) => {
    const barra = document.getElementById(`barra-${medida}`)
    const valor = campoDe(medida).valueAsNumber
    const vazio = Number.isNaN(valor)
    barra.classList.toggle("barra-vazia", vazio)
    if (!vazio) {
        barra.value = valor  // fora da faixa, a barra fica no extremo (o aviso da API explica)
    }
    const minimo = Number(barra.min || 0)
    const maximo = Number(barra.max || 1)
    const posicao = vazio ? 50 : Math.min(100, Math.max(0, ((valor - minimo) / (maximo - minimo)) * 100))
    barra.style.setProperty("--preenchido", `${posicao}%`)
}

// Muda o valor de uma medida (pela barra ou pelas setas) e agenda uma nova previsão
const definirValor = (medida, valor) => {
    campoDe(medida).value = Number(valor.toFixed(casasDoPasso(medida)))
    campoDe(medida).classList.remove("is-invalid")
    sincronizarBarra(medida)
    agendarPrevisao()
}

const andarUmPasso = (medida, direcao) => {
    const campo = campoDe(medida)
    const barra = document.getElementById(`barra-${medida}`)
    const atual = Number.isNaN(campo.valueAsNumber) ? (Number(barra.min) + Number(barra.max)) / 2 : campo.valueAsNumber
    definirValor(medida, Math.max(0, atual + direcao * CAMPOS[medida].passo))
}

// Segurar a seta repete o passo (como num equipamento de laboratório)
const ligarSetas = () => {
    camposMedidas.addEventListener("pointerdown", (evento) => {
        const botao = evento.target.closest(".btn-passo")
        if (!botao) {
            return
        }
        evento.preventDefault()
        const medida = botao.closest(".medida").dataset.medida
        const direcao = Number(botao.dataset.passo)
        andarUmPasso(medida, direcao)
        let repetidor = null
        const atraso = setTimeout(() => { repetidor = setInterval(() => andarUmPasso(medida, direcao), 70) }, 400)
        const parar = () => {
            clearTimeout(atraso)
            clearInterval(repetidor)
            window.removeEventListener("pointerup", parar)
            window.removeEventListener("pointercancel", parar)
        }
        window.addEventListener("pointerup", parar)
        window.addEventListener("pointercancel", parar)
    })
    // Pelo teclado, Enter ou espaço na seta também anda um passo
    camposMedidas.addEventListener("keydown", (evento) => {
        const botao = evento.target.closest(".btn-passo")
        if (botao && (evento.key === "Enter" || evento.key === " ")) {
            evento.preventDefault()
            andarUmPasso(botao.closest(".medida").dataset.medida, Number(botao.dataset.passo))
        }
    })
}

const tipoEscolhido = () => formAnalise.querySelector("input[name=tipo]:checked").value

// Lê o formulário. Com `marcar`, os campos vazios ficam em vermelho. Devolve { amostra, vazios }.
const lerAmostra = (marcar) => {
    const amostra = { tipo: tipoEscolhido(), identificacao: campoIdentificacao.value.trim() || null }
    const vazios = []
    MEDIDAS.forEach(medida => {
        const valor = campoDe(medida).valueAsNumber
        if (marcar) {
            campoDe(medida).classList.toggle("is-invalid", Number.isNaN(valor))
        }
        if (Number.isNaN(valor)) {
            vazios.push(CAMPOS[medida].rotulo)
        } else {
            amostra[medida] = valor
        }
    })
    return { amostra, vazios }
}

// Previsão automática: só roda com as 11 medidas preenchidas
const agendarPrevisao = () => {
    clearTimeout(relogioPrevisao)
    relogioPrevisao = setTimeout(() => {
        const { amostra, vazios } = lerAmostra(false)
        atualizarStatus(vazios.length
            ? `Faltam ${vazios.length} medida(s) para a previsão automática.`
            : null)
        if (!vazios.length) {
            prever(amostra)
        }
    }, 250)
}

const atualizarStatus = (texto, ocupado = false) => {
    statusAnalise.innerHTML = ocupado
        ? '<span class="spinner-border spinner-border-sm me-1"></span> Recalculando...'
        : escaparHtml(texto || "Previsão atualizada a cada mudança nas medidas.")
}

const prever = async (amostra) => {
    const numero = ++ultimaRequisicao
    atualizarStatus(null, true)
    try {
        const resultado = await enviarJson("/predicao", amostra)
        if (numero === ultimaRequisicao) {
            mostrarResultado(resultado, amostra)
            atualizarStatus(null)
        }
    } catch (erro) {
        if (numero === ultimaRequisicao) {
            mostrarErroNoLaudo(erro.message)
            atualizarStatus(null)
        }
    }
}

// Botão "Prever aceitação": marca os campos vazios e avisa o que falta
const analisarAmostra = (evento) => {
    evento.preventDefault()
    const { amostra, vazios } = lerAmostra(true)
    if (vazios.length) {
        mostrarToast(`Preencha todas as medidas. Faltam: ${vazios.join(", ")}.`, "erro")
        return
    }
    prever(amostra)
}

// Erro da API (ex.: SO2 livre maior que o total) aparece no laudo, sem toast a cada movimento da barra
const mostrarErroNoLaudo = (mensagem) => {
    erroAnalise.textContent = mensagem
    erroAnalise.classList.remove("d-none")
    analiseVazia.classList.add("d-none")
    resultadoAnalise.classList.add("d-none")
}

let classeAnterior = null

const mostrarResultado = (resultado, amostra) => {
    const classe = CLASSES[resultado.classe]
    erroAnalise.classList.add("d-none")
    resultadoIdentificacao.textContent = amostra.identificacao || "sem identificação"
    resultadoHora.textContent = new Date().toLocaleString("pt-BR")
    resultadoVeredito.className = `veredito ${classe.classe}`
    resultadoIcone.innerHTML = `<i class="fas ${classe.icone}"></i>`
    resultadoTitulo.textContent = classe.titulo
    resultadoDescricao.textContent = resultado.descricao
    // Quando a previsão muda de classe, o laudo pisca para chamar a atenção
    if (classeAnterior && classeAnterior !== resultado.classe) {
        resultadoVeredito.classList.add("veredito-mudou")
    }
    classeAnterior = resultado.classe

    resultadoAvisos.classList.toggle("d-none", resultado.avisos.length === 0)
    resultadoAvisos.innerHTML = resultado.avisos.length
        ? '<i class="fas fa-triangle-exclamation me-1"></i>' +
          resultado.avisos.map(a => escaparHtml(traduzirAviso(a))).join("<br>")
        : ""

    resultadoTipo.textContent = amostra.tipo === "tinto" ? "tintos" : "brancos"
    tabelaComparacao.innerHTML = resultado.comparacao.map(htmlLinhaComparacao).join("")

    analiseVazia.classList.add("d-none")
    resultadoAnalise.classList.remove("d-none")
}

// Uma linha da tabela: a medida da amostra, as duas medianas e de qual delas a amostra está mais perto
const htmlLinhaComparacao = ({ atributo, valor, mediana_bem_recebidos: sim, mediana_demais: nao }) => {
    let perto = '<span class="text-muted">—</span>'  // medianas iguais: a medida não separa os grupos
    if (sim !== nao) {
        perto = Math.abs(valor - sim) <= Math.abs(valor - nao)
            ? '<span class="text-sim"><i class="fas fa-circle-check"></i> bem recebidos</span>'
            : '<span class="text-nao"><i class="fas fa-circle-xmark"></i> demais</span>'
    }
    return `<tr>
        <th scope="row" class="fw-normal">${nomeMedida(atributo)}</th>
        <td class="text-end numero fw-bold">${formatarNumero(valor)}</td>
        <td class="text-end numero">${formatarNumero(sim)}</td>
        <td class="text-end numero">${formatarNumero(nao)}</td>
        <td class="text-center small">${perto}</td>
    </tr>`
}

// Botões "Exemplo tinto" e "Exemplo branco": preenchem o formulário com uma amostra real do teste
const preencherExemplo = (tipo) => {
    document.getElementById(`tipo-${tipo}`).checked = true
    campoIdentificacao.value = `Exemplo ${tipo}`
    MEDIDAS.forEach(medida => {
        campoDe(medida).value = EXEMPLOS[tipo][medida]
        campoDe(medida).classList.remove("is-invalid")
        sincronizarBarra(medida)
    })
    agendarPrevisao()
}

const limparAnalise = () => {
    // O reset do formulário limpa os campos depois deste evento: espera um instante para sincronizar as barras
    setTimeout(() => {
        ultimaRequisicao++
        classeAnterior = null
        formAnalise.querySelectorAll(".is-invalid").forEach(campo => campo.classList.remove("is-invalid"))
        MEDIDAS.forEach(sincronizarBarra)
        resultadoAnalise.classList.add("d-none")
        erroAnalise.classList.add("d-none")
        analiseVazia.classList.remove("d-none")
        atualizarStatus("Preencha as 11 medidas: depois disso, a previsão se atualiza sozinha.")
    })
}

const iniciarTelaAnalise = () => {
    montarCampos()
    ligarSetas()
    formAnalise.addEventListener("submit", analisarAmostra)
    formAnalise.addEventListener("reset", limparAnalise)
    formAnalise.querySelectorAll("[data-exemplo]").forEach(botao => {
        botao.addEventListener("click", () => preencherExemplo(botao.dataset.exemplo))
    })
    // Barra -> número; número digitado -> barra. Tipo e medidas refazem a previsão.
    camposMedidas.addEventListener("input", (evento) => {
        const medida = evento.target.closest(".medida")?.dataset.medida
        if (!medida) {
            return
        }
        if (evento.target.classList.contains("barra-medida")) {
            definirValor(medida, Number(evento.target.value))
        } else {
            evento.target.classList.remove("is-invalid")
            sincronizarBarra(medida)
            agendarPrevisao()
        }
    })
    formAnalise.querySelectorAll("input[name=tipo]").forEach(r => r.addEventListener("change", agendarPrevisao))
    resultadoVeredito.addEventListener("animationend", () => resultadoVeredito.classList.remove("veredito-mudou"))
    atualizarStatus("Preencha as 11 medidas: depois disso, a previsão se atualiza sozinha.")
}
