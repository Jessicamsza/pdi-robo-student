import cv2
import numpy as np
from . import utils


def processar(frame_bgr: np.ndarray, sensibilidade: float = 0.45) -> np.ndarray:
    """
    Módulo: Desafio 04 - Câmara de segmentação (iluminação e sobreposição).

    Técnica: Contraste local (luminância + saturação) + Otsu
             + Morfologia + Distance Transform por componente + Watershed
             + Filtro geométrico (remove linhas de quina da caixa).
    """
    h, w = frame_bgr.shape[:2]
    cinza = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    suave = cv2.GaussianBlur(cinza, (3, 3), 0)

    # 1. Contraste local: neutraliza teto escuro e paredes brancas
    fundo_local = cv2.GaussianBlur(suave, (25, 25), 0)
    contraste_local = cv2.absdiff(suave, fundo_local)

    sat = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)[:, :, 1]
    sat_local = cv2.absdiff(sat, cv2.GaussianBlur(sat, (25, 25), 0))
    mapa_objetos = cv2.max(contraste_local, sat_local)

    # 2. Binarização automática (Otsu)
    _, binaria = cv2.threshold(mapa_objetos, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # 3. Morfologia: abertura em 2 iterações quebra as linhas finas das quinas da caixa
    k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    limpa = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, k_open, iterations=2)
    limpa = cv2.morphologyEx(limpa, cv2.MORPH_CLOSE, k_close, iterations=2)

    # 4. Distance Transform com limiar por componente (mantém objetos próximos e distantes)
    fundo_certo = cv2.dilate(limpa, k_open, iterations=2)
    dist = cv2.distanceTransform(limpa, cv2.DIST_L2, 5)

    num_comp, comp_labels = cv2.connectedComponents(limpa)
    frente_certa = np.zeros_like(limpa)
    fator_pico = float(np.clip(sensibilidade, 0.25, 0.8))

    for comp_id in range(1, num_comp):
        comp_mask = comp_labels == comp_id
        comp_dist = dist * comp_mask
        pico_local = float(comp_dist.max())
        # Descarta regiões muito estreitas (bordas/quinas do papelão)
        if pico_local < 2.2:
            continue
        frente_certa[comp_dist >= fator_pico * pico_local] = 255

    if cv2.countNonZero(frente_certa) == 0:
        return utils.desenhar_hud(frame_bgr, "MODO 4: SEGMENTACAO")

    desconhecido = cv2.subtract(fundo_certo, frente_certa)
    num_labels, marcadores = cv2.connectedComponents(frente_certa)
    marcadores = marcadores + 1
    marcadores[desconhecido == 255] = 0
    marcadores = cv2.watershed(frame_bgr.copy(), marcadores)

    # 5. Contagem com filtro de área e geometria (remove faixas compridas e pontas minúsculas)
    saida = frame_bgr.copy()
    area_total = h * w
    area_minima = max(25, int(area_total * 0.0025))
    area_maxima = int(area_total * 0.18)
    total_objetos = 0

    for label_id in range(2, num_labels + 1):
        mascara = np.uint8(marcadores == label_id) * 255
        area = cv2.countNonZero(mascara)
        if area < area_minima or area > area_maxima:
            continue

        contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contornos:
            continue

        # Filtro geométrico: elimina linhas finas de quina (ex.: teto/chão)
        maior_contorno = max(contornos, key=cv2.contourArea)
        (_, _), (rw, rh), _ = cv2.minAreaRect(maior_contorno)
        menor_lado = min(rw, rh)
        maior_lado = max(rw, rh)
        if menor_lado < 5.0 or (maior_lado / max(menor_lado, 1.0)) > 4.5:
            continue

        total_objetos += 1
        cv2.drawContours(saida, [maior_contorno], -1, (0, 255, 0), 1)

        momentos = cv2.moments(mascara)
        if momentos["m00"] > 0:
            cx = int(momentos["m10"] / momentos["m00"])
            cy = int(momentos["m01"] / momentos["m00"])
            cv2.circle(saida, (cx, cy), 2, (0, 0, 255), -1)
            cv2.putText(
                saida,
                f"#{total_objetos}",
                (cx - 6, cy - 4),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.35,
                (0, 255, 255),
                1,
                cv2.LINE_AA,
            )

    return utils.desenhar_hud(saida, f"MODO 4: SEGMENTACAO ({total_objetos})")