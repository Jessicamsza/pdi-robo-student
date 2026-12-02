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
| 3 — Armando | Segmentação adaptativa gaussiana (janela e C) ou ROI selecionada com o mouse |

Visão noturna usa o preset linear da Michelly (contraste 1,6 e brilho +20).
Os ajustes continuam editáveis depois de ativá-lo. Desativá-lo volta brilho,
contraste e gama ao neutro. Gama usa a convenção da Michelly: **menor que 1
clareia**. Zoom é ampliação digital; não recupera informação perdida.

No desafio 3, selecione **Gaussiana** para binarização local; ela é distinta do
filtro gaussiano de redução de ruído na seção superior. Selecione **ROI** e
arraste sobre a imagem original: a região aparece ampliada na imagem processada.
ROI é uma alternativa de inspeção, não segmentação automática nem OCR.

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
