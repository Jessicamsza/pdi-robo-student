"""Adapta as operações usadas pela janela ROI de Armando ao console integrado."""
from datetime import datetime
from pathlib import Path
import cv2
from .filtros_espaciais import inteiro_impar


def para_cinza(imagem):
    return cv2.cvtColor(imagem, cv2.COLOR_BGR2GRAY) if imagem.ndim == 3 else imagem.copy()


def aplicar_ajustes_pdi(frame, config):
    """Os quatro presets da ROI: Original, Gaussiana, Otsu e Canny."""
    imagem = frame.copy()
    binarizacao = config.get('binarizacao', 'Nenhuma')
    bordas = config.get('bordas', 'Nenhuma')
    if config.get('cinza') or binarizacao != 'Nenhuma' or bordas != 'Nenhuma':
        imagem = para_cinza(imagem)
    if binarizacao == 'Adaptativa Gaussiana':
        imagem = cv2.adaptiveThreshold(imagem, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                       cv2.THRESH_BINARY,
                                       inteiro_impar(config.get('janela_adaptativa', 15), 3, 101),
                                       float(config.get('constante_c', 4)))
    elif binarizacao == 'Otsu':
        _, imagem = cv2.threshold(imagem, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if bordas == 'Canny':
        imagem = cv2.Canny(para_cinza(imagem), config.get('canny_min', 50), config.get('canny_max', 150))
    return imagem


def salvar_frame(frame, prefixo='roi'):
    pasta = Path(__file__).resolve().parents[2] / 'registros'
    pasta.mkdir(exist_ok=True)
    destino = pasta / f'{prefixo}_{datetime.now():%Y%m%d_%H%M%S_%f}.png'
    return destino if cv2.imwrite(str(destino), frame) else None
