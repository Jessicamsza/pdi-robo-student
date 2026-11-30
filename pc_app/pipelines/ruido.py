import cv2
import numpy as np
from . import utils

_acumulador_temporal: np.ndarray | None = None


def resetar_estado() -> None:
    """Limpa o buffer temporal ao trocar de modo."""
    global _acumulador_temporal
    _acumulador_temporal = None


def processar(frame_bgr: np.ndarray, intensidade: float = 0.6) -> np.ndarray:
    """
    Desafio 05 - Ruído aleatório (impulsivo / sal e pimenta + gaussiano).
    Técnica: Mediana (remove picos impulsivos) + Bilateral (remove ruído preservando bordas)
             + Média Temporal Adaptativa (EMA) com proteção contra movimento.
    """
    global _acumulador_temporal

    # 1. Filtro de mediana: elimina ruído impulsivo (sal e pimenta)
    k_mediana = 5 if intensidade >= 0.65 else 3
    sem_impulso = cv2.medianBlur(frame_bgr, k_mediana)

    # 2. Filtro bilateral: suaviza ruído gaussiano mantendo bordas nítidas
    sigma = 25 + int(intensidade * 55)
    espacial = cv2.bilateralFilter(sem_impulso, d=5, sigmaColor=sigma, sigmaSpace=sigma)

    # 3. Filtro temporal adaptativo (EMA)
    frame_float = espacial.astype(np.float32)
    if _acumulador_temporal is None or _acumulador_temporal.shape != frame_float.shape:
        _acumulador_temporal = frame_float.copy()
        status_mov = "Init"
    else:
        diff_media = float(np.mean(np.abs(frame_float - _acumulador_temporal)))
        # Se o robô se moveu (diferença alta), prioriza o frame atual para não borrar
        if diff_media > 18.0:
            alpha = 0.85
            status_mov = "Movimento"
        else:
            alpha = max(0.18, 0.45 - (0.25 * intensidade))
            status_mov = "Estabilizado"
        cv2.accumulateWeighted(frame_float, _acumulador_temporal, alpha)

    saida = np.clip(_acumulador_temporal, 0, 255).astype(np.uint8)

    return utils.desenhar_hud(
        saida,
        "MODO 5: REMOCAO DE RUIDO",
        f"Mediana {k_mediana}x{k_mediana} + Bilateral + Temporal ({status_mov})",
        cor_destaque=(255, 130, 255),
    )