"""Controles e lupa da etiqueta; nao modifica aquisicao nem comandos do robo."""
import math
import pygame
import image_processing
from camera_viewer import CameraViewer
from pipelines.etiqueta import PARAMETROS_ETIQUETA


class EtiquetaInspection:
    KEYS = {
        pygame.K_F1: ('clip_limit', -0.1), pygame.K_F2: ('clip_limit', 0.1),
        pygame.K_F3: ('grade', -1), pygame.K_F4: ('grade', 1),
        pygame.K_F5: ('nitidez', -0.1), pygame.K_F6: ('nitidez', 0.1),
        pygame.K_F7: ('sigma', -0.1), pygame.K_F8: ('sigma', 0.1),
    }

    def __init__(self):
        self.enabled = False
        self.roi = (0.35, 0.35, 0.65, 0.65)
        self.drag_start = None
        self.image_rect = pygame.Rect(310, 180, 940, 560)

    def point(self, pos):
        r = self.image_rect
        return (max(0, min(1, (pos[0]-r.x)/r.w)),
                max(0, min(1, (pos[1]-r.y)/r.h)))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in self.KEYS:
                image_processing.ajustar_etiqueta(*self.KEYS[event.key])
                return True
            if event.key == pygame.K_F9:
                self.enabled = not self.enabled
                self.drag_start = None
                return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.image_rect.collidepoint(event.pos):
                self.drag_start = self.point(event.pos)
                return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self.drag_start is not None:
            start, end = self.drag_start, self.point(event.pos)
            self.drag_start = None
            x0, x1 = sorted((start[0], end[0]))
            y0, y1 = sorted((start[1], end[1]))
            if (x1-x0)*self.image_rect.w >= 4 and (y1-y0)*self.image_rect.h >= 4:
                self.roi = (x0, y0, x1, y1)
                self.enabled = True
            return True
        return False

    def crop(self, frame):
        h, w = frame.shape[:2]
        a, b, c, d = self.roi
        x0, y0 = min(w-1, int(a*w)), min(h-1, int(b*h))
        x1, y1 = max(x0+1, min(w, math.ceil(c*w))), max(y0+1, min(h, math.ceil(d*h)))
        return frame[y0:y1, x0:x1]

    @staticmethod
    def fit(frame, box):
        h, w = frame.shape[:2]
        scale = min(box.w/w, box.h/h)
        rect = pygame.Rect(0, 0, max(1, int(w*scale)), max(1, int(h*scale)))
        rect.center = box.center
        return rect

    def draw(self, screen, frame, font):
        p = PARAMETROS_ETIQUETA
        lines = [
            f"ETIQUETA | F1/F2 clipLimit: {p['clip_limit']:.1f} | F3/F4 grade: {p['grade'][0]}x{p['grade'][1]}",
            f"F5/F6 nitidez: {p['nitidez']:.1f} | F7/F8 sigma: {p['sigma']:.1f} (diminuir/aumentar)",
            'Arraste o mouse na imagem geral para selecionar ROI | F9: abrir/fechar lupa',
            'TAB: original na imagem e na lupa | 1-5: filtros | movimento: WASD/setas',
        ]
        for i, line in enumerate(lines):
            screen.blit(font.render(line, True, (120, 255, 120)), (310, 45+24*i))
        box = pygame.Rect(310, 180, 450 if self.enabled else 940, 560)
        self.image_rect = self.fit(frame, box)
        screen.blit(CameraViewer.frame_to_surface(frame, self.image_rect.size), self.image_rect)
        if self.enabled:
            x0, y0, x1, y1 = self.roi
            r = self.image_rect
            pygame.draw.rect(screen, (255, 210, 80),
                             pygame.Rect(r.x+x0*r.w, r.y+y0*r.h, (x1-x0)*r.w, (y1-y0)*r.h), 2)
            crop = self.crop(frame)
            zoom = self.fit(crop, pygame.Rect(780, 180, 470, 560))
            screen.blit(CameraViewer.frame_to_surface(crop, zoom.size), zoom)
            screen.blit(font.render('ROI ampliada (sem OCR)', True, (255, 210, 80)), (790, 155))
        if self.drag_start is not None:
            a, b = self.drag_start
            c, d = self.point(pygame.mouse.get_pos())
            r = self.image_rect
            pygame.draw.rect(screen, (80, 200, 255),
                             pygame.Rect(r.x+min(a,c)*r.w, r.y+min(b,d)*r.h,
                                         abs(c-a)*r.w, abs(d-b)*r.h), 2)
