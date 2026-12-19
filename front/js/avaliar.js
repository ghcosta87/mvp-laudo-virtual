// Prova Virtual - tela "Esse vinho é bom?": o modelo de machine learning prevê se a nota
// que o público tende a dar ao vinho fica acima ou abaixo da média. Usa o formulário do comparar.js e a rota /predicao, sem favoritos.
//
// A resposta mostra só a classe (acima ou abaixo da média), separa o que o modelo recebeu da avaliação
// real do público (encontrada na internet, só para conferir) e diz se o modelo acertou.

const avaliarVinho = async (evento) => {
    evento.preventDefault()
    const botao = btnAvaliar
    botao.disabled = true

    try {
        // 1) Gemini antes do modelo: completa o vinho se ele tem nome e não tem corpo nem acidez
        iniciarEspera(botao, MENSAGENS_ESPERA.ficha)
        await consultarFichaSeVazio(FORMULARIO_AVALIAR)

        // 2) Previsão do modelo com o que foi informado + o que veio da ficha do vinho
        iniciarEspera(botao, MENSAGENS_ESPERA.avaliar)
        const vinho = lerFormulario(FORMULARIO_AVALIAR)
        const resultado = await chamarApi("/predicao", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ vinho, favoritos: [] }),
        })
        mostrarResultadoAvaliacao(resultado, vinho)
    } catch (erro) {
        mostrarToast(erro.message, "erro")
    } finally {
        botao.disabled = false
        pararEspera(botao)
    }
}

// Selo só com o nome da classe: "Acima da média" ou "Abaixo da média" (sem a nota)
const htmlFaixa = (faixa) => {
    const dados = FAIXAS[faixa]
    return dados ? `<span class="badge ${dados.classe}">${dados.texto}</span>` : ""
}

// Ícone de informação com o nome do vinho (o nome não vai para o modelo, por isso fica fora da tabela).
// O texto entra como texto puro no popover (html: false), sem risco de injetar HTML.
const mostrarInfoDoVinho = (nome) => {
    mdb.Popover.getInstance(avaliacaoInfo)?.dispose()
    avaliacaoInfo.classList.toggle("d-none", !nome)
    if (nome) {
        new mdb.Popover(avaliacaoInfo, {
            content: `Dados do vinho "${nome}" encontrados.`,
            trigger: "focus",
            placement: "top",
        })
    }
}

// Compara a previsão com a avaliação real do público, convertida para a mesma classe
const mostrarConferencia = (faixaPrevista) => {
    const nota = notaPublico[FORMULARIO_AVALIAR]
    const faixaPublico = faixaDaNota(nota)
    avaliacaoConferir.classList.toggle("d-none", !faixaPublico)
    if (!faixaPublico) {
        return
    }
    avaliacaoPublico.innerHTML = `Público (${escaparHtml(nota.fonte || "internet")}): ${htmlFaixa(faixaPublico)}`
    const acertou = faixaPublico === faixaPrevista
    avaliacaoAcerto.className = `mb-0 fw-semibold ${acertou ? "acerto-sim" : "acerto-nao"}`
    avaliacaoAcerto.textContent = acertou
        ? "✔ O modelo acertou."
        : `✘ O modelo errou: previu ${FAIXAS[faixaPrevista].texto.toLowerCase()}.`
}

const mostrarResultadoAvaliacao = (resultado, vinho) => {
    avaliacaoVazia.classList.add("d-none")
    resultadoAvaliacao.classList.remove("d-none")

    const resposta = RESPOSTAS_FAIXA[resultado.faixa]
    avaliacaoEmoji.textContent = resposta.emoji
    avaliacaoTitulo.textContent = resposta.titulo
    avaliacaoFaixa.innerHTML = htmlFaixa(resultado.faixa)

    // A confiança só aparece se o algoritmo calcular (o SVM, por exemplo, não calcula)
    avaliacaoDetalhe.textContent = temValor(resultado.confianca)
        ? `Confiança do modelo: ${Math.round(resultado.confianca * 100)}%.`
        : ""

    mostrarInfoDoVinho(vinho.nome)
    mostrarConferencia(resultado.faixa)

    // Só as características usadas pelo modelo: informadas ou estimadas
    let html = ""
    Object.keys(NOMES_CAMPOS).forEach(atributo => {
        html += `
        <tr>
            <th scope="row">${NOMES_CAMPOS[atributo]}</th>
            <td>${formatarValor(atributo, vinho[atributo], resultado)}</td>
        </tr>`
    })
    tabelaAvaliacao.innerHTML = html

    const estimados = resultado.campos_estimados.length
    avaliacaoEstimados.textContent = estimados
        ? `${estimados} característica(s) foram estimadas a partir de vinhos parecidos do dataset. ` +
          "Quanto mais dados reais, mais confiável a previsão."
        : "Álcool, corpo e acidez foram informados."

    cardAvaliacao.scrollIntoView({ behavior: "smooth" })
}

document.addEventListener("DOMContentLoaded", () => {
    formAvaliacao.addEventListener("submit", avaliarVinho)
})
