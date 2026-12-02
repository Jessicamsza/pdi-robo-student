"""Mantém a janela ROI de Armando no mesmo thread da interface principal."""
import tkinter as tk
from tkinter import filedialog
import cv2
from .roi_tool import JanelaROI


class RoiManager:
    def __init__(self):
        self.root = None
        self.windows = []
        self.busy = False

    @staticmethod
    def _janela_existe(window):
        try:
            return bool(window.win.winfo_exists())
        except tk.TclError:
            return False

    def _fechar_janela(self, window, orig_fechar=None):
        if orig_fechar is not None:
            try:
                orig_fechar()
            except Exception:
                pass
        try:
            if window.win.winfo_exists():
                window.win.destroy()
        except tk.TclError:
            pass
        self.windows = [w for w in self.windows if self._janela_existe(w)]

    @property
    def active(self):
        return self.busy or any(self._janela_existe(window) for window in self.windows)

    def open(self, frame, from_file=False):
        self.busy = True
        try:
            if self.root is None:
                self.root = tk.Tk()
                self.root.withdraw()
            if from_file:
                path = filedialog.askopenfilename(
                    parent=self.root,
                    title='Abrir imagem para ROI',
                    filetypes=[('Imagens', '*.png *.jpg *.jpeg *.bmp *.tif *.tiff')],
                )
                if not path:
                    return
                frame = cv2.imread(path)
                if frame is None:
                    raise ValueError('Não foi possível abrir a imagem selecionada')
            if frame is None:
                raise ValueError('Nenhum frame disponível para capturar')

            # A ferramenta trabalha sobre uma cópia congelada, não sobre o stream.
            win_obj = JanelaROI(self.root, frame.copy(), {})
            orig_fechar = getattr(win_obj, 'fechar', None)
            fechar_seguro = lambda w=win_obj, fn=orig_fechar: self._fechar_janela(w, fn)

            win_obj.fechar = fechar_seguro
            win_obj.win.protocol('WM_DELETE_WINDOW', fechar_seguro)
            win_obj.win.bind('<Escape>', lambda _event: fechar_seguro())
            win_obj.win.lift()
            win_obj.win.focus_force()

            self.windows.append(win_obj)
        finally:
            self.busy = False

    def update(self):
        if self.root is not None:
            try:
                self.root.update_idletasks()
                self.root.update()
            except tk.TclError:
                self.root = None
                self.windows = []
                return
            self.windows = [window for window in self.windows if self._janela_existe(window)]

    def close(self, destroy_root=True):
        for window in list(self.windows):
            if hasattr(window, 'fechar'):
                window.fechar()
            else:
                self._fechar_janela(window)
        self.windows = []
        if destroy_root and self.root is not None:
            try:
                self.root.destroy()
            except tk.TclError:
                pass
            self.root = None