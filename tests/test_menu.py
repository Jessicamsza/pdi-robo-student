import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import sys,unittest
from pathlib import Path
from copy import deepcopy
import pygame
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc_app'))
import image_processing as pdi
from painel_desafios import PainelDesafios

class MenuTest(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.screen=pygame.Surface((1280,800))
        self.panel=PainelDesafios()
        pdi.desafios=deepcopy(pdi.DESAFIOS_PADRAO)
        pdi.restaurar_ruidos();pdi.set_modo(0)

    def tearDown(self):
        pdi.restaurar_ruidos();pdi.set_modo(0);pygame.quit()

    def click(self,action):
        self.panel.draw(self.screen)
        rect=next(rect for rect,item in self.panel.actions if item==action)
        return self.panel.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=rect.center))

    def test_illumination_controls_visible_without_advanced_button(self):
        self.click(('tab','desafio1'));self.panel.draw(self.screen)
        self.assertEqual({item[2] for item in self.panel.sliders},{'brilho','contraste','gamma','zoom'})
        self.assertEqual(pdi.modo_atual,1)

    def test_noise_tab_keeps_challenge(self):
        self.click(('tab','desafio2'))
        self.click(('tab','ruidos'))
        self.assertEqual(pdi.modo_atual,2)
        self.click(('noise','mediana'))
        self.assertTrue(pdi.ruidos['mediana'])

    def test_salt_pepper_and_restore(self):
        self.click(('tab','desafio1'))
        self.click(('salt',None))
        self.assertTrue(pdi.ruidos['mediana'])
        self.assertEqual(pdi.ruidos['kernel_mediana'],5)
        self.click(('night',None));self.click(('reset',1))
        self.assertEqual(pdi.desafios[1]['brilho'],0)
        self.assertTrue(pdi.ruidos['mediana'])

    def test_roi_routes_to_frozen_window(self):
        self.click(('tab','desafio2'))
        self.assertEqual(self.click(('method','ROI')),'open_roi')
        self.assertEqual(pdi.modo_atual,2)
