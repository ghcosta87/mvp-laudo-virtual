// Prova Virtual - tela "Esse vinho é bom?": o modelo de machine learning prevê a faixa da nota
// que o público tende a dar ao vinho. Usa o formulário do comparar.js e a rota /predicao, sem favoritos.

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

const mostrarResultadoAvaliacao = (resultado, vinho) => {
    avaliacaoVazia.classList.add("d-none")
    resultadoAvaliacao.classList.remove("d-none")

    const resposta = RESPOSTAS_FAIXA[resultado.faixa]
    avaliacaoEmoji.textContent = resposta.emoji
    avaliacaoTitulo.textContent = resposta.titulo
    avaliacaoFaixa.innerHTML = htmlQualidade(resultado)

    // Explica a previsão: a faixa da nota média (escala de 1 a 5) e a confiança, se o algoritmo calcular
    let detalhe = `Nota média prevista: ${FAIXAS[resultado.faixa].detalhe.replace("média ", "")}, numa escala de 1 a 5.`
    if (temValor(resultado.confianca)) {
        detalhe += ` Confiança do modelo: ${Math.round(resultado.confianca * 100)}%.`
    }
    avaliacaoDetalhe.textContent = detalhe

    // Nome, nota do público (se a busca encontrou) e as características usadas pelo modelo
    let html = `
        <tr>
            <th scope="row">Nome</th>
            <td>${escaparHtml(vinho.nome || "Sem nome")}</td>
        </tr>`
    if (notaPublico[FORMULARIO_AVALIAR]) {
        html += `
        <tr>
            <th scope="row">Nota do público</th>
            <td>${htmlNotaPublico(notaPublico[FORMULARIO_AVALIAR])}</td>
        </tr>`
    }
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
