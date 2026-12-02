"""Filtros espaciais da branch armando."""
import cv2
import numpy as np

def inteiro_impar(valor, minimo=3, maximo=51):
    valor = max(minimo, min(maximo, int(valor)))
    return valor if valor % 2 else valor + 1 if valor < maximo else valor - 1

def filtro_mediana(imagem, tamanho=5):
    return cv2.medianBlur(imagem, inteiro_impar(tamanho))

def filtro_gaussiano(imagem, tamanho=5):
    t = inteiro_impar(tamanho)
    return cv2.GaussianBlur(imagem, (t, t), 0)
