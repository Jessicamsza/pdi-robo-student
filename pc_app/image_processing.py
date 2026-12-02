import cv2
import numpy as np
from pipelines import visao_noturna, etiqueta

modo_atual = 0
def set_modo(mode):
    """Função chamada pelo main.py para trocar o filtro."""
    global modo_atual
    modo_atual = mode

def get_modo_info():
    """Retorna o nome e os parâmetros do filtro ativo."""
    p = visao_noturna.PARAMETROS_LINEAR
    g = visao_noturna.PARAMETROS_GAMMA["gamma"]
    c = visao_noturna.PARAMETROS_CLAHE
    r = visao_noturna.PARAMETROS_RETINEX
    e = etiqueta.PARAMETROS_ETIQUETA

    informacoes = {
        0: ("Original", "sem filtro"),
        1: ("Visao noturna", f"alpha={p['alpha']:.2f} beta={p['beta']:.0f}"),
        2: ("Gamma com LUT", f"gamma={g:.2f}"),     
        3: ("CLAHE noturno",f"clip={c['clip_limit']:.1f} grade={c['grade'][0]}x{c['grade'][1]}"),
        4: (
        "Gamma + CLAHE",
        f"gamma={g:.2f} clip={c['clip_limit']:.1f} "
        f"grade={c['grade'][0]}x{c['grade'][1]}"
        ),

        5: (
            "Etiqueta - CLAHE + nitidez",
            f"clip={e['clip_limit']:.1f} "
            f"grade={e['grade'][0]}x{e['grade'][1]} "
            f"nitidez={e['nitidez']:.1f} "
            f"sigma={e['sigma']:.1f}"
        ),
    }

    return informacoes.get(
        modo_atual,
        ("Desconhecido", "sem parametros")
    )


def ajustar_alpha(delta):
    p = visao_noturna.PARAMETROS_LINEAR

    novo = round(p["alpha"] + delta, 2)

    p["alpha"] = max(0.5, min(2.5, novo))


def ajustar_beta(delta):
    p = visao_noturna.PARAMETROS_LINEAR

    novo = p["beta"] + delta

    p["beta"] = max(-100, min(100, novo))



def ajustar_clahe(delta):

    atual = visao_noturna.PARAMETROS_CLAHE["clip_limit"]

    novo = round(atual + delta, 1)

    novo = max(1.0, min(5.0, novo))

    visao_noturna.PARAMETROS_CLAHE["clip_limit"] = novo

def ajustar_retinex(delta):
    atual = visao_noturna.PARAMETROS_RETINEX["sigma"]

    novo = round(atual + delta, 1)

    novo = max(5.0, min(80.0, novo))

    visao_noturna.PARAMETROS_RETINEX["sigma"] = novo

def ajustar_gamma(delta):
    """Aumenta ou diminui o parâmetro gama."""

    atual = visao_noturna.PARAMETROS_GAMMA["gamma"]

    novo = round(atual + delta, 2)

    novo = max(0.1, min(2.0, novo))

    visao_noturna.PARAMETROS_GAMMA["gamma"] = novo


def process_frame(frame_bgr):
    """ponto de implementação das técnicas de processamento digital de imagens.

    entrada:
        frame_bgr: imagem recebida da infraestrutura da atividade.

    saída:
        imagem que será exibida ao operador. a saída pode permanecer bgr,
        ser convertida para escala de cinza ou assumir outra representação
        compatível com a camada de visualização.

    contrato:
        - não altere a camada de aquisição ou de controle para implementar pdi;
        - trate a imagem recebida como a única observação disponível da cena;
        - mantenha o processamento concentrado neste arquivo;
        - retorne uma imagem válida sempre que houver uma entrada válida.
    """
    if frame_bgr is None:
        return None

    # área de trabalho:
    # 1. observe a imagem e formule uma hipótese sobre o problema visual;
    # 2. escolha uma técnica coerente com essa hipótese;
    # 3. ajuste e justifique os parâmetros usados;
    # 4. retorne a imagem que será usada pelo operador.



    if modo_atual == 0:
        #Condições Normais - sem processamento
        return frame_bgr.copy()

    elif modo_atual == 1:
        return visao_noturna.processar(frame_bgr)

    elif modo_atual == 2:
        return visao_noturna.gamma_lut(frame_bgr,visao_noturna.PARAMETROS_GAMMA["gamma"])

    elif modo_atual == 3:
        return visao_noturna.clahe_noturno(frame_bgr,visao_noturna.PARAMETROS_CLAHE["clip_limit"],visao_noturna.PARAMETROS_CLAHE["grade"])

    elif modo_atual == 4:
        return visao_noturna.gamma_clahe(
            frame_bgr,
            visao_noturna.PARAMETROS_GAMMA["gamma"],
            visao_noturna.PARAMETROS_CLAHE["clip_limit"],
            visao_noturna.PARAMETROS_CLAHE["grade"]
        )
    elif modo_atual == 5:
        return etiqueta.processar(frame_bgr)

    return frame_bgr.copy()



def ajustar_etiqueta(parametro, delta):
    etiqueta.ajustar(parametro, delta)


def get_config_key(frame):
    """Chave exata: nao depende do arredondamento do texto do painel.

    Resolucao/dtype separam custos de processamento de fontes diferentes.
    ROI e TAB sao apenas exibicao e nao alteram o pipeline medido.
    """
    if modo_atual == 5:
        p = etiqueta.PARAMETROS_ETIQUETA
        params = tuple((k, p[k]) for k in sorted(p))
    else:
        params = get_modo_info()[1]
    return modo_atual, params, tuple(frame.shape), str(frame.dtype)
