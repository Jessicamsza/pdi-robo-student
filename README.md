# Console PDI — integração dos desafios

Integração local das branches `michelly`, `armando` e `jessica`. Também foram
buscadas e comparadas `main` e `Weslley` (esta última está igual à main no estado
consultado). Os commits usados estão em `docs/branches_origem.json`.

## Executar no VS Code

Abra a pasta deste repositório. Em **Executar e Depurar**, escolha uma das
configurações e pressione **F5**:

- **PDI: testar vídeo**: informe o caminho absoluto de uma imagem ou vídeo.
- **PDI: gateway oficial**: informe o endereço fornecido pelo professor.
- **PDI: robô de bancada**: informe o IP da ESP32 de desenvolvimento.

O interpretador configurado aponta para o ambiente Python já usado neste
computador. Em outra máquina, crie `.venv`, instale `requirements.txt` e use
**Python: Select Interpreter** para selecioná-lo. Extensões recomendadas:
Python e Python Debugger. Caso o gateway use token, defina `PDI_SESSION_TOKEN`
no ambiente, sem colocar credenciais nos arquivos do repositório.

## Organização do painel

A seção **RUÍDOS** fica acima dos desafios e é aplicada primeiro:

1. Gaussiana de Armando, com janela ímpar 3–15 e 1–10 aplicações.
2. Mediana de Armando, com janela ímpar 3–15 e 1–10 aplicações.
3. Frequências da branch Jessica, com raio do notch e exclusão central.

Os três controles são independentes. Repetições são espaciais sobre o mesmo
frame; não acumulam imagens de instantes anteriores. Mais aplicações suavizam
mais, mas podem apagar letras e aumentar a latência.

| Desafio | Controles |
|---|---|
| 1 — Michelly | Zoom central 1–4×, visão noturna e opções avançadas de brilho, contraste e gama |
| 2 — Michelly | Visão noturna e barra de brilho, permitindo aumentar ou diminuir |
| 3 — Armando | Segmentação adaptativa gaussiana (janela e C) ou ROI com captura, segmentação e contagem |

Visão noturna usa o preset linear da Michelly (contraste 1,6 e brilho +20).
Os ajustes continuam editáveis depois de ativá-lo. Desativá-lo volta brilho,
contraste e gama ao neutro. Gama usa a convenção da Michelly: **menor que 1
clareia**. Zoom é ampliação digital; não recupera informação perdida.

No desafio 3, **Gaussiana** continua aplicando binarização local ao stream.
**ROI** ou **Capturar ROI** abre a ferramenta atualizada de Armando em uma
janela separada com uma cópia congelada do frame original. **Abrir imagem**
permite selecionar um arquivo local. A aquisição ao vivo continua no console,
mas o comando permanece em parada enquanto houver uma janela ROI aberta.

Na janela ROI:

1. Arraste na imagem congelada para marcar a região.
2. Escolha Original, Gaussiana, Otsu ou Canny para segmentar o recorte.
3. Ative **Detectar e contar objetos** para usar **Tampas coloridas** ou
   **Corpo alongado**; ajuste janela, C, kernel, área mínima e alongamento.
4. **Ver máscara** alterna a visualização da máscara durante a contagem.
5. **Limpar ROI** volta à imagem inteira; **Salvar resultado** grava o PNG;
   **Fechar** retorna à operação normal do console.

O modo de contagem usa seu próprio pipeline; a opção de segmentação superior
é usada quando a contagem está desativada. Em Tampas coloridas, a detecção
combina contraste local e saturação; os controles Objetos/Limiar/Alongamento/
Separar agrupados são específicos do modo Corpo alongado. A contagem e a
separação por área são heurísticas, não reconhecimento ou garantia de objetos.
A ferramenta recebe o frame original, sem reaplicar os filtros globais.
A opção “Gaussiana (melhor)” é o rótulo original da branch Armando, não uma
garantia de superioridade para qualquer cena.

**Restaurar este desafio** volta apenas aquela estação aos valores neutros
(incluindo zoom/ROI e segmentação). Não afeta os ajustes dos outros desafios ou
a seção de ruídos. **Restaurar ruídos** desliga e zera a configuração global
para os padrões iniciais. **Original [0]** ignora todos os filtros para comparar.

## Operação e registros

- **0/1/2/3**: original/desafios.
- **WASD/setas**: condução manual; **Espaço**: parar; **+/-**: velocidade.
- **L**: flash; **Esc**: encerrar.
- **F9**: grava original, resultado e configurações JSON em `registros/`.

O controle comanda parada ao arrastar parâmetros/ROI, perder foco, não ter
imagem processável ou encerrar. A aquisição e os clientes de comunicação do
clone foram preservados. No modo vídeo não há envio a motores. Nenhum controle
de navegação automática foi incluído.

## Origem e limites

- `pipelines/michelly.py`: funções de brilho/contraste e LUT gama da branch Michelly.
- `pipelines/armando.py`: mediana e gaussiana da branch Armando. O limiar adaptativo
  gaussiano foi integrado em `image_processing.py` com a mesma operação/parâmetros.
- `pipelines/jessica.py`: função `filtro_fft_periodico` extraída diretamente da
  branch Jessica. Não existe uma segunda implementação FFT no módulo Armando.

No estado publicado consultado, a função FFT da Jessica é idêntica à existente
na branch Armando: rejeita um par de picos fora do centro, retornando cinza em
BGR. A integração muda a origem/módulo e a interface, não inventa um algoritmo
diferente. É uma heurística experimental e pode apagar textura real; fica
**desligada por padrão**. Use o comparativo original para avaliar sua aplicação.

A interface nova usa apenas Pygame, já dependência do projeto, para reunir os
controles em uma janela. Evita dois loops de interface independentes. O código
mantém PDI clássico, interpretação humana e o contrato `process_frame(frame)`.

Validação: 16 testes (infraestrutura, repetições, origem FFT, iluminação, zoom,
segmentação, ROI e restauração) passaram. Interface renderizada e inspecionada;
seleção ROI, controles avançados, gravação e encerramento exercitados sem janela.
A conexão real com o robô e a latência na bancada ainda devem ser validadas.

Registro de IA: integração e testes preparados pelo Codex a pedido da equipe,
com código das branches identificadas. A equipe deve revisar, experimentar e
explicar as técnicas e os parâmetros usados na defesa do projeto.


## Correção da ROI — branch Armando 6134d38

Integrado `roi_tool.py` do commit `6134d38`: janela de frame congelado,
segmentação e detecção/contagem. A interface Tkinter original foi mantida;
`roi_manager.py` gerencia seu ciclo junto ao Pygame e bloqueia movimento durante
inspeção. `pipelines/roi_processing.py` adapta os quatro presets ao console,
sem reintroduzir o FFT antigo. Os controles de janela/C também atualizam a
segmentação quando a contagem está desligada. Demais algoritmos de detecção
foram preservados. Python precisa de Tkinter (verificado neste computador).

Validação: 20 testes passaram; teste integrado abriu a janela, selecionou ROI,
exercitou os quatro presets e os dois detectores, exibiu máscara, salvou e
fechou. O teste usou vídeo, sem conexão com motores. A avaliação com objetos
reais e o robô continua necessária. O documento LaTeX anterior descreve a ROI
antiga de ampliação e deve ser atualizado antes da apresentação.
