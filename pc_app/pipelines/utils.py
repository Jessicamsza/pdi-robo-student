import cv2
import numpy as np


def garantir_bgr(frame: np.ndarray) -> np.ndarray:
    """Garante que a saída esteja em 3 canais BGR para o console."""
    if frame.ndim == 2:
        return cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
    return frame


def aplicar_zoom_central(frame: np.ndarray, fator: float = 1.0) -> np.ndarray:
    """Aplica zoom digital na região central (útil para ler etiquetas à distância)."""
    if fator <= 1.01:
        return frame
    h, w = frame.shape[:2]
    novo_h = max(16, int(h / fator))
    novo_w = max(16, int(w / fator))
    y1 = (h - novo_h) // 2
    x1 = (w - novo_w) // 2
    recorte = frame[y1 : y1 + novo_h, x1 : x1 + novo_w]
    return cv2.resize(recorte, (w, h), interpolation=cv2.INTER_CUBIC)


def auto_gamma(frame: np.ndarray, brilho_alvo: float = 125.0) -> np.ndarray:
    """Calcula e aplica correção gamma automática baseada na luminância média."""
    cinza = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
    media = float(np.mean(cinza))
    media = max(10.0, min(245.0, media))

    gamma = np.log(brilho_alvo / 255.0) / np.log(media / 255.0)
    gamma = float(np.clip(gamma, 0.45, 2.5))

    lut = np.clip(((np.arange(256) / 255.0) ** gamma) * 255.0, 0, 255).astype(np.uint8)
    return cv2.LUT(frame, lut)


def estiramento_percentil(
    canal: np.ndarray, p_baixo: float = 2.0, p_alto: float = 98.0
) -> np.ndarray:
    """Normaliza contraste ignorando outliers (mais estável que min-max global)."""
    lo, hi = np.percentile(canal, (p_baixo, p_alto))
    if hi - lo < 1.0:
        return canal.copy()
    norm = (canal.astype(np.float32) - lo) * (255.0 / (hi - lo))
    return np.clip(norm, 0, 255).astype(np.uint8)


def clahe_lab(frame_bgr: np.ndarray, clip_limit: float = 2.5, grade: int = 8) -> np.ndarray:
    """Aplica CLAHE apenas no canal de luminância (LAB), preservando as cores reais."""
    lab = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=max(0.5, clip_limit), tileGridSize=(grade, grade))
    l_eq = clahe.apply(l)
    return cv2.cvtColor(cv2.merge((l_eq, a, b)), cv2.COLOR_LAB2BGR)


def unsharp_mask(imagem: np.ndarray, intensidade: float = 1.2, sigma: float = 1.5) -> np.ndarray:
    """Realça bordas finas e letras sem amplificar tanto ruído quanto um kernel fixo."""
    borrada = cv2.GaussianBlur(imagem, (0, 0), sigmaX=sigma)
    return cv2.addWeighted(imagem, 1.0 + intensidade, borrada, -intensidade, 0)


def desenhar_hud(
    frame_bgr: np.ndarray,
    titulo: str,
    detalhe: str = "",
    cor_destaque: tuple[int, int, int] = (0, 255, 140),
) -> np.ndarray:
    """Mantém o frame limpo; o modo ativo é exibido na interface do main.py."""
    return garantir_bgr(frame_bgr)