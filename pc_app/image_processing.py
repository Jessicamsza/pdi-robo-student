"""Integração dos desafios: filtros globais antes dos ajustes de cada estação."""
from copy import deepcopy
import cv2
import numpy as np
from pipelines import filtros_espaciais, visao_noturna, FFT, etiqueta


NOMES = {
    0: 'Original',
    1: 'Visao Noturna',
    2: 'Segmentacao (Adaptativa Gaussiana)',
    3: 'Etiqueta (CLAHE)',
}
RUIDOS_PADRAO = {
    'gaussiana': False, 'kernel_gaussiana': 5, 'vezes_gaussiana': 1,
    'mediana': False, 'kernel_mediana': 5, 'vezes_mediana': 1,
    'frequencias': False, 'raio': 4, 'exclusao': 15,
}
DESAFIOS_PADRAO = {
    1: {'noturna': False, 'brilho': 0, 'contraste': 1.0, 'gamma': 1.0, 'zoom': 1.0, 'pan_x': 0.5, 'pan_y': 0.5},
    2: {'metodo': 'Original', 'janela': 15, 'constante': 4, 'roi': (0.25, 0.25, 0.75, 0.75)},
}
ruidos = RUIDOS_PADRAO.copy()
desafios = deepcopy(DESAFIOS_PADRAO)
modo_atual = 0


def set_modo(modo):
    global modo_atual
    if modo not in NOMES:
        raise ValueError('Desafio inválido')
    modo_atual = modo


def restaurar_desafio():
    """Volta aos valores neutros apenas da estação atual; ruídos são globais."""
    if modo_atual == 3:
        etiqueta.restaurar()
    elif modo_atual in desafios:
        desafios[modo_atual] = deepcopy(DESAFIOS_PADRAO[modo_atual])


def restaurar_ruidos():
    ruidos.clear()
    ruidos.update(RUIDOS_PADRAO)


def alternar_noturna():
    config = desafios[modo_atual]
    config['noturna'] = not config['noturna']
    config.update(brilho=0, contraste=1.0, gamma=0.5 if config['noturna'] else 1.0)


def ajustar_etiqueta(parametro, delta):
    etiqueta.ajustar(parametro, delta)


def aplicar_ruidos(frame):
    result = frame.copy()
    for name, function in [('gaussiana', filtros_espaciais.filtro_gaussiano),
                           ('mediana', filtros_espaciais.filtro_mediana)]:
        if ruidos[name]:
            count = max(1, min(10, int(ruidos['vezes_' + name])))
            kernel = filtros_espaciais.inteiro_impar(ruidos['kernel_' + name], 3, 15)
            for _ in range(count):
                result = function(result, kernel)
    if ruidos['frequencias']:
        result = FFT.filtro_fft_periodico(result, ruidos['raio'], ruidos['exclusao'])
    return result


def recortar_roi(frame, roi):
    height, width = frame.shape[:2]
    left, right = sorted((float(roi[0]), float(roi[2])))
    top, bottom = sorted((float(roi[1]), float(roi[3])))
    x0 = min(width - 1, max(0, int(left * width)))
    y0 = min(height - 1, max(0, int(top * height)))
    x1 = max(x0 + 1, min(width, int(right * width)))
    y1 = max(y0 + 1, min(height, int(bottom * height)))
    return frame[y0:y1, x0:x1].copy()


def process_frame(frame_bgr):
    if frame_bgr is None:
        return None
    if modo_atual == 0:
        return frame_bgr.copy()

    result = aplicar_ruidos(frame_bgr)

    if modo_atual == 1:
        config = desafios[1]
        result = visao_noturna.ajuste_linear(result, config['contraste'], config['brilho'])
        result = visao_noturna.gamma_lut(result, config['gamma'])
        if config['zoom'] > 1.0:
            half = 0.5 / config['zoom']
            cx = min(1.0 - half, max(half, config.get('pan_x', 0.5)))
            cy = min(1.0 - half, max(half, config.get('pan_y', 0.5)))
            crop = recortar_roi(result, (cx - half, cy - half, cx + half, cy + half))
            result = cv2.resize(crop, (result.shape[1], result.shape[0]), interpolation=cv2.INTER_CUBIC)
    elif modo_atual == 2:
        config = desafios[2]
        if config['metodo'] == 'Gaussiana':
            gray = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
            window = filtros_espaciais.inteiro_impar(config['janela'], 3, 51)
            result = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, window, config['constante']
            )
        elif config['metodo'] == 'ROI':
            result = recortar_roi(result, config['roi'])
    elif modo_atual == 3:
        result = etiqueta.processar(result)

    return result