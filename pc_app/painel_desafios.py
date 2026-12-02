"""Abas de ajustes: Desafio 1, Desafio 2 e Ruídos."""
import json
from datetime import datetime
from pathlib import Path
import cv2
import pygame
import image_processing as pdi


class PainelDesafios:
    def __init__(self):
        self.font = pygame.font.SysFont('arial', 15)
        self.actions = []
        self.sliders = []
        self.dragging = None
        self.roi_start = None
        self.original_rect = pygame.Rect(360, 122, 440, 330)
        self.message = 'Selecione um desafio; ajuste com o mouse.'
        self.tab = 'desafio0'

    def text(self, screen, text, x, y, color=(230,235,242)):
        screen.blit(self.font.render(text, True, color), (x,y))

    def button(self, screen, label, rect, action, selected=False):
        rect=pygame.Rect(rect)
        color = (38,111,95) if selected else (51,65,83)
        if rect.collidepoint(pygame.mouse.get_pos()):
            color = tuple(min(255, channel + 22) for channel in color)
        pygame.draw.rect(screen,color,rect,border_radius=4)
        self.text(screen,label,rect.x+6,rect.y+5)
        self.actions.append((rect,action))

    def slider(self,screen,config,key,label,low,high,step,y):
        value=config[key]
        self.text(screen,f'{label}: {value:g}',16,y)
        rect=pygame.Rect(18,y+24,307,6)
        pygame.draw.rect(screen,(83,95,111),rect)
        x=rect.x+int((value-low)/(high-low)*rect.width)
        pygame.draw.circle(screen,(89,218,180),(x,rect.centery),6)
        self.sliders.append((rect.inflate(12,16),config,key,low,high,step))

    def select_mode(self, mode):
        pdi.set_modo(mode)
        if mode:
            self.tab = {3: 'desafio0', 1: 'desafio1', 2: 'desafio2'}[mode]
        self.dragging = None

    def draw(self,screen):
        self.actions=[];self.sliders=[]
        pygame.draw.rect(screen,(25,33,44),(0,0,345,800))
        self.text(screen,'CONTROLES DA IMAGEM',14,14)
        for i,(key,label) in enumerate([('desafio0','Desafio 0'),('desafio1','Desafio 1'),('desafio2','Desafio 2'),('ruidos','Ruidos')]):
            self.button(screen,label,(10+i*83,44,79,32),('tab',key),self.tab==key)
        self.button(screen,'Original [O]',(12,88,155,30),('mode',0),pdi.modo_atual==0)
        self.button(screen,'Aplicar desafio',(177,88,155,30),('apply',None),pdi.modo_atual!=0)
        self.text(screen,'Ativo: '+pdi.NOMES[pdi.modo_atual],14,130)
        active=[label for key,label in [('gaussiana','Gauss'),('mediana','Mediana'),('frequencias','FFT')] if pdi.ruidos[key]]
        self.text(screen,'Ruidos: '+(' + '.join(active) if active else 'desligados'),14,152)
        if pdi.modo_atual==0:
            self.text(screen,'Original ignora filtros. Clique Aplicar.',14,174,(255,205,120))
        if self.tab=='ruidos':
            self.text(screen,'REDUCAO DE RUIDO',14,210)
            for i,(key,label) in enumerate([('gaussiana','Gaussiana'),('mediana','Mediana'),('frequencias','Frequencias')]):
                self.button(screen,label,(12+i*109,240,103,30),('noise',key),pdi.ruidos[key])
            rows=[('kernel_gaussiana','Janela gaussiana',3,15,2),('vezes_gaussiana','Aplicacoes gaussiana',1,10,1),
                  ('kernel_mediana','Janela mediana',3,15,2),('vezes_mediana','Aplicacoes mediana',1,10,1),
                  ('raio','Frequencias: raio notch',1,15,1),('exclusao','Frequencias: exclusao central',5,80,1)]
            for i,(key,label,low,high,step) in enumerate(rows):
                self.slider(screen,pdi.ruidos,key,label,low,high,step,286+i*51)
            self.text(screen,'Aplicados antes da iluminacao/segmentacao.',14,615)
            self.button(screen,'Restaurar ruidos',(12,660,320,32),('reset_noise',None))
        elif self.tab=='desafio0':
            c=pdi.desafios[3]
            self.text(screen,'ETIQUETA / CODIGO DE BARRAS',14,210)
            self.button(screen,'Sal e pimenta',(12,240,155,32),('salt',3))
            self.button(screen,'Lupa por mouse',(177,240,155,32),('lupa',None),c['lupa'])
            rows=[('clip_limit','Contraste local (CLAHE)',.1,8,.1),
                  ('grade','Grade CLAHE (lado)',1,16,1),
                  ('nitidez','Intensidade da nitidez',0,3,.1),
                  ('sigma','Sigma da nitidez',.1,5,.1)]
            for i,(key,label,low,high,step) in enumerate(rows):
                self.slider(screen,c,key,label,low,high,step,300+i*62)
            self.text(screen,'Arraste na imagem original para ampliar.',14,568)
            self.text(screen,'Roda do mouse: ajuste fino sobre a barra.',14,594)
            self.button(screen,'Restaurar desafio 0',(12,660,320,32),('reset',3))
        elif self.tab=='desafio1':
            c=pdi.desafios[1]
            self.text(screen,'BAIXA LUZ / VISAO NOTURNA',14,210)
            self.button(screen,'Visao noturna',(12,240,155,32),('night',None),c['noturna'])
            self.button(screen,'Sal e pimenta',(177,240,155,32),('salt',None))
            rows=[('brilho','Brilho',-100,100,1),('contraste','Contraste',.5,2.5,.05),
                  ('gamma','Gama (<1 clareia)',.1,2,.05),('zoom','Zoom digital',1,4,.1)]
            for i,(key,label,low,high,step) in enumerate(rows):
                self.slider(screen,c,key,label,low,high,step,300+i*62)
            self.text(screen,'Sal e pimenta: mediana 5, uma aplicacao.',14,571)
            self.text(screen,'Ajuste a luz preservando os detalhes.',14,597)
            self.button(screen,'Restaurar desafio 1',(12,660,320,32),('reset',1))
        else:
            c=pdi.desafios[2]
            self.text(screen,'SEGMENTACAO / INSPECAO ROI',14,210)
            for i,name in enumerate(['Gaussiana','ROI','Original']):
                self.button(screen,name,(12+i*109,240,103,32),('method',name),c['metodo']==name)
            if c['metodo']=='Gaussiana':
                self.slider(screen,c,'janela','Janela adaptativa gaussiana',3,51,2,304)
                self.slider(screen,c,'constante','Constante C',-20,20,1,368)
            self.button(screen,'Capturar ROI',(12,458,155,32),('open_roi',None))
            self.button(screen,'Abrir imagem',(177,458,155,32),('open_image',None))
            self.text(screen,'ROI: selecao, mascara e contagem.',14,519)
            self.text(screen,'O robo permanece parado na janela ROI.',14,546)
            self.button(screen,'Restaurar desafio 2',(12,660,320,32),('reset',2))
        self.button(screen,'Salvar estacao [F9]',(12,710,320,32),('save',None))
        self.text(screen,self.message[:45],12,762)

    def point(self,pos):
        r=self.original_rect
        return (max(0,min(1,(pos[0]-r.x)/r.width)),max(0,min(1,(pos[1]-r.y)/r.height)))

    @property
    def interacting(self):
        return self.dragging is not None or self.roi_start is not None

    def handle_event(self,event):
        if event.type==pygame.WINDOWFOCUSLOST:
            self.dragging=None;self.roi_start=None
        if event.type==pygame.MOUSEWHEEL:
            for rect,config,key,low,high,step in self.sliders:
                if rect.collidepoint(pygame.mouse.get_pos()):
                    config[key]=round(max(low,min(high,config[key]+event.y*step)),3)
                    return 'adjust'
        if event.type==pygame.MOUSEBUTTONUP and event.button==1:
            if self.roi_start is not None:
                a,b=self.roi_start;c,d=self.point(event.pos)
                if abs(c-a)*self.original_rect.width>=4 and abs(d-b)*self.original_rect.height>=4:
                    pdi.desafios[3].update(roi=(min(a,c),min(b,d),max(a,c),max(b,d)),lupa=True)
                self.roi_start=None
            self.dragging=None
        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            if pdi.modo_atual==3 and self.original_rect.collidepoint(event.pos):
                self.roi_start=self.point(event.pos)
                return 'roi'
            for rect,(kind,value) in self.actions:
                if rect.collidepoint(event.pos):
                    if kind=='noise':pdi.ruidos[value]=not pdi.ruidos[value]
                    elif kind=='tab':
                        self.tab=value
                        if value!='ruidos':self.select_mode({'desafio0':3,'desafio1':1,'desafio2':2}[value])
                    elif kind=='mode':self.select_mode(value)
                    elif kind=='apply':
                        self.select_mode({'desafio0':3,'desafio1':1,'desafio2':2}.get(self.tab,pdi.modo_atual or 1))
                    elif kind=='night':
                        self.select_mode(1);pdi.alternar_noturna()
                    elif kind=='lupa':
                        self.select_mode(3);pdi.desafios[3]['lupa']=not pdi.desafios[3]['lupa']
                    elif kind=='salt':
                        self.select_mode(value or 1)
                        pdi.ruidos.update(mediana=True,kernel_mediana=5,vezes_mediana=1,gaussiana=False,frequencias=False)
                        self.message='Mediana 5 aplicada antes do realce.'
                    elif kind=='reset':
                        self.select_mode(value);pdi.restaurar_desafio()
                    elif kind=='reset_noise':pdi.restaurar_ruidos()
                    elif kind=='method':
                        self.select_mode(2)
                        if value=='ROI':return 'open_roi'
                        pdi.desafios[2]['metodo']=value
                    self.dragging=None
                    return kind
            for slider in self.sliders:
                if slider[0].collidepoint(event.pos):self.dragging=slider
        if self.dragging is not None and event.type in (pygame.MOUSEBUTTONDOWN,pygame.MOUSEMOTION):
            _,config,key,low,high,step=self.dragging
            proportion=max(0,min(1,(event.pos[0]-18)/307))
            config[key]=round(max(low,min(high,low+round(proportion*(high-low)/step)*step)),3)
            return 'adjust'
        return None

    def draw_lupa(self,screen):
        if pdi.modo_atual!=3 or not (pdi.desafios[3]['lupa'] or self.roi_start):
            return
        a,b,c,d=pdi.desafios[3]['roi']
        if self.roi_start is not None:
            a,b=self.roi_start;c,d=self.point(pygame.mouse.get_pos())
        r=self.original_rect
        pygame.draw.rect(screen,(255,215,80),pygame.Rect(
            r.x+min(a,c)*r.width,r.y+min(b,d)*r.height,
            abs(c-a)*r.width,abs(d-b)*r.height),2)

    def save(self,original,processed,mode):
        if original is None or processed is None:
            self.message='Sem imagem valida para salvar';return
        try:
            path=Path(__file__).resolve().parents[1]/'registros'/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            path.mkdir(parents=True)
            for name,image in [('original',original),('processada',processed)]:
                if not cv2.imwrite(str(path/f'{name}.png'),image):raise OSError('Captura nao foi gravada')
            record={'modo':mode,'desafio':pdi.modo_atual,'ruidos':pdi.ruidos,'desafios':pdi.desafios}
            (path/'parametros.json').write_text(json.dumps(record,indent=2,ensure_ascii=False))
            self.message='Captura e parametros salvos em registros/'
        except OSError as exc:self.message=f'Erro: {exc}'
