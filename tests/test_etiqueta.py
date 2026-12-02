import sys,unittest
from pathlib import Path
from copy import deepcopy
import numpy as np
import cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc_app'))
import image_processing as pdi
from pipelines import etiqueta

class EtiquetaTest(unittest.TestCase):
    def setUp(self):
        pdi.desafios=deepcopy(pdi.DESAFIOS_PADRAO);pdi.restaurar_ruidos();pdi.set_modo(3)
    def tearDown(self):
        pdi.set_modo(0)
    def test_matches_michelly_defaults(self):
        frame=np.random.default_rng(1).integers(0,256,(100,150,3),dtype=np.uint8)
        np.testing.assert_array_equal(pdi.process_frame(frame),etiqueta.processar(frame))
    def test_median_before_label(self):
        frame=np.random.default_rng(3).integers(0,256,(100,150,3),dtype=np.uint8)
        pdi.ruidos.update(mediana=True,kernel_mediana=5)
        np.testing.assert_array_equal(pdi.process_frame(frame),etiqueta.processar(cv2.medianBlur(frame,5)))
    def test_lupa_and_restore(self):
        frame=np.full((100,200,3),80,np.uint8)
        pdi.desafios[3].update(lupa=True,roi=(.25,.25,.75,.75),clip_limit=4)
        self.assertEqual(pdi.process_frame(frame).shape,(50,100,3))
        pdi.restaurar_desafio()
        self.assertEqual(pdi.process_frame(frame).shape,frame.shape)
        self.assertEqual(pdi.desafios[3]['clip_limit'],1.4)
