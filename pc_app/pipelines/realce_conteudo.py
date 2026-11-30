import cv2
import numpy as np
from . import utils


def processar(frame_bgr: np.ndarray, intensidade: float = 0.6) -> np.ndarray:
    """
    Desafio 03 - Identificar conteúdo de imagem com baixa iluminação e baixo contraste.
    Técnica: Auto-Gamma + Estiramento por percentil (LAB) + CLAHE + Reforço suave de cor.
    """
    # 1. Levantamento automático de sombras
    corrigida = utils.auto_gamma(frame_bgr, brilho_alvo=135.0)

    # 2. Estiramento robusto de contraste no canal de luminância
    lab = cv2.cvtColor(corrigida, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l_norm = utils.estiramento_percentil(l, p_baixo=2.0, p_alto=98.0)

    clip = 2.0 + (intensidade * 4.0)
    clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=(8, 8))
    l_final = clahe.apply(l_norm)
    realcada = cv2.cvtColor(cv2.merge((l_final, a, b)), cv2.COLOR_LAB2BGR)

    # 3. Leve ganho de saturação para destacar detalhes coloridos lavados
    hsv = cv2.cvtColor(realcada, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * (1.0 + 0.35 * intensidade), 0, 255)
    saida = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

    # 4. Nitidez suave para definir contornos do conteúdo
    saida = utils.unsharp_mask(saida, intensidade=0.6, sigma=1.0)

    return utils.desenhar_hud(
        saida,
        "MODO 3: REALCE DE CONTEUDO",
        f"Auto-Gamma + Percentil + CLAHE ({clip:.1f})",
        cor_destaque=(0, 230, 255),
    )