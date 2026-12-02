"""Filtro de frequência obtido da branch jessica; sem cópia no módulo Armando."""
import cv2
import numpy as np

def para_cinza(imagem):
    return cv2.cvtColor(imagem, cv2.COLOR_BGR2GRAY) if imagem.ndim == 3 else imagem.copy()

def filtro_fft_periodico(imagem, raio=4, exclusao=15):
    """Rejeita um par de picos espectrais fora do centro (heurística experimental)."""
    gray = para_cinza(imagem)
    h, w = gray.shape
    if min(h, w) < 32:
        return imagem.copy()
    espectro = np.fft.fftshift(np.fft.fft2(gray.astype(np.float32)))
    amplitude = np.log1p(np.abs(espectro))
    cy, cx = h // 2, w // 2
    y, x = np.ogrid[:h, :w]
    dist_centro = (y-cy)**2 + (x-cx)**2
    amplitude[dist_centro < int(exclusao)**2] = 0
    py, px = np.unravel_index(np.argmax(amplitude), amplitude.shape)
    sy, sx = (2*cy-py) % h, (2*cx-px) % w
    mascara = np.ones((h, w), np.float32)
    for a, b in ((py, px), (sy, sx)):
        mascara[(y-a)**2 + (x-b)**2 <= int(raio)**2] = 0
    restaurada = np.real(np.fft.ifft2(np.fft.ifftshift(espectro * mascara)))
    resultado = np.clip(restaurada, 0, 255).astype(np.uint8)
    return cv2.cvtColor(resultado, cv2.COLOR_GRAY2BGR) if imagem.ndim == 3 else resultado
