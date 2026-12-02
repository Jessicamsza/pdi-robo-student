import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import cv2
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc_app'))
import image_processing as pdi


class DesafiosTest(unittest.TestCase):
    def setUp(self):
        pdi.restaurar_ruidos()
        pdi.desafios=deepcopy(pdi.DESAFIOS_PADRAO)
        pdi.set_modo(0)

    def tearDown(self):
        self.setUp()

    def test_repeticoes_por_filtro(self):
        frame=np.full((32,48,3),80,np.uint8)
        pdi.ruidos.update(gaussiana=True,mediana=True,vezes_gaussiana=3,vezes_mediana=2)
        with patch.object(pdi.armando,'filtro_gaussiano',wraps=pdi.armando.filtro_gaussiano) as gaussian, patch.object(pdi.armando,'filtro_mediana',wraps=pdi.armando.filtro_mediana) as median:
            pdi.aplicar_ruidos(frame)
            self.assertEqual(gaussian.call_count,3)
            self.assertEqual(median.call_count,2)

    def test_frequencia_usa_jessica(self):
        frame=np.full((48,64,3),80,np.uint8)
        pdi.ruidos['frequencias']=True
        with patch.object(pdi.jessica,'filtro_fft_periodico',wraps=pdi.jessica.filtro_fft_periodico) as fft:
            pdi.aplicar_ruidos(frame)
            self.assertEqual(fft.call_count,1)
        self.assertFalse(hasattr(pdi.armando,'filtro_fft_periodico'))

    def test_noturna_e_brilho_michelly(self):
        frame=np.full((48,64,3),40,np.uint8)
        for mode in (1,2):
            pdi.set_modo(mode);pdi.alternar_noturna()
            self.assertGreater(pdi.process_frame(frame).mean(),frame.mean())
            pdi.desafios[mode]['brilho']=-100
            self.assertLess(pdi.process_frame(frame).mean(),frame.mean())

    def test_zoom_preserva_dimensoes(self):
        frame=np.zeros((80,120,3),np.uint8);frame[30:50,50:70]=255
        pdi.set_modo(1);pdi.desafios[1]['zoom']=3
        output=pdi.process_frame(frame)
        self.assertEqual(output.shape,frame.shape)
        self.assertGreater((output>200).sum(),(frame>200).sum())

    def test_segmentacao_igual_armando(self):
        frame=np.random.default_rng(4).integers(0,256,(80,120,3),dtype=np.uint8)
        pdi.set_modo(3);pdi.desafios[3]['metodo']='Gaussiana'
        expected=cv2.adaptiveThreshold(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,15,4)
        np.testing.assert_array_equal(pdi.process_frame(frame),expected)

    def test_roi_reversa_e_fora_dos_limites(self):
        frame=np.ones((20,40,3),np.uint8)
        self.assertEqual(pdi.recortar_roi(frame,(.75,.75,.25,.25)).shape,(10,20,3))
        self.assertTrue(pdi.recortar_roi(frame,(2,2,3,3)).size)

    def test_restauracao_isolada_e_original(self):
        frame=np.full((48,64,3),80,np.uint8)
        pdi.ruidos['mediana']=True
        pdi.desafios[2]['brilho']=70
        for mode in (1,2,3):
            pdi.set_modo(mode);pdi.restaurar_desafio()
            np.testing.assert_array_equal(pdi.process_frame(frame),frame)
            self.assertTrue(pdi.ruidos['mediana'])
        pdi.ruidos['frequencias']=True;pdi.set_modo(0)
        np.testing.assert_array_equal(pdi.process_frame(frame),frame)

    def test_entrada_nao_e_alterada(self):
        frame=np.full((48,64,3),80,np.uint8);original=frame.copy()
        pdi.set_modo(1);pdi.alternar_noturna();pdi.process_frame(frame)
        np.testing.assert_array_equal(frame,original)
