"""Lupa interativa da etiqueta via arrasto do mouse."""
import math
import pygame
import image_processing
from camera_viewer import CameraViewer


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
        self.image_rect = pygame.Rect(365, 46, 895, 640)

    def reset(self):
        self.enabled = False
        self.drag_start = None
        self.roi = (0.35, 0.35, 0.65, 0.65)

    def point(self, pos):
        r = self.image_rect
        return (
            max(0.0, min(1.0, (pos[0] - r.x) / max(1, r.w))),
            max(0.0, min(1.0, (pos[1] - r.y) / max(1, r.h))),
        )

    def handle_event(self, event):
        if event.type == pygame.WINDOWFOCUSLOST:
            self.drag_start = None
            return False
        if event.type == pygame.KEYDOWN:
            if event.key in self.KEYS:
                image_processing.ajustar_etiqueta(*self.KEYS[event.key])
                return True
            if event.key == pygame.K_F8:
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
            if (x1 - x0) * self.image_rect.w >= 6 and (y1 - y0) * self.image_rect.h >= 6:
                self.roi = (x0, y0, x1, y1)
                self.enabled = True
            return True
        return False

    def crop(self, frame):
        h, w = frame.shape[:2]
        a, b, c, d = self.roi
        x0, y0 = min(w - 1, int(a * w)), min(h - 1, int(b * h))
        x1, y1 = max(x0 + 1, min(w, math.ceil(c * w))), max(y0 + 1, min(h, math.ceil(d * h)))
        return frame[y0:y1, x0:x1]

    @staticmethod
    def fit(frame, box):
        h, w = frame.shape[:2]
        scale = min(box.w / w, box.h / h)
        rect = pygame.Rect(0, 0, max(1, int(w * scale)), max(1, int(h * scale)))
        rect.center = box.center
        return rect

    def draw(self, screen, frame, font, viewport):
        gap = 12
        if self.enabled:
            half_w = (viewport.w - gap) // 2
            left_box = pygame.Rect(viewport.x, viewport.y, half_w, viewport.h)
            right_box = pygame.Rect(viewport.x + half_w + gap, viewport.y, half_w, viewport.h)
        else:
            left_box = viewport
            right_box = None

        self.image_rect = self.fit(frame, left_box)
        screen.blit(CameraViewer.frame_to_surface(frame, self.image_rect.size), self.image_rect)

        if self.enabled and right_box is not None:
            x0, y0, x1, y1 = self.roi
            r = self.image_rect
            pygame.draw.rect(
                screen,
                (255, 210, 80),
                pygame.Rect(r.x + x0 * r.w, r.y + y0 * r.h, (x1 - x0) * r.w, (y1 - y0) * r.h),
                2,
            )
            crop = self.crop(frame)
            zoom_rect = self.fit(crop, right_box)
            screen.blit(CameraViewer.frame_to_surface(crop, zoom_rect.size), zoom_rect)
            pygame.draw.rect(screen, (72, 199, 165), zoom_rect, 1)
            screen.blit(font.render('Lupa enabled', True, (255, 210, 80)), (right_box.x + 6, right_box.y + 6))

        if self.drag_start is not None:
            a, b = self.drag_start
            c, d = self.point(pygame.mouse.get_pos())
            r = self.image_rect
            pygame.draw.rect(
                screen,
                (80, 200, 255),
                pygame.Rect(
                    r.x + min(a, c) * r.w,
                    r.y + min(b, d) * r.h,
                    abs(c - a) * r.w,
                    abs(d - b) * r.h,
                ),
                2,
            )