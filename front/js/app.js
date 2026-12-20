// Prova Virtual - navegação entre as telas da página única
//
// Cada tela é um <main id="tela-..."> do index.html; só uma fica visível.
// A tela atual fica no endereço (#analise, #lote), então o "voltar" do navegador funciona.

const mostrarTela = () => {
    const nome = location.hash.slice(1)
    const tela = TELAS[nome] ? nome : "analise"

    Object.keys(TELAS).forEach(t => {
        document.getElementById(`tela-${t}`).classList.toggle("d-none", t !== tela)
    })
    // O botão da tela atual fica destacado no menu
    document.querySelectorAll("[data-link-tela]").forEach(link => {
        link.classList.toggle("active", link.dataset.linkTela === tela)
    })
    subtitulo.textContent = TELAS[tela]
}

document.addEventListener("DOMContentLoaded", async () => {
    iniciarTelaAnalise()
    iniciarTelaLote()
    mostrarTela()
    window.addEventListener("hashchange", mostrarTela)
    // As faixas embaixo dos campos vêm do modelo em uso
    const info = await carregarInfoModelo()
    if (info) {
        mostrarFaixasNosCampos(info.faixas)
    }
})
