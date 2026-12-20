// Laudo Virtual - tela "Análise em lote": lê um arquivo CSV com várias amostras no navegador,
// envia para a rota /predicao/lote e mostra o resultado de cada uma (com download em CSV).
//
// O arquivo pode vir com os nomes da tela (acidez_fixa...) ou com os do Wine Quality original (fixed acidity...).
// Se tiver a coluna "quality" (nota real), a tela confere quantas previsões acertaram.

let ultimoLote = null  // amostras e resultados do último envio, para o download

// Separa uma linha do CSV e tira as aspas: '"fixed acidity";"pH"' -> ["fixed acidity", "pH"]
const separarLinha = (linha, separador) => linha.split(separador).map(v => v.trim().replace(/^"|"$/g, "").trim())

// Lê o texto do CSV. Devolve { amostras, temQualidade } ou lança um erro com a linha do problema.
const lerCsv = (texto, tipoFixo) => {
    const linhas = texto.split(/\r?\n/).filter(l => l.trim())
    if (linhas.length < 2) {
        throw new Error("O arquivo precisa ter o cabeçalho e pelo menos uma amostra.")
    }
    const separador = linhas[0].includes(";") ? ";" : ","
    const colunas = separarLinha(linhas[0], separador).map(c => COLUNAS_CSV[c.toLowerCase()] || null)

    const faltando = MEDIDAS.filter(m => !colunas.includes(m))
    if (faltando.length) {
        throw new Error(`Faltam colunas no arquivo: ${faltando.map(m => CAMPOS[m].rotulo).join(", ")}.`)
    }
    if (tipoFixo === "coluna" && !colunas.includes("tipo")) {
        throw new Error('O arquivo não tem a coluna "tipo": escolha se as amostras são tintas ou brancas.')
    }
    const maximo = infoDoModelo?.max_amostras_lote ?? MAX_AMOSTRAS_PADRAO
    if (linhas.length - 1 > maximo) {
        throw new Error(`Arquivo grande demais: envie até ${maximo.toLocaleString("pt-BR")} amostras por vez.`)
    }

    const amostras = linhas.slice(1).map((linha, indice) => {
        const valores = separarLinha(linha, separador)
        const amostra = { identificacao: null }
        colunas.forEach((coluna, posicao) => {
            if (!coluna) {
                return  // coluna que o modelo não usa
            }
            const valor = valores[posicao] ?? ""
            if (coluna === "identificacao") {
                amostra.identificacao = valor.slice(0, 60) || null
            } else if (coluna === "tipo") {
                amostra.tipo = TIPOS_CSV[valor.toLowerCase()]
            } else {
                // Com ponto e vírgula, o decimal pode vir com vírgula (padrão brasileiro): "0,9978"
                const numero = Number(separador === ";" ? valor.replace(",", ".") : valor)
                if (valor === "" || Number.isNaN(numero)) {
                    throw new Error(`Linha ${indice + 2}: valor inválido em "${CAMPOS[coluna]?.rotulo || coluna}".`)
                }
                amostra[coluna] = numero
            }
        })
        if (tipoFixo !== "coluna") {
            amostra.tipo = tipoFixo
        }
        if (!amostra.tipo) {
            throw new Error(`Linha ${indice + 2}: tipo inválido (use tinto ou branco).`)
        }
        return amostra
    })
    return { amostras, temQualidade: colunas.includes("qualidade") }
}

const analisarLote = async () => {
    const arquivo = arquivoLote.files[0]
    if (!arquivo) {
        mostrarToast("Escolha um arquivo CSV.", "erro")
        return
    }
    btnLote.disabled = true
    iniciarEspera(btnLote, MENSAGENS_ESPERA_LOTE)
    try {
        const { amostras, temQualidade } = lerCsv(await arquivo.text(), tipoLote.value)
        // A nota real (se houver) fica só no navegador: a API recebe apenas as medidas
        const paraApi = amostras.map(({ qualidade, ...medidas }) => medidas)
        const resposta = await enviarJson("/predicao/lote", { amostras: paraApi })
        ultimoLote = { amostras, temQualidade, resposta, nome: arquivo.name }
        mostrarLote(ultimoLote)
    } catch (erro) {
        mostrarToast(erro.message, "erro")
    } finally {
        pararEspera(btnLote)
        btnLote.disabled = false
    }
}

const notaDeCorte = () => infoDoModelo?.nota_corte ?? NOTA_CORTE_PADRAO

