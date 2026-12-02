import cv2


PARAMETROS_ETIQUETA = {
    "clip_limit": 1.4,
    "grade": (2,2),
    "nitidez": 0.6,
    "sigma": 1.0
}


def processar(frame, parametros=None):
    """Realça contraste e nitidez para leitura de etiquetas."""

    p = PARAMETROS_ETIQUETA if parametros is None else parametros

    # 1. Converter para escala de cinza
    cinza = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # 2. Melhorar o contraste local
    clahe = cv2.createCLAHE(
        clipLimit=p["clip_limit"],
        tileGridSize=p["grade"]
    )

    realcada = clahe.apply(cinza)

    # 3. Criar uma versão suavizada
    suavizada = cv2.GaussianBlur(
        realcada,
        (0, 0),
        sigmaX=p["sigma"]
    )

    # 4. Reforçar os detalhes e contornos
    nitida = cv2.addWeighted(
        realcada, 1 + p["nitidez"],
        suavizada, -p["nitidez"],
        0
    )

    # 5. Retornar no formato BGR
    return cv2.cvtColor(nitida, cv2.COLOR_GRAY2BGR)

def ajustar(parametro, delta):
    """Limites mantem CLAHE e GaussianBlur validos durante os ajustes."""
    if parametro == "grade":
        lado = max(1, min(16, PARAMETROS_ETIQUETA["grade"][0] + int(delta)))
        PARAMETROS_ETIQUETA["grade"] = (lado, lado)
    else:
        limites = {"clip_limit": (0.1, 8.0), "nitidez": (0.0, 3.0), "sigma": (0.1, 5.0)}
        minimo, maximo = limites[parametro]
        PARAMETROS_ETIQUETA[parametro] = max(
            minimo, min(maximo, round(PARAMETROS_ETIQUETA[parametro] + delta, 1))
        )
