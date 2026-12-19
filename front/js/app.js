// Prova Virtual - navegação entre as telas da página única
//
// Cada tela é um <main id="tela-..."> do index.html; só uma fica visível.
// A tela atual fica no endereço (#avaliar, #comparar, #procurar), então o "voltar" do navegador funciona.

const mostrarTela = () => {
    const nome = location.hash.slice(1)
    const tela = TELAS[nome] ? nome : "inicio"

    Object.keys(TELAS).forEach(t => {
        document.getElementById(`tela-${t}`).classList.toggle("d-none", t !== tela)
    })
    // O link da tela atual some do menu; na inicial, o cabeçalho fica maior
    document.querySelectorAll("[data-link-tela]").forEach(link => {
        link.classList.toggle("d-none", link.dataset.linkTela === tela)
    })
    cabecalho.classList.toggle("cabecalho-inicio", tela === "inicio")
    tituloLogo.classList.toggle("logo-grande", tela === "inicio")
    subtitulo.textContent = TELAS[tela]
    window.scrollTo(0, 0)
    // Não deixa a câmera ligada numa tela sem formulário de vinho
    if (!TELAS_COM_CAMERA.includes(tela)) {
        fecharCamera()
    }
}

document.addEventListener("DOMContentLoaded", async () => {
    mostrarTela()
    window.addEventListener("hashchange", mostrarTela)
    // As listas de país e uva dos formulários vêm do modelo em uso
    const info = await carregarInfoModelo()
    if (info) {
        preencherListasDoModelo(info.categorias)
    }
})
