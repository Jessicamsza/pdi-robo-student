"""Painel lateral de controles: Visao Noturna, Segmentacao, Etiqueta e Ruidos."""
import json
from datetime import datetime
from pathlib import Path
import cv2
import pygame
import image_processing as pdi
from pipelines import etiqueta


class PainelDesafios:
    BG = (22, 28, 38)
    CARD = (30, 38, 50)
    BORDER = (46, 56, 72)
    BTN = (45, 57, 74)
    BTN_HOVER = (60, 75, 96)
    BTN_ACTIVE = (34, 122, 102)
    BTN_ACTIVE_BORDER = (72, 199, 165)
    TEXT = (236, 240, 246)
    MUTED = (155, 167, 184)
    ACCENT = (89, 218, 180)

    def __init__(self):
        self.font = pygame.font.SysFont('arial', 14)
        self.small_font = pygame.font.SysFont('arial', 13)
        self.tab_font = pygame.font.SysFont('arial', 12, bold=True)
        self.title_font = pygame.font.SysFont('arial', 14, bold=True)
        self.actions = []
        self.sliders = []
        self.dragging = None
        self.panning_zoom = False
        self.pan_last_pos = None
        self.roi_start = None
        self.original_rect = pygame.Rect(365, 46, 895, 640)
        self.message = ''
        self.tab = 'noturna'

    def text(self, screen, text, x, y, color=None, bold=False, small=False):
        font = self.title_font if bold else (self.small_font if small else self.font)
        screen.blit(font.render(str(text), True, color or self.TEXT), (x, y))

    def divider(self, screen, y):
        pygame.draw.line(screen, self.BORDER, (14, y), (331, y), 1)

    def button(self, screen, label, rect, action, selected=False, compact=False):
        rect = pygame.Rect(rect)
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        if selected:
            color = self.BTN_ACTIVE
        elif hovered:
            color = self.BTN_HOVER
        else:
            color = self.BTN

        pygame.draw.rect(screen, color, rect, border_radius=5)
        if selected:
            pygame.draw.rect(screen, self.BTN_ACTIVE_BORDER, rect, width=1, border_radius=5)

        font = self.tab_font if compact else self.font
        surf = font.render(label, True, self.TEXT)
        tx = rect.centerx - surf.get_width() // 2
        ty = rect.centery - surf.get_height() // 2
        screen.blit(surf, (tx, ty))
        self.actions.append((rect, action))

    def slider(self, screen, config, key, label, low, high, step, y):
        raw_value = config[key]
        display_value = raw_value[0] if isinstance(raw_value, tuple) else raw_value
        self.text(screen, label, 16, y, self.TEXT)

        val_txt = f'{display_value}x{display_value}' if isinstance(raw_value, tuple) else f'{display_value:g}'
        val_surf = self.small_font.render(val_txt, True, self.ACCENT)
        screen.blit(val_surf, (329 - val_surf.get_width(), y + 1))

        rect = pygame.Rect(16, y + 24, 313, 6)
        pygame.draw.rect(screen, (68, 80, 98), rect, border_radius=3)

        ratio = (display_value - low) / (high - low)
        fill_w = max(0, int(ratio * rect.width))
        if fill_w > 0:
            pygame.draw.rect(screen, self.BTN_ACTIVE, (rect.x, rect.y, fill_w, rect.height), border_radius=3)

        cx = rect.x + fill_w
        pygame.draw.circle(screen, self.ACCENT, (cx, rect.centery), 6)
        self.sliders.append((rect.inflate(12, 18), config, key, low, high, step))

    def _ativar_noturna(self):
        c = pdi.desafios[1]
        if not c['noturna']:
            c.update(noturna=True, brilho=0, contraste=1.0, gamma=0.5)

    def _ativar_segmentacao(self):
        pdi.desafios[2]['metodo'] = 'Gaussiana'

    def select_mode(self, mode):
        pdi.set_modo(mode)
        if mode == 1:
            self.tab = 'noturna'
            self._ativar_noturna()
        elif mode == 2:
            self.tab = 'segmentacao'
            self._ativar_segmentacao()
        elif mode == 3:
            self.tab = 'etiqueta'
        self.dragging = None
        self.panning_zoom = False

    def select_tab(self, tab):
        self.tab = tab
        if tab == 'noturna':
            self.select_mode(1)
        elif tab == 'segmentacao':
            self.select_mode(2)
        elif tab == 'etiqueta':
            self.select_mode(3)
        elif tab == 'ruidos':
            if pdi.modo_atual == 0:
                pdi.set_modo(1)
            self.dragging = None

    def _garantir_modo_ativo(self):
        if pdi.modo_atual == 0:
            mapa = {'noturna': 1, 'segmentacao': 2, 'etiqueta': 3}
            self.select_mode(mapa.get(self.tab, 1))

    def draw(self, screen):
        self.actions = []
        self.sliders = []
        pygame.draw.rect(screen, self.BG, (0, 0, 345, screen.get_height()))
        pygame.draw.line(screen, self.BORDER, (344, 0), (344, screen.get_height()), 1)

        self.text(screen, 'CONTROLES', 14, 14, bold=True)

        # 4 abas principais
        tabs = [
            ('noturna', 'Noturna'),
            ('segmentacao', 'Segment.'),
            ('etiqueta', 'Etiqueta'),
            ('ruidos', 'Ruidos'),
        ]
        for i, (key, label) in enumerate(tabs):
            aba_ativa = pdi.modo_atual != 0 and self.tab == key
            self.button(screen, label, (14 + i * 80, 42, 77, 32), ('tab', key), aba_ativa, compact=True)

        self.button(screen, 'Original', (14, 82, 317, 32), ('mode', 0), pdi.modo_atual == 0)

        # Status apenas dos ruídos
        pygame.draw.rect(screen, self.CARD, (14, 124, 317, 30), border_radius=5)
        active_noises = [
            label
            for key, label in [('gaussiana', 'Gaussiana'), ('mediana', 'Mediana'), ('frequencias', 'FFT')]
            if pdi.ruidos[key]
        ]
        noise_txt = ' + '.join(active_noises) if active_noises else 'desligados'
        noise_color = self.ACCENT if active_noises else self.MUTED
        self.text(screen, f'Ruidos: {noise_txt}', 24, 131, noise_color, small=True)

        self.divider(screen, 166)
        y = 180

        if self.tab == 'ruidos':
            self.text(screen, 'FILTROS DE RUIDO', 14, y, self.MUTED, bold=True, small=True)
            y += 24
            for i, (key, label) in enumerate([('gaussiana', 'Gaussiana'), ('mediana', 'Mediana'), ('frequencias', 'FFT')]):
                self.button(screen, label, (14 + i * 107, y, 103, 32), ('noise', key), pdi.ruidos[key])
            y += 52
            self.slider(screen, pdi.ruidos, 'vezes_gaussiana', 'Repeticoes', 1, 10, 1, y)
            y += 60
            self.button(screen, 'Remover ruido', (14, y, 317, 34), ('reset_noise', None))

        elif self.tab == 'noturna':
            c = pdi.desafios[1]
            self.text(screen, 'VISAO NOTURNA', 14, y, self.MUTED, bold=True, small=True)
            y += 26
            rows = [
                ('brilho', 'Brilho', -100, 100, 1),
                ('contraste', 'Contraste', 0.5, 2.5, 0.05),
                ('gamma', 'Gama', 0.1, 2.0, 0.05),
                ('zoom', 'Zoom', 1.0, 4.0, 0.1),
            ]
            for key, label, low, high, step in rows:
                self.slider(screen, c, key, label, low, high, step, y)
                y += 60

        elif self.tab == 'segmentacao':
            c = pdi.desafios[2]
            self.text(screen, 'SEGMENTACAO (ADAPTATIVA GAUSSIANA)', 14, y, self.MUTED, bold=True, small=True)
            y += 26
            self.slider(screen, c, 'janela', 'Janela adaptativa', 3, 51, 2, y)
            y += 60
            self.slider(screen, c, 'constante', 'Constante C', -20, 20, 1, y)
            y += 56

            self.divider(screen, y)
            y += 14
            self.text(screen, 'ROI', 14, y, self.MUTED, bold=True, small=True)
            y += 24
            self.button(screen, 'Capturar ROI', (14, y, 154, 32), ('open_roi', None))
            self.button(screen, 'Abrir imagem', (177, y, 154, 32), ('open_image', None))

        else:
            p = etiqueta.PARAMETROS_ETIQUETA
            self.text(screen, 'ETIQUETA (CLAHE + NITIDEZ)', 14, y, self.MUTED, bold=True, small=True)
            y += 26
            rows = [
                ('clip_limit', 'Clip Limit', 0.1, 8.0, 0.1),
                ('grade', 'Grade CLAHE', 1, 16, 1),
                ('nitidez', 'Nitidez', 0.0, 3.0, 0.1),
                ('sigma', 'Sigma', 0.1, 5.0, 0.1),
            ]
            for key, label, low, high, step in rows:
                self.slider(screen, p, key, label, low, high, step, y)
                y += 60
            self.button(screen, 'Limpar lupa', (14, y + 4, 317, 32), ('clear_lupa', None))

        # Rodapé de ações
        self.divider(screen, 656)
        reset_map = {'ruidos': 'noise', 'noturna': 1, 'segmentacao': 2, 'etiqueta': 3}
        self.button(screen, 'Restaurar', (14, 668, 154, 34), ('reset', reset_map[self.tab]))
        self.button(screen, 'Salvar secao', (177, 668, 154, 34), ('save', None))

        if self.message:
            self.text(screen, self.message[:46], 14, 714, self.ACCENT, small=True)

    def point(self, pos):
        r = self.original_rect
        return (
            max(0, min(1, (pos[0] - r.x) / r.width)),
            max(0, min(1, (pos[1] - r.y) / r.height)),
        )

    @property
    def interacting(self):
        return self.dragging is not None or self.roi_start is not None or self.panning_zoom

    def handle_event(self, event):
        if event.type == pygame.WINDOWFOCUSLOST:
            self.dragging = None
            self.roi_start = None
            self.panning_zoom = False
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = None
            self.panning_zoom = False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, (kind, value) in self.actions:
                if rect.collidepoint(event.pos):
                    if kind == 'noise':
                        pdi.ruidos[value] = not pdi.ruidos[value]
                        self._garantir_modo_ativo()
                    elif kind == 'tab':
                        self.select_tab(value)
                    elif kind == 'mode':
                        self.select_mode(value)
                    elif kind == 'reset_noise':
                        pdi.restaurar_ruidos()
                    elif kind == 'reset':
                        if value == 'noise':
                            pdi.restaurar_ruidos()
                        elif value == 1:
                            pdi.set_modo(1)
                            pdi.desafios[1].update(
                                noturna=True, brilho=0, contraste=1.0, gamma=0.5, zoom=1.0, pan_x=0.5, pan_y=0.5
                            )
                        elif value == 2:
                            pdi.set_modo(2)
                            pdi.desafios[2].update(metodo='Gaussiana', janela=15, constante=4)
                        elif value == 3:
                            pdi.set_modo(3)
                            etiqueta.restaurar()
                    self.dragging = None
                    return kind
            for slider in self.sliders:
                if slider[0].collidepoint(event.pos):
                    self.dragging = slider
                    self._garantir_modo_ativo()
                    return 'adjust'
            # Arrastar o zoom com o mouse na Visão Noturna quando zoom > 1
            if (
                pdi.modo_atual == 1
                and pdi.desafios[1]['zoom'] > 1.0
                and self.original_rect.collidepoint(event.pos)
            ):
                self.panning_zoom = True
                self.pan_last_pos = event.pos
                return 'pan'

        if self.panning_zoom and event.type == pygame.MOUSEMOTION:
            c = pdi.desafios[1]
            dx = (event.pos[0] - self.pan_last_pos[0]) / max(1, self.original_rect.width)
            dy = (event.pos[1] - self.pan_last_pos[1]) / max(1, self.original_rect.height)
            self.pan_last_pos = event.pos
            half = 0.5 / c['zoom']
            c['pan_x'] = min(1.0 - half, max(half, c.get('pan_x', 0.5) - dx / c['zoom']))
            c['pan_y'] = min(1.0 - half, max(half, c.get('pan_y', 0.5) - dy / c['zoom']))
            return 'pan'

        if self.dragging is not None and event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEMOTION):
            _, config, key, low, high, step = self.dragging
            proportion = max(0, min(1, (event.pos[0] - 16) / 313))
            val = round(max(low, min(high, low + round(proportion * (high - low) / step) * step)), 3)
            if key == 'grade':
                lado = int(val)
                config['grade'] = (lado, lado)
            else:
                config[key] = val
            if config is pdi.ruidos and key == 'vezes_gaussiana':
                pdi.ruidos['vezes_mediana'] = int(val)
            return 'adjust'
        return None

    def save(self, original, processed, mode):
        if original is None or processed is None:
            self.message = 'Sem imagem para salvar'
            return
        try:
            path = Path(__file__).resolve().parents[1] / 'registros' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            path.mkdir(parents=True)
            for name, image in [('original', original), ('processada', processed)]:
                if not cv2.imwrite(str(path / f'{name}.png'), image):
                    raise OSError('Falha ao gravar imagem')
            record = {
                'modo': mode,
                'secao': self.tab,
                'ativo': pdi.modo_atual,
                'ruidos': pdi.ruidos,
                'desafios': pdi.desafios,
                'etiqueta': etiqueta.PARAMETROS_ETIQUETA,
            }
            (path / 'parametros.json').write_text(json.dumps(record, indent=2, ensure_ascii=False))
            self.message = 'Salvo em registros/'
        except OSError as exc:
            self.message = f'Erro: {exc}'