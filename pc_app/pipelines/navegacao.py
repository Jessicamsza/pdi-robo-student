import cv2
import numpy as np
from . import utils


def processar(frame_bgr: np.ndarray, intensidade: float = 0.5) -> np.ndarray:
    """
    Desafio 01 - Navegação no labirinto com variação de iluminação e ruído.
    Técnica: Suavização leve (Gaussiano 3x3) + Auto-Gamma + CLAHE no canal L (LAB).
    """
    # 1. Remove ruído leve de sensor sem derrubar o FPS
    suave = cv2.GaussianBlur(frame_bgr, (3, 3), 0)

    # 2. Corrige exposição automaticamente (cenas muito escuras ou estouradas)
    equilibrada = utils.auto_gamma(suave, brilho_alvo=120.0)

    # 3. Realce local moderado preservando cores das paredes/obstáculos
    clip = 1.5 + (intensidade * 2.5)  # faixa útil: 1.5 a 4.0
    realcada = utils.clahe_lab(equilibrada, clip_limit=clip, grade=8)

    brilho_medio = int(np.mean(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)))
    return utils.desenhar_hud(
        realcada,
        "MODO 1: NAVEGACAO",
        f"Brilho orig: {brilho_medio} | CLAHE: {clip:.1f}",
        cor_destaque=(0, 255, 140),
    )