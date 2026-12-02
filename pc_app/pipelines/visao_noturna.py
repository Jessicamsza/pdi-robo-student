import cv2
import numpy as np
from functools import lru_cache

PARAMETROS_LINEAR = {"alpha": 1.6, "beta": 20}

PARAMETROS_GAMMA = {"gamma": 0.5}

PARAMETROS_CLAHE = {"clip_limit": 2.0,"grade": (16, 16)}

PARAMETROS_RETINEX = {
    "sigma": 30.0
}

def ajuste_linear(frame, alpha, beta):
    """
    Ajusta brilho e contraste da imagem.

    alpha: ganho de contraste
    beta: deslocamento de brilho
    """

    frame_saida = cv2.addWeighted(frame, alpha, frame, 0, beta)

    return frame_saida


@lru_cache(maxsize=32)
def criar_lut_gamma(gamma):
    """Cria uma tabela de correção gama para intensidades de 0 a 255."""

    valores = np.arange(256, dtype=np.float32) / 255.0 # cria 25 valores e normaliza a 0-1

    tabela = 255.0 * (valores ** gamma)

    return np.round(tabela).astype(np.uint8)


def gamma_lut(frame, gamma):
    """Aplica correção gama utilizando uma LUT."""

    if gamma <= 0:
        raise ValueError("O gamma deve ser maior que zero.")

    tabela = criar_lut_gamma(gamma)

    return cv2.LUT(frame, tabela) # usa lut para substituir os valores sem precisar calcular a potência p cada pixel 


@lru_cache(maxsize=16)
def criar_clahe(clip_limit, grade):
    return cv2.createCLAHE(
        clipLimit=clip_limit,
        tileGridSize=grade
    )


def clahe_noturno(frame, clip_limit, grade):

    # Converte BGR para LAB
    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)

    # Separa luminosidade e componentes de cor
    l, a, b = cv2.split(lab)

    # Aplica CLAHE somente na luminosidade
    clahe = criar_clahe(clip_limit, grade)
    l_corrigido = clahe.apply(l)

    # Reconstrói a imagem colorida
    lab_corrigido = cv2.merge((l_corrigido, a, b))

    # Retorna para BGR
    return cv2.cvtColor(lab_corrigido, cv2.COLOR_LAB2BGR)


def gamma_clahe(frame, gamma, clip_limit, grade):
    """Aplica gama primeiro e CLAHE depois."""

    frame_gamma = gamma_lut(frame, gamma)

    frame_saida = clahe_noturno(
        frame_gamma,
        clip_limit,
        grade
    )

    return frame_saida


def processar(frame):
    """Executa o filtro de visão noturna selecionado."""

    return ajuste_linear( frame, PARAMETROS_LINEAR["alpha"], PARAMETROS_LINEAR["beta"] )