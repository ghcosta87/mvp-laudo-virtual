// Prova Virtual - navegação entre as telas da página única
//
// Cada tela é um <main id="tela-..."> do index.html; só uma fica visível.
// A tela atual fica no endereço (#comparar, #procurar), então o "voltar" do navegador funciona.

const TELAS = {
    inicio: "Descubra se vale abrir a garrafa antes de abrir a garrafa.",
    comparar: "Compare um vinho que você já aprecia com outro que quer experimentar e descubra se vale abrir a garrafa.",
    procurar: "Procure vinhos por nome, uva ou região. O modelo classifica cada um em qualidade baixa, média ou alta.",
}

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
    document.getElementById("cabecalho").classList.toggle("cabecalho-inicio", tela === "inicio")
    document.getElementById("logo").classList.toggle("logo-grande", tela === "inicio")
    document.getElementById("subtitulo").textContent = TELAS[tela]
    window.scrollTo(0, 0)
    if (tela !== "comparar") {
        fecharCamera()  // não deixa a câmera ligada numa tela escondida
    }
}

document.addEventListener("DOMContentLoaded", () => {
    carregarInfoModelo()
    mostrarTela()
    window.addEventListener("hashchange", mostrarTela)
})
