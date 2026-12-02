"""Controles Pygame: ruídos globais acima das opções dos três desafios."""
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
        self.advanced = False

    def text(self, screen, text, x, y, color=(230,235,242)):
        screen.blit(self.font.render(text, True, color), (x,y))

    def button(self, screen, label, rect, action, selected=False):
        rect=pygame.Rect(rect)
        pygame.draw.rect(screen,(38,111,95) if selected else (51,65,83),rect,border_radius=4)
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

    def draw(self,screen):
        self.actions=[];self.sliders=[]
        pygame.draw.rect(screen,(25,33,44),(0,0,345,800))
        self.text(screen,'RUIDOS | aplicados antes dos desafios',14,12)
        for i,(key,label) in enumerate([('gaussiana','Gaussiana'),('mediana','Mediana'),('frequencias','Frequencias')]):
            self.button(screen,label,(12+i*109,38,103,28),('noise',key),pdi.ruidos[key])
        rows=[('kernel_gaussiana','Janela gaussiana',3,15,2),('vezes_gaussiana','Aplicacoes gaussiana',1,10,1),
              ('kernel_mediana','Janela mediana',3,15,2),('vezes_mediana','Aplicacoes mediana',1,10,1),
              ('raio','Frequencias: raio notch',1,15,1),('exclusao','Frequencias: exclusao central',5,80,1)]
        for i,(key,label,low,high,step) in enumerate(rows):
            self.slider(screen,pdi.ruidos,key,label,low,high,step,76+i*38)
        self.button(screen,'Restaurar ruidos',(12,310,320,28),('reset_noise',None))
        self.text(screen,'DESAFIOS',14,351)
        self.button(screen,'Original [0]',(12,377,103,28),('mode',0),pdi.modo_atual==0)
        for i in (1,2,3):
            label=f'{i} '+('Michelly' if i<3 else 'Armando')
            self.button(screen,label,(12+(i-1)*109,411,103,28),('mode',i),pdi.modo_atual==i)
        if pdi.modo_atual in (1,2):
            c=pdi.desafios[pdi.modo_atual]
            self.button(screen,'Visao noturna',(12,454,155,28),('night',None),c['noturna'])
            if pdi.modo_atual==1:
                self.button(screen,'Opcoes avancadas',(177,454,155,28),('advanced',None),self.advanced)
                self.slider(screen,c,'zoom','Zoom digital',1,4,.1,496)
                if self.advanced:
                    for i,(key,label,low,high,step) in enumerate([('brilho','Brilho',-100,100,1),('contraste','Contraste',.5,2.5,.05),('gamma','Gama (<1 clareia)',.1,2,.05)]):
                        self.slider(screen,c,key,label,low,high,step,540+i*42)
            else:
                self.slider(screen,c,'brilho','Brilho',-100,100,1,502)
                self.text(screen,'Visao noturna usa o preset de Michelly.',14,555)
        elif pdi.modo_atual==3:
            c=pdi.desafios[3]
            for i,name in enumerate(['Gaussiana','ROI','Original']):
                self.button(screen,name,(12+i*109,454,103,28),('method',name),c['metodo']==name)
            if c['metodo']=='Gaussiana':
                self.slider(screen,c,'janela','Janela adaptativa gaussiana',3,51,2,502)
                self.slider(screen,c,'constante','Constante C',-20,20,1,550)
            self.button(screen,'Capturar ROI',(12,600,155,28),('open_roi',None))
            self.button(screen,'Abrir imagem',(177,600,155,28),('open_image',None))
            self.text(screen,'ROI abre segmentacao e contagem',14,640)

        else:
            self.text(screen,'Original ignora todos os filtros.',14,466)
        if pdi.modo_atual:
            self.button(screen,'Restaurar este desafio',(12,671,320,30),('reset',None))
        self.button(screen,'Salvar estacao [F9]',(12,712,320,30),('save',None))
        self.text(screen,self.message[:45],12,760)

    def point(self,pos):
        r=self.original_rect
        return (max(0,min(1,(pos[0]-r.x)/r.width)),max(0,min(1,(pos[1]-r.y)/r.height)))

    @property
    def interacting(self):
        return self.dragging is not None or self.roi_start is not None

    def handle_event(self,event):
        if event.type==pygame.WINDOWFOCUSLOST:
            self.dragging=None;self.roi_start=None
        if event.type==pygame.MOUSEBUTTONUP and event.button==1:
            if self.roi_start is not None:
                a,b=self.roi_start;c,d=self.point(event.pos)
                if abs(c-a)*self.original_rect.width>=4 and abs(d-b)*self.original_rect.height>=4:
                    pdi.desafios[3]['roi']=(min(a,c),min(b,d),max(a,c),max(b,d))
                self.roi_start=None
            self.dragging=None
        if event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
            if pdi.modo_atual==3 and pdi.desafios[3]['metodo']=='ROI' and self.original_rect.collidepoint(event.pos):
                self.roi_start=self.point(event.pos)
                return 'roi'
            for rect,(kind,value) in self.actions:
                if rect.collidepoint(event.pos):
                    if kind=='noise':pdi.ruidos[value]=not pdi.ruidos[value]
                    elif kind=='mode':pdi.set_modo(value)
                    elif kind=='night':pdi.alternar_noturna()
                    elif kind=='advanced':self.advanced=not self.advanced
                    elif kind=='reset':pdi.restaurar_desafio()
                    elif kind=='reset_noise':pdi.restaurar_ruidos()
                    elif kind=='method':
                        if value == 'ROI':
                            return 'open_roi'
                        pdi.desafios[3]['metodo']=value
                    return kind
            for slider in self.sliders:
                if slider[0].collidepoint(event.pos):self.dragging=slider
        if self.dragging is not None and event.type in (pygame.MOUSEBUTTONDOWN,pygame.MOUSEMOTION):
            _,config,key,low,high,step=self.dragging
            proportion=max(0,min(1,(event.pos[0]-18)/307))
            config[key]=round(max(low,min(high,low+round(proportion*(high-low)/step)*step)),3)
            return 'adjust'
        return None

    def draw_roi(self,screen):
        if pdi.modo_atual!=3 or pdi.desafios[3]['metodo']!='ROI':return
        a,b,c,d=pdi.desafios[3]['roi']
        if self.roi_start is not None:
            a,b=self.roi_start;c,d=self.point(pygame.mouse.get_pos())
        r=self.original_rect
        rectangle=pygame.Rect(r.x+min(a,c)*r.width,r.y+min(b,d)*r.height,abs(c-a)*r.width,abs(d-b)*r.height)
        pygame.draw.rect(screen,(255,216,95),rectangle,2)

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
