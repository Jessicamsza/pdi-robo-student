"""Filtro de frequência obtido da branch jessica; sem cópia no módulo Armando."""
import cv2
import numpy as np

def para_cinza(imagem):
    return cv2.cvtColor(imagem, cv2.COLOR_BGR2GRAY) if imagem.ndim == 3 else imagem.copy()

def filtro_fft_periodico(imagem, raio=4, exclusao=15):
    """Rejeita um par de picos espectrais fora do centro"""
    gray = para_cinza(imagem)
    h, w = gray.shape
    if min(h, w) < 32:
        return imagem.copy()
    
    #Imagem complexa no domínio da frequência com a frequência zero centralizada
    espectro = np.fft.fftshift(np.fft.fft2(gray.astype(np.float32)))
    #Mapa logarítmico usado só para procurar o pico de ruído
    amplitude = np.log1p(np.abs(espectro))

    #calcula a distância euclidiana ao quadrado de cada ponto até o centro
    cy, cx = h // 2, w // 2
    y, x = np.ogrid[:h, :w]
    dist_centro = (y-cy)**2 + (x-cx)**2

    #Centro zerado para não confundir sinal com ruído
    amplitude[dist_centro < int(exclusao)**2] = 0

    #Coordenadas do pico mais forte de ruído
    py, px = np.unravel_index(np.argmax(amplitude), amplitude.shape)
    sy, sx = (2*cy-py) % h, (2*cx-px) % w

    #Cria um filtro passa-tudo cheio de 1.0
    mascara = np.ones((h, w), np.float32)
    #desenha dois círculos de valor 0.0 e raio raio exatamente sobre o pico encontrado e seu par simétrico.
    for a, b in ((py, px), (sy, sx)):
        mascara[(y-a)**2 + (x-b)**2 <= int(raio)**2] = 0

    #Imagem reconstruída via ifft2 após multiplicar espectro * mascara
    restaurada = np.real(np.fft.ifft2(np.fft.ifftshift(espectro * mascara)))
    resultado = np.clip(restaurada, 0, 255).astype(np.uint8)
    return cv2.cvtColor(resultado, cv2.COLOR_GRAY2BGR) if imagem.ndim == 3 else resultado
