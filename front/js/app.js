// Laudo Virtual - início da página

document.addEventListener("DOMContentLoaded", async () => {
    iniciarTelaAnalise()
    // Os limites das barras e o rodapé vêm do modelo em uso
    const info = await carregarInfoModelo()
    if (info) {
        mostrarFaixasNosCampos(info.faixas)
    }
})