const mostrarLote = ({ amostras, temQualidade, resposta }) => {
    loteTotal.textContent = resposta.total.toLocaleString("pt-BR")
    loteSim.textContent = resposta.bem_recebidas.toLocaleString("pt-BR")
    loteNao.textContent = resposta.nao_bem_recebidas.toLocaleString("pt-BR")

    // Conferência com a nota real, quando o arquivo traz a coluna quality
    loteConferencia.classList.toggle("d-none", !temQualidade)
    if (temQualidade) {
        const acertos = resposta.resultados.filter((r, i) => (amostras[i].qualidade >= notaDeCorte()) === r.bem_recebido).length
        loteConferencia.innerHTML =
            `<i class="fas fa-clipboard-check me-1"></i> O arquivo tem a nota real (<code>quality</code>): ` +
            `o modelo acertou <strong>${acertos.toLocaleString("pt-BR")} de ${resposta.total.toLocaleString("pt-BR")}</strong> ` +
            `(${Math.round((acertos / resposta.total) * 100)}%). Se o arquivo for o original do Wine Quality, parte das ` +
            "amostras foi usada no treino e esse acerto fica otimista: o desempenho honesto é o do teste, no rodapé."
    }

    const comAviso = resposta.resultados.filter(r => r.avisos.length).length
    loteAvisos.classList.toggle("d-none", comAviso === 0)
    loteAvisos.innerHTML = `<i class="fas fa-triangle-exclamation me-1"></i> ${comAviso} amostra(s) têm medidas fora da ` +
        "faixa dos vinhos do treino: a previsão delas é menos confiável (veja a coluna Avisos)."

    const colunas = ["#", "Identificação", "Tipo", "Previsão", ...(temQualidade ? ["Nota real", "Acertou?"] : []), "Avisos"]
    cabecalhoLote.innerHTML = colunas.map(c => `<th scope="col">${c}</th>`).join("")
    tabelaLote.innerHTML = resposta.resultados.slice(0, LINHAS_TABELA_LOTE)
        .map((r, i) => htmlLinhaLote(r, amostras[i], i, temQualidade)).join("") +
        (resposta.total > LINHAS_TABELA_LOTE
            ? `<tr><td colspan="${colunas.length}" class="text-muted small text-center">Mostrando ${LINHAS_TABELA_LOTE} de ` +
              `${resposta.total}. O CSV baixado tem todas as amostras.</td></tr>`
            : "")

    loteVazio.classList.add("d-none")
    resultadoLote.classList.remove("d-none")
}

const htmlLinhaLote = (resultado, amostra, indice, temQualidade) => {
    const classe = CLASSES[resultado.classe]
    const selo = `<span class="badge ${classe.classe}">${classe.curto}</span>`
    let conferencia = ""
    if (temQualidade) {
        const acertou = (amostra.qualidade >= notaDeCorte()) === resultado.bem_recebido
        conferencia = `<td>${formatarNumero(amostra.qualidade)}</td>` +
            `<td>${acertou ? '<span class="text-sim">✔</span>' : '<span class="text-nao">✘</span>'}</td>`
    }
    const avisos = resultado.avisos.map(traduzirAviso).join(" ")
    return `<tr>
        <td class="text-muted">${indice + 1}</td>
        <td>${escaparHtml(amostra.identificacao || "")}</td>
        <td>${amostra.tipo === "tinto" ? "Tinto" : "Branco"}</td>
        <td>${selo}</td>
        ${conferencia}
        <td class="small text-muted">${avisos ? `<span title="${escaparHtml(avisos)}"><i class="fas fa-triangle-exclamation text-warning"></i> ${resultado.avisos.length}</span>` : ""}</td>
    </tr>`
}

// CSV com as amostras enviadas + a previsão de cada uma (separador ";" e vírgula decimal, para abrir no Excel)
const baixarResultadoLote = () => {
    if (!ultimoLote) {
        return
    }
    const { amostras, temQualidade, resposta, nome } = ultimoLote
    const cabecalho = ["identificacao", "tipo", ...MEDIDAS, ...(temQualidade ? ["qualidade"] : []), "previsao", "avisos"]
    const celula = (valor) => (typeof valor === "number" ? String(valor).replace(".", ",") : `"${String(valor ?? "").replace(/"/g, '""')}"`)
    const linhas = resposta.resultados.map((r, i) => {
        const a = amostras[i]
        return [a.identificacao, a.tipo, ...MEDIDAS.map(m => a[m]), ...(temQualidade ? [a.qualidade] : []),
            CLASSES[r.classe].curto, r.avisos.map(traduzirAviso).join(" | ")].map(celula).join(";")
    })
    baixarArquivo(`previsoes_${nome.replace(/\.csv$/i, "")}.csv`, [cabecalho.join(";"), ...linhas].join("\n"))
}

// Planilha modelo: cabeçalho com os nomes aceitos e as duas amostras de exemplo
const baixarModeloCsv = () => {
    const cabecalho = ["identificacao", "tipo", ...MEDIDAS]
    const linhas = Object.entries(EXEMPLOS).map(([tipo, medidas]) =>
        [`Exemplo ${tipo}`, tipo, ...MEDIDAS.map(m => String(medidas[m]).replace(".", ","))].join(";"))
    baixarArquivo("modelo_analises.csv", [cabecalho.join(";"), ...linhas].join("\n"))
}

const iniciarTelaLote = () => {
    btnLote.addEventListener("click", analisarLote)
    btnBaixarLote.addEventListener("click", baixarResultadoLote)
    btnModeloCsv.addEventListener("click", baixarModeloCsv)
}
