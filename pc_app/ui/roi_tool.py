"""Ferramenta de ROI: congela um frame, deixa o usuario marcar uma regiao,
aplica segmentacao nela e conta objetos alongados (lapis / pincel de quadro).

Nao mexe na aquisicao nem no controle do robo.
"""
import base64
import tkinter as tk
from tkinter import messagebox

import cv2
import numpy as np

from pipelines import roi_processing as image_processing

# Modos prontos da aba Segmentacao (so as chaves de segmentacao sao alteradas).
PRESETS_SEGMENTACAO = {
    "Original": {
        "cinza": False, "binarizacao": "Nenhuma", "bordas": "Nenhuma",
        "morfologia": "Nenhuma", "realce_morfologico": "Nenhum",
    },
    "Gaussiana (melhor)": {
        "cinza": True, "binarizacao": "Adaptativa Gaussiana",
        "janela_adaptativa": 15, "constante_c": 4,
        "bordas": "Nenhuma", "morfologia": "Nenhuma", "realce_morfologico": "Nenhum",
    },
    "Otsu": {
        "cinza": True, "binarizacao": "Otsu", "bordas": "Nenhuma",
        "morfologia": "Nenhuma", "realce_morfologico": "Nenhum",
    },
    "Bordas (Canny)": {
        "cinza": True, "binarizacao": "Nenhuma", "bordas": "Canny",
        "canny_min": 50, "canny_max": 150,
        "morfologia": "Nenhuma", "realce_morfologico": "Nenhum",
    },
}

DESCRICOES_PRESET = {
    "Original": "Imagem sem segmentacao.",
    "Gaussiana (melhor)": "Limiar adaptativo; melhor nos testes.",
    "Otsu": "Limiar global automatico.",
    "Bordas (Canny)": "Mostra apenas os contornos.",
}


def detectar_alongados(roi, p):
    """Detecta objetos alongados (lapis, pincel de quadro) na ROI.

    Pipeline classico: cinza -> blur -> limiar -> abertura/fechamento ->
    contornos -> filtro por area, alongamento (retangulo rotacionado) e
    preenchimento. Retorna (imagem anotada, mascara, total).
    """
    if roi.ndim == 2:
        roi = cv2.cvtColor(roi, cv2.COLOR_GRAY2BGR)
    cinza = cv2.GaussianBlur(image_processing.para_cinza(roi), (5, 5), 0)

    tipo = cv2.THRESH_BINARY_INV if p["objetos"] == "Escuros" else cv2.THRESH_BINARY
    if p["metodo"] == "Otsu":
        _, mascara = cv2.threshold(cinza, 0, 255, tipo + cv2.THRESH_OTSU)
    else:
        bloco = image_processing.inteiro_impar(p["janela"], 3, 101)
        mascara = cv2.adaptiveThreshold(
            cinza, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, tipo, bloco, float(p["constante_c"])
        )

    k = image_processing.inteiro_impar(p["kernel"], 3, 31)
    elem = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, elem)   # tira ruido
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, elem)  # fecha buracos

    contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    area_roi = mascara.shape[0] * mascara.shape[1]
    achados = []
    for c in contornos:
        area = cv2.contourArea(c)
        if area < area_roi * p["area_min"] / 100.0 or area > area_roi * 0.6:
            continue
        rect = cv2.minAreaRect(c)
        w, h = rect[1]
        if w * h == 0 or max(w, h) / min(w, h) < p["alongamento"]:
            continue
        if area / (w * h) < 0.45:  # formas muito irregulares (mao, sombra...)
            continue
        achados.append((rect, area))

    # Heuristica opcional: objetos encostados viram um contorno so; estima
    # quantos cabem pela area relativa aos menores objetos encontrados.
    unidade = None
    if p["separar"] and len(achados) >= 2:
        unidade = max(float(np.percentile([a for _, a in achados], 25)), 1.0)

    saida = roi.copy()
    total = 0
    for i, (rect, area) in enumerate(achados, 1):
        n = max(1, int(round(area / unidade))) if unidade else 1
        total += n
        pontos = cv2.boxPoints(rect).astype(np.int32)
        cv2.polylines(saida, [pontos], True, (0, 255, 0), 2)
        rotulo = f"#{i}" if n == 1 else f"#{i} (~{n})"
        cv2.putText(saida, rotulo, (int(pontos[:, 0].min()), max(12, int(pontos[:, 1].min()) - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    cv2.putText(saida, f"Total: {total}", (5, 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    return saida, mascara, total


def detectar_tampas(roi, p):
    """Conta canetas/pinceis pela tampa (ponta colorida ou escura).

    Util quando o corpo e branco e some contra a parede: a tampa e o que tem
    contraste. Mascara = pixels bem mais escuros que a vizinhanca OU bem mais
    saturados que a ROI; abertura remove contornos finos, fica so o que e
    grosso (tampa). Cada tampa vira um retangulo e conta como 1 caneta.
    """
    if roi.ndim == 2:
        roi = cv2.cvtColor(roi, cv2.COLOR_GRAY2BGR)
    cinza = cv2.GaussianBlur(image_processing.para_cinza(roi), (5, 5), 0)
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    bloco = image_processing.inteiro_impar(p["janela"], 3, 101)
    escuro = cv2.adaptiveThreshold(cinza, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY_INV, bloco, float(p["constante_c"]))
    sat_min = float(np.median(hsv[..., 1])) + 40.0
    saturado = ((hsv[..., 1] > sat_min) & (hsv[..., 2] > 35)).astype(np.uint8) * 255
    mascara = cv2.bitwise_or(escuro, saturado)

    k = image_processing.inteiro_impar(p["kernel"], 3, 31)
    elem = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, elem)
    mascara = cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, elem)

    contornos, _ = cv2.findContours(mascara, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    area_roi = mascara.shape[0] * mascara.shape[1]
    saida = roi.copy()
    total = 0
    for c in contornos:
        area = cv2.contourArea(c)
        if area < area_roi * p["area_min"] / 100.0 or area > area_roi * 0.15:
            continue
        rect = cv2.minAreaRect(c)
        w, h = rect[1]
        if w * h == 0 or area / (w * h) < 0.5:
            continue
        total += 1
        pontos = cv2.boxPoints(rect).astype(np.int32)
        cv2.polylines(saida, [pontos], True, (0, 255, 0), 2)
        cv2.putText(saida, f"#{total}", (int(pontos[:, 0].min()), max(12, int(pontos[:, 1].min()) - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    cv2.putText(saida, f"Total: {total}", (5, 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    return saida, mascara, total


def detectar(roi, p):
    """Escolhe o metodo de contagem conforme o modo."""
    if p.get("modo") == "Corpo alongado":
        return detectar_alongados(roi, p)
    return detectar_tampas(roi, p)


class JanelaROI:
    """Janela com o frame congelado (arraste para marcar a ROI) e o resultado."""
    LARG, ALT = 480, 360
    FUNDO, TEXTO, BOTAO, VERDE = "#23272f", "#f0f0f0", "#4b505a", "#46b991"

    def __init__(self, pai, imagem, config_base):
        self.imagem = imagem
        self.config_base = config_base
        self.roi = None          # (x, y, w, h) em coordenadas da imagem
        self._inicio = None
        self._job = None
        self._resultado = None
        self._foto_orig = None
        self._foto_res = None
        self.esc_x = self.esc_y = 1.0

        self.win = tk.Toplevel(pai)
        self.win.title("ROI: segmentacao e contagem")
        self.win.configure(bg=self.FUNDO)
        self.win.resizable(False, False)
        self.win.protocol("WM_DELETE_WINDOW", self.fechar)

        self.v_seg = tk.StringVar(value="Gaussiana (melhor)")
        self.v_contar = tk.BooleanVar(value=False)
        self.v_mascara = tk.BooleanVar(value=False)
        self.v_modo = tk.StringVar(value="Tampas coloridas")
        self.v_objetos = tk.StringVar(value="Escuros")
        self.v_metodo = tk.StringVar(value="Gaussiana")
        self.v_separar = tk.BooleanVar(value=False)
        self.v_janela = tk.IntVar(value=31)
        self.v_c = tk.IntVar(value=12)
        self.v_kernel = tk.IntVar(value=5)
        self.v_area = tk.DoubleVar(value=0.1)
        self.v_along = tk.DoubleVar(value=3.0)

        self._montar()
        self._mostrar_original()
        self.atualizar()

    # ---------- interface ----------
    def _label(self, pai, texto, **kw):
        return tk.Label(pai, text=texto, bg=self.FUNDO, fg=self.TEXTO, **kw)

    def _check(self, pai, texto, var):
        return tk.Checkbutton(pai, text=texto, variable=var, command=self.atualizar,
                              bg=self.FUNDO, fg=self.TEXTO, selectcolor="#303741",
                              activebackground=self.FUNDO, activeforeground=self.TEXTO)

    def _escala(self, pai, rotulo, var, de, ate, passo, linha, coluna):
        tk.Scale(pai, label=rotulo, variable=var, from_=de, to=ate, resolution=passo,
                 orient="horizontal", length=220, bg=self.FUNDO, fg=self.TEXTO,
                 troughcolor="#5a5f69", highlightthickness=0,
                 command=self._agendar).grid(row=linha, column=coluna, padx=6, pady=2)

    def _montar(self):
        topo = tk.Frame(self.win, bg=self.FUNDO)
        topo.pack(padx=10, pady=(10, 4))
        self._label(topo, "Frame congelado (arraste para marcar a ROI)").grid(row=0, column=0)
        self._label(topo, "Resultado").grid(row=0, column=1)
        self.cv_orig = tk.Canvas(topo, width=self.LARG, height=self.ALT,
                                 bg="#111111", highlightthickness=0, cursor="crosshair")
        self.cv_res = tk.Canvas(topo, width=self.LARG, height=self.ALT,
                                bg="#111111", highlightthickness=0)
        self.cv_orig.grid(row=1, column=0, padx=6)
        self.cv_res.grid(row=1, column=1, padx=6)
        self.lbl_roi = self._label(topo, "ROI: imagem inteira")
        self.lbl_roi.grid(row=2, column=0)
        self.lbl_total = tk.Label(topo, text="", font=("Arial", 14, "bold"),
                                  fg=self.VERDE, bg=self.FUNDO)
        self.lbl_total.grid(row=2, column=1)
        self.cv_orig.bind("<ButtonPress-1>", self._press)
        self.cv_orig.bind("<B1-Motion>", self._arrastar)
        self.cv_orig.bind("<ButtonRelease-1>", self._soltar)

        linha1 = tk.Frame(self.win, bg=self.FUNDO)
        linha1.pack(fill="x", padx=10, pady=4)
        self._label(linha1, "Segmentacao:").pack(side="left")
        tk.OptionMenu(linha1, self.v_seg, *PRESETS_SEGMENTACAO,
                      command=lambda _v: self.atualizar()).pack(side="left", padx=6)
        self._check(linha1, "Detectar e contar objetos", self.v_contar).pack(side="left", padx=12)
        self._check(linha1, "Ver mascara", self.v_mascara).pack(side="left")

        linha2 = tk.Frame(self.win, bg=self.FUNDO)
        linha2.pack(fill="x", padx=10)
        self._label(linha2, "Modo:").pack(side="left")
        tk.OptionMenu(linha2, self.v_modo, "Tampas coloridas", "Corpo alongado",
                      command=lambda _v: self.atualizar()).pack(side="left", padx=4)
        self._label(linha2, "Objetos:").pack(side="left")
        tk.OptionMenu(linha2, self.v_objetos, "Escuros", "Claros",
                      command=lambda _v: self.atualizar()).pack(side="left", padx=4)
        self._label(linha2, "Limiar:").pack(side="left", padx=(10, 0))
        tk.OptionMenu(linha2, self.v_metodo, "Gaussiana", "Otsu",
                      command=lambda _v: self.atualizar()).pack(side="left", padx=4)
        self._check(linha2, "Separar agrupados (estimativa)", self.v_separar).pack(side="left", padx=10)

        grade = tk.Frame(self.win, bg=self.FUNDO)
        grade.pack(padx=10, pady=4)
        self._escala(grade, "Janela local (limiar gaussiano)", self.v_janela, 5, 101, 2, 0, 0)
        self._escala(grade, "Constante C", self.v_c, -20, 20, 1, 0, 1)
        self._escala(grade, "Kernel (limpeza de ruido)", self.v_kernel, 3, 21, 2, 0, 2)
        self._escala(grade, "Area minima (% da ROI)", self.v_area, 0.05, 5.0, 0.05, 1, 0)
        self._escala(grade, "Alongamento minimo (comp/larg)", self.v_along, 1.5, 10.0, 0.1, 1, 1)

        botoes = tk.Frame(self.win, bg=self.FUNDO)
        botoes.pack(pady=(4, 10))
        for texto, cmd in (("Limpar ROI", self.limpar_roi),
                           ("Salvar resultado", self.salvar),
                           ("Fechar", self.fechar)):
            tk.Button(botoes, text=texto, command=cmd, bg=self.BOTAO, fg=self.TEXTO,
                      relief="flat", padx=12).pack(side="left", padx=6)

    # ---------- imagens ----------
    def _foto(self, frame):
        h, w = frame.shape[:2]
        esc = min(self.LARG / w, self.ALT / h)
        tam = (max(1, int(w * esc)), max(1, int(h * esc)))
        mini = cv2.resize(frame, tam,
                          interpolation=cv2.INTER_AREA if esc < 1 else cv2.INTER_LINEAR)
        ok, dados = cv2.imencode(".png", mini)
        foto = tk.PhotoImage(data=base64.b64encode(dados.tobytes()).decode("ascii"))
        return foto, tam

    def _mostrar_original(self):
        h, w = self.imagem.shape[:2]
        self._foto_orig, tam = self._foto(self.imagem)
        self.esc_x, self.esc_y = tam[0] / w, tam[1] / h
        self.cv_orig.create_image(0, 0, image=self._foto_orig, anchor="nw")

    def _recorte(self):
        if self.roi is None:
            return self.imagem.copy()
        x, y, w, h = self.roi
        return self.imagem[y:y + h, x:x + w].copy()

    # ---------- mouse (selecao da ROI) ----------
    def _press(self, e):
        self._inicio = (e.x, e.y)
        self.cv_orig.delete("roi")

    def _arrastar(self, e):
        if self._inicio is None:
            return
        x0, y0 = self._inicio
        self.cv_orig.delete("roi")
        self.cv_orig.create_rectangle(x0, y0, e.x, e.y, outline=self.VERDE, width=2, tags="roi")

    def _soltar(self, e):
        if self._inicio is None:
            return
        (x0, y0), self._inicio = self._inicio, None
        h, w = self.imagem.shape[:2]
        xa, xb = sorted((x0, e.x))
        ya, yb = sorted((y0, e.y))
        ix0, ix1 = max(0, int(xa / self.esc_x)), min(w, int(xb / self.esc_x))
        iy0, iy1 = max(0, int(ya / self.esc_y)), min(h, int(yb / self.esc_y))
        if ix1 - ix0 < 10 or iy1 - iy0 < 10:
            self.limpar_roi()
            return
        self.roi = (ix0, iy0, ix1 - ix0, iy1 - iy0)
        self.lbl_roi.configure(text=f"ROI: x={ix0} y={iy0}  {ix1 - ix0}x{iy1 - iy0}")
        self.atualizar()

    def limpar_roi(self):
        self.roi = None
        self.cv_orig.delete("roi")
        self.lbl_roi.configure(text="ROI: imagem inteira")
        self.atualizar()

    # ---------- processamento ----------
    def _agendar(self, *_):
        if self._job is not None:
            self.win.after_cancel(self._job)
        self._job = self.win.after(120, self.atualizar)

    def _params(self):
        return {
            "modo": self.v_modo.get(),
            "metodo": self.v_metodo.get(), "objetos": self.v_objetos.get(),
            "janela": self.v_janela.get(), "constante_c": self.v_c.get(),
            "kernel": self.v_kernel.get(), "area_min": self.v_area.get(),
            "alongamento": self.v_along.get(), "separar": self.v_separar.get(),
        }

    def atualizar(self):
        self._job = None
        if not self.win.winfo_exists():
            return
        try:
            roi = self._recorte()
            if self.v_contar.get():
                saida, mascara, total = detectar(roi, self._params())
                exibir = cv2.cvtColor(mascara, cv2.COLOR_GRAY2BGR) if self.v_mascara.get() else saida
                self.lbl_total.configure(text=f"Objetos detectados: {total}")
            else:
                cfg = self.config_base.copy()
                cfg.update(PRESETS_SEGMENTACAO[self.v_seg.get()])
                cfg.update(janela_adaptativa=self.v_janela.get(), constante_c=self.v_c.get())
                exibir = image_processing.aplicar_ajustes_pdi(roi, cfg)
                if exibir.ndim == 2:
                    exibir = cv2.cvtColor(exibir, cv2.COLOR_GRAY2BGR)
                self.lbl_total.configure(text="")
        except (cv2.error, ValueError, tk.TclError) as erro:
            print("ROI: parametro invalido:", erro)
            return
        self._resultado = exibir
        self._foto_res, _ = self._foto(exibir)
        self.cv_res.delete("all")
        self.cv_res.create_image(0, 0, image=self._foto_res, anchor="nw")

    def salvar(self):
        if self._resultado is None:
            return
        destino = image_processing.salvar_frame(self._resultado, "roi")
        messagebox.showinfo("ROI", f"Salvo em: {destino}" if destino else "Falha ao salvar",
                            parent=self.win)

    def fechar(self):
        if self._job is not None:
            self.win.after_cancel(self._job)
            self._job = None
        self.win.destroy()