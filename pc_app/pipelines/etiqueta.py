import cv2
import numpy as np
from . import utils


def processar(frame_bgr: np.ndarray, intensidade: float = 0.5, zoom: float = 1.0) -> np.ndarray:
    """
    Módulo: Desafio 02 - Leitura de etiqueta.

    Técnica: Escala de cinza + Estiramento por percentil (ignora reflexos/lâmpadas)
             + CLAHE moderado + Unsharp Masking leve.
    """
    imagem = utils.aplicar_zoom_central(frame_bgr, fator=zoom)
    cinza = cv2.cvtColor(imagem, cv2.COLOR_BGR2GRAY)

    # 1. Estica o contraste real sem transformar as paredes escuras em branco
    estirada = utils.estiramento_percentil(cinza, p_baixo=2.0, p_alto=98.0)

    # 2. Realce local para separar a tinta escura do papel da etiqueta
    clip = 2.0 + (intensidade * 1.5)  # padrão: 2.75
    clahe = cv2.createCLAHE(clipLimit=clip, tileGridSize=(8, 8))
    realcada = clahe.apply(estirada)

    # 3. Nitidez leve nas bordas dos caracteres
    nitida = utils.unsharp_mask(realcada, intensidade=0.7 + (intensidade * 0.5), sigma=1.0)

    return utils.desenhar_hud(nitida, "MODO 2: LEITURA DE ETIQUETA")