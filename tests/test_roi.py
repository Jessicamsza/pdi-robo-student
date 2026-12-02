import sys
import unittest
from pathlib import Path
import cv2
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pc_app'))
from roi_tool import detectar, detectar_alongados, detectar_tampas, PRESETS_SEGMENTACAO
from pipelines.roi_processing import aplicar_ajustes_pdi

PARAMS = dict(modo='Corpo alongado',metodo='Otsu',objetos='Escuros',janela=31,
              constante_c=12,kernel=3,area_min=.1,alongamento=3.,separar=False)

class RoiTest(unittest.TestCase):
    def test_count_two_separated_bodies(self):
        frame=np.full((200,300,3),255,np.uint8)
        cv2.rectangle(frame,(30,30),(45,160),(0,0,0),-1)
        cv2.rectangle(frame,(180,30),(195,160),(0,0,0),-1)
        saved=frame.copy()
        result,mask,total=detectar(frame,PARAMS)
        self.assertEqual(total,2)
        self.assertEqual(result.shape,frame.shape)
        self.assertEqual(mask.shape,frame.shape[:2])
        np.testing.assert_array_equal(frame,saved)

    def test_colored_caps(self):
        frame=np.full((200,300,3),230,np.uint8)
        cv2.rectangle(frame,(30,30),(55,65),(180,30,30),-1)
        cv2.rectangle(frame,(180,100),(205,135),(180,30,30),-1)
        _,_,total=detectar_tampas(frame,PARAMS)
        self.assertEqual(total,2)

    def test_constant_image_no_body(self):
        _,_,total=detectar_alongados(np.full((80,100,3),200,np.uint8),PARAMS)
        self.assertEqual(total,0)

    def test_segmentation_presets_and_original(self):
        frame=np.random.default_rng(3).integers(0,255,(80,100,3),dtype=np.uint8)
        for name,config in PRESETS_SEGMENTACAO.items():
            result=aplicar_ajustes_pdi(frame,config)
            self.assertEqual(result.shape[:2],frame.shape[:2])
            self.assertEqual(result.dtype,np.uint8)
            if name=='Original':np.testing.assert_array_equal(result,frame)
            else:self.assertTrue(set(np.unique(result)) <= {0,255})
