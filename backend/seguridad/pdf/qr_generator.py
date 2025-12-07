import qrcode

def generar_qr(texto, ruta):
    img = qrcode.make(texto)
    img.save(ruta)
