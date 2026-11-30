import cv2
import numpy as np
from . import utils


def processar(frame_bgr: np.ndarray, intensidade: float = 0.5) -> np.ndarray:
    """
    Módulo: Desafio 01 - Visão Noturna / Navegação em baixa iluminação.

    Técnica: Escala de cinza (remove ruído de cor/blocos MJPEG)
             + Filtro Bilateral (suaviza blocos de compressão preservando bordas das paredes)
             + Gamma controlado (clareia sem estourar fundo preto)
             + CLAHE suave em grade 4x4.
    """
    # 1. Descarta canais de cor (onde ficam os blocos verdes/amarelos de compressão)
    cinza = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)

    # 2. Suaviza macroblocos escuros sem apagar as linhas claras das paredes
    suave = cv2.bilateralFilter(cinza, d=7, sigmaColor=20, sigmaSpace=20)

    # 3. Gamma moderado e adaptativo (alvo mais baixo para não levantar o ruído do preto)
    media = float(np.clip(np.mean(suave), 15.0, 240.0))
    brilho_alvo = 65.0 + (intensidade * 30.0)  # padrão: 80.0
    gamma = np.log(brilho_alvo / 255.0) / np.log(media / 255.0)
    gamma = float(np.clip(gamma, 0.55, 1.5))

    lut = np.clip(((np.arange(256) / 255.0) ** gamma) * 255.0, 0, 255).astype(np.uint8)
    clareada = cv2.LUT(suave, lut)

    # 4. CLAHE suave com blocos maiores (4x4) para realçar paredes sem amplificar ruído
    clip = 1.2 + (intensidade * 1.0)  # padrão: 1.7
    clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=(4, 4))
    realcada = clahe.apply(clareada)

    return utils.desenhar_hud(realcada, "MODO 1: VISAO NOTURNA")