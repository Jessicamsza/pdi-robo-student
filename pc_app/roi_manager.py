"""Mantém a janela ROI de Armando no mesmo thread da interface principal."""
import tkinter as tk
from tkinter import filedialog
import cv2
from roi_tool import JanelaROI


class RoiManager:
    def __init__(self):
        self.root = None
        self.windows = []
        self.busy = False

    @property
    def active(self):
        return self.busy or any(window.win.winfo_exists() for window in self.windows)

    def open(self, frame, from_file=False):
        self.busy = True
        try:
            if self.root is None:
                self.root = tk.Tk()
                self.root.withdraw()
            if from_file:
                path = filedialog.askopenfilename(parent=self.root, title='Abrir imagem para ROI',
                    filetypes=[('Imagens', '*.png *.jpg *.jpeg *.bmp *.tif *.tiff')])
                if not path:
                    return
                frame = cv2.imread(path)
                if frame is None:
                    raise ValueError('Não foi possível abrir a imagem selecionada')
            if frame is None:
                raise ValueError('Nenhum frame disponível para capturar')
            # A ferramenta trabalha sobre uma cópia congelada, não sobre o stream.
            self.windows.append(JanelaROI(self.root, frame.copy(), {}))
        finally:
            self.busy = False

    def update(self):
        if self.root is not None:
            self.root.update_idletasks()
            self.root.update()
            self.windows = [window for window in self.windows if window.win.winfo_exists()]

    def close(self):
        for window in self.windows:
            if window.win.winfo_exists():
                window.fechar()
        if self.root is not None:
            self.root.destroy()
        self.root = None
        self.windows = []
