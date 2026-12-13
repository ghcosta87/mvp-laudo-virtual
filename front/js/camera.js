// Câmera: leitura de código de barras / QR code e foto do rótulo.
// Funciona em localhost ou https (o navegador bloqueia a câmera em http comum).

const areaCamera = document.getElementById("area-camera")
const videoRotulo = document.getElementById("video-rotulo")
const canvasRotulo = document.getElementById("canvas-rotulo")
const btnCapturar = document.getElementById("btn-capturar")
const cameraDestino = document.getElementById("camera-destino")

let leitorCodigo = null      // instância do Html5Qrcode
let streamRotulo = null      // stream da câmera para a foto do rótulo
let aoCapturarFoto = null    // callback chamado com a foto capturada

// Mostra na área da câmera para qual vinho a leitura vai e rola a tela até ela
const mostrarAreaCamera = (destino) => {
    cameraDestino.textContent = destino ? `Lendo dados para: ${destino}` : ""
    areaCamera.classList.remove("d-none")
    areaCamera.scrollIntoView({ behavior: "smooth" })
}

// Abre a câmera e chama aoLer(texto) quando encontrar um código de barras ou QR code
const abrirLeitorCodigo = async (aoLer, destino) => {
    await fecharCamera()
    mostrarAreaCamera(destino)

    leitorCodigo = new Html5Qrcode("leitor-codigo")
    try {
        await leitorCodigo.start(
            { facingMode: "environment" },
            { fps: 10, qrbox: { width: 260, height: 160 } },
            async (textoLido) => {
                await fecharCamera()
                aoLer(textoLido)
            }
        )
    } catch (erro) {
        await fecharCamera()
        mostrarToast("Não foi possível abrir a câmera. Verifique a permissão do navegador.", "erro")
    }
}

// Abre a câmera em modo vídeo; o botão Capturar tira a foto e chama aoCapturar(blob)
const abrirCameraRotulo = async (aoCapturar, destino) => {
    await fecharCamera()
    try {
        streamRotulo = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: "environment", width: { ideal: 1280 } }
        })
    } catch (erro) {
        mostrarToast("Não foi possível abrir a câmera. Use o botão Enviar imagem.", "erro")
        return
    }
    aoCapturarFoto = aoCapturar
    videoRotulo.srcObject = streamRotulo
    mostrarAreaCamera(destino)
    videoRotulo.classList.remove("d-none")
    btnCapturar.classList.remove("d-none")
}

// Desenha o quadro atual do vídeo no canvas e converte em JPEG
const capturarFoto = () => {
    canvasRotulo.width = videoRotulo.videoWidth
    canvasRotulo.height = videoRotulo.videoHeight
    canvasRotulo.getContext("2d").drawImage(videoRotulo, 0, 0)
    canvasRotulo.toBlob(async (blob) => {
        const callback = aoCapturarFoto
        await fecharCamera()
        callback(blob)
    }, "image/jpeg", 0.9)
}

// Desliga qualquer câmera aberta e esconde a área
const fecharCamera = async () => {
    if (leitorCodigo) {
        if (leitorCodigo.isScanning) {
            await leitorCodigo.stop()
        }
        leitorCodigo.clear()
        leitorCodigo = null
    }
    if (streamRotulo) {
        streamRotulo.getTracks().forEach(track => track.stop())
        streamRotulo = null
    }
    aoCapturarFoto = null
    videoRotulo.classList.add("d-none")
    btnCapturar.classList.add("d-none")
    areaCamera.classList.add("d-none")
}

btnCapturar.addEventListener("click", capturarFoto)
document.getElementById("btn-fechar-camera").addEventListener("click", fecharCamera)
