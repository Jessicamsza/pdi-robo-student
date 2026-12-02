# Missão no túnel — processamento de imagens em tempo real

O objetivo do projeto é percorrer o circuito com um robô equipado com câmera e resolver as estações de desafio por meio do processamento das imagens recebidas durante o trajeto. Ao encontrar baixa iluminação, ruídos, uma etiqueta pouco legível ou objetos que precisam ser identificados e contados, a equipe ajusta o tratamento no console para obter uma imagem que permita interpretar a cena e tomar a decisão necessária para continuar a missão.

O trabalho segue o escopo do **manual do participante**: aplicar as técnicas de processamento digital de imagens às situações encontradas no percurso e justificar as escolhas e os parâmetros utilizados. A solução reúne ajustes de iluminação, redução de ruídos, realce de detalhes, segmentação e análise de regiões de interesse. O resultado de cada tratamento pode ser comparado com a imagem original e registrado para a apresentação e a defesa técnica.

Durante a operação, a equipe utiliza as abas **Noturna**, **Segment.** e **Etiqueta**, além do bloco **Filtros de ruído**. Os controles por mouse permitem adaptar os parâmetros à imagem recebida, sem interromper a aplicação para editar o código. A análise por ROI utiliza uma captura congelada para selecionar a região e conferir a contagem de objetos. Os números apresentados abaixo correspondem aos atalhos do console.

## Etapas dos desafios

| Situação no circuito | Recurso do console | Técnicas e finalidade |
|---|---|---|
| Pouca iluminação e detalhes distantes | Noturna — tecla `1` | Brilho e contraste lineares, correção gama por LUT e zoom digital para revelar tons escuros e facilitar a inspeção |
| Separar objetos do fundo sob iluminação desigual | Segmentação — tecla `2` | Conversão para cinza e limiarização adaptativa gaussiana para criar uma máscara binária local |
| Inspecionar e contar objetos em uma região | Capturar ROI, dentro de Segmentação | Recorte manual; segmentação por Gaussiana, Otsu ou Canny; contagem por máscaras, morfologia e contornos |
| Melhorar etiqueta ou código de barras | Etiqueta — tecla `3` | Escala de cinza, CLAHE, realce de nitidez e lupa; mediana opcional para ruído sal e pimenta |
| Reduzir ruídos antes do tratamento escolhido | Bloco Filtros de ruído | Gaussiana, mediana e rejeição de frequências periódicas por FFT |
| Comparar com a aquisição | Original — tecla `0` | Exibe o frame sem aplicar filtros |

## Arquitetura do sistema

O sistema separa a aquisição de imagens, o processamento no computador e o envio de comandos de movimento. O robô fornece a imagem e executa comandos; o console realiza os tratamentos de PDI e recebe as decisões do operador.

```mermaid
flowchart LR
    R[Robô com ESP32-CAM] -->|Imagem| G[Gateway da atividade]
    G -->|HTTP / MJPEG| A[CameraViewer]
    R -.->|HTTP / MJPEG no modo de bancada| A
    V[Imagem ou vídeo local] --> S[MediaFileSource]
    A --> M[main.py]
    S --> M
    U[Operador: mouse e teclado] --> M
    M --> P[image_processing + pipelines]
    P --> I[Interface Pygame]
    M --> T[ROI Manager + Tkinter]
    M --> C[Cliente de controle]
    C -->|UDP no modo gateway| G
    G -->|Encaminhamento do controle| R
    C -.->|UDP no modo de bancada| R
    M --> F[PNG e JSON no disco]
```

### Responsabilidades das camadas

| Camada | Componentes | Responsabilidade |
|---|---|---|
| Equipamento | ESP32-CAM e firmware de bancada | Capturar a cena e receber comandos para o robô; o repositório inclui firmware para ESP32-CAM/L298N |
| Infraestrutura da atividade | Gateway externo | Disponibilizar o stream e receber comandos do estudante sem exigir conexão direta ao robô |
| Aquisição | `CameraViewer`, `MediaFileSource` | Entregar imagens coloridas a partir de HTTP/MJPEG, vídeo ou imagem |
| Coordenação | `main.py` | Processar eventos, obter frames, chamar o pipeline, atualizar a tela e aplicar condições de parada |
| Processamento | `image_processing.py`, `pipelines/` | Manter parâmetros e transformar os pixels conforme o tratamento ativo |
| Interface | `PainelDesafios`, `EtiquetaInspection` | Expor filtros e parâmetros, comparar a imagem e selecionar a lupa |
| Inspeção de ROI | `ROIManager`, `roi_tool.py` | Administrar a janela Tkinter, selecionar uma região congelada e segmentar/contar objetos |
| Controle | `GatewayRobotClient`, `RobotClient`, `NullRobotClient` | Enviar movimentos pelo canal adequado ou simular o cliente sem motores |
| Persistência | Salvamento do painel e da ROI | Registrar imagens e, no console principal, os parâmetros da experiência |

O gateway é infraestrutura externa: o console contém seu **cliente**, não uma implementação do servidor do gateway. O firmware incluído atende ao desenvolvimento de bancada; não é necessário modificá-lo para ajustar filtros no computador.

### Aquisição e concorrência

O `CameraViewer` lê o stream HTTP/MJPEG em uma thread de aquisição. Extrai os JPEGs do fluxo, decodifica-os com OpenCV e mantém o frame mais recente protegido por um lock. Isso evita criar uma fila crescente de imagens antigas quando o processamento fica mais lento que a câmera. Há tentativas de reconexão e contadores de recebimento, erros de conexão e decodificação.

O leitor considera a idade do último frame, com limite padrão de **3 segundos**, para não manter indefinidamente uma referência visual antiga como se estivesse atualizada. No modo local, `MediaFileSource` usa `imread` para imagens e `VideoCapture` para vídeos; a leitura do vídeo acompanha seu intervalo de frames dentro do loop principal, sem a thread de rede.

O loop principal do Pygame executa os eventos, o processamento e a renderização. A janela Tkinter é administrada pelo `ROIManager`, que permite atualizar sua interface junto ao console. O envio UDP ocorre em outra thread, independente da aquisição de imagens. Essa separação reduz interferências entre espera de rede, atualização visual e envio de comandos, mas não garante tempo real rígido.

### Comunicação e controle manual

O canal de imagens usa **HTTP/MJPEG**: uma sequência de imagens JPEG transmitidas por HTTP. O canal de controle usa **UDP**, enviando campos textuais no formato `V:valor,W:valor,F:valor`, correspondentes ao comando linear, angular e flash. No gateway, um token configurado acrescenta o campo `T:token`. O sinal angular pode ser ajustado por configuração para adequar a direção ao equipamento.

Os clientes reenviam o comando mais recente a **20 Hz** por padrão. Se o comando de movimento não for atualizado durante **0,8 segundo**, o fail-safe local passa a enviar velocidades linear e angular iguais a zero. Essas configurações pertencem à comunicação e são independentes do limite de FPS do console. UDP não confirma por si só que o robô recebeu ou executou um comando.

No modo vídeo, `NullRobotClient` mantém a interface esperada pelo programa sem enviar movimentos. Assim, a mesma aplicação permite desenvolver e comparar técnicas com arquivos antes do ensaio com hardware.

### Representação das imagens e estado do processamento

A função `process_frame(frame)` recebe uma matriz de imagem do OpenCV e devolve o resultado do tratamento. Na explicação das técnicas, a imagem colorida é representada pelo modelo **RGB**, formado pelos canais vermelho (R), verde (G) e azul (B), com intensidades de 0 a 255 por canal. Essa notação descreve as componentes de cor; a disposição dos canais na memória é tratada pelas conversões da biblioteca.

Conversões para cinza são utilizadas quando a técnica depende apenas da intensidade. Quando necessário, o resultado em cinza é replicado em três canais para exibição. `None` representa ausência de frame. No modo gateway, o processamento recebe a imagem disponibilizada pela infraestrutura da atividade.

Os estados de filtros globais e desafios ficam em `image_processing.py`; os parâmetros específicos da etiqueta ficam em `pipelines/etiqueta.py`. A interface altera esses valores, que passam a valer no processamento seguinte. O programa não identifica automaticamente a estação nem escolhe filtros por reconhecimento de cena: a seleção é feita pelo operador.

## Fundamentos das operações utilizadas

Estas operações aparecem em diferentes etapas do pipeline e ajudam a interpretar os resultados:

| Operação | Como funciona | Efeito e cuidado na competição |
|---|---|---|
| RGB → cinza | Combina os canais por pesos de luminância, aproximadamente `0,299 R + 0,587 G + 0,114 B` | Simplifica a análise de intensidade, mas elimina diferenças que dependem apenas da cor |
| RGB → HSV | Separa matiz, saturação e valor | Permite detectar regiões coloridas pela saturação; o detector de tampas não busca uma matiz específica |
| Convolução gaussiana | Usa pesos proporcionais a `exp(−(x²+y²)/(2σ²))`, normalizados para somar 1 | Reduz variações locais; quanto maior a suavização, maior a perda de detalhes finos |
| Mediana | Ordena os valores da vizinhança e escolhe o central | Rejeita valores impulsivos; repetições excessivas também podem eliminar estruturas pequenas |
| Limiarização adaptativa | Compara cada pixel com um limiar calculado na sua vizinhança | Tolera variações de iluminação espacial; janela pequena pode fragmentar objetos |
| Otsu | Escolhe o limiar que maximiza a separação estatística entre duas classes de intensidade | Dispensa limiar manual, mas sombras e histogramas pouco separados podem prejudicar a máscara |
| Canny | Calcula gradientes, afina máximos locais e conecta bordas por histerese entre dois limiares | Mostra os limites dos objetos; bordas não são equivalentes a regiões preenchidas para contagem |
| OU entre máscaras | Aceita um pixel branco presente em qualquer uma das máscaras | Combina evidências de escuridão e saturação, mas também reúne falsos positivos de ambas |
| Abertura morfológica | Erosão seguida de dilatação | Remove pequenas regiões brancas e conexões finas; pode eliminar objetos pequenos |
| Fechamento morfológico | Dilatação seguida de erosão | Fecha pequenos buracos e interrupções; pode juntar objetos próximos |
| Contornos externos | Localiza os limites externos de componentes da máscara | Oferece candidatos à contagem; um componente pode conter mais de um objeto encostado |
| Retângulo rotacionado | Envolve o contorno com um retângulo de área mínima | Permite medir alongamento e ocupação mesmo quando o objeto está inclinado |
| CLAHE | Equaliza histogramas locais com limitação de contraste e interpolação entre regiões | Melhora contraste local; limite elevado pode realçar ruído |
| Máscara de desfoque | Soma à imagem uma fração da diferença entre ela e sua versão suavizada | Realça bordas existentes; não recupera detalhes ausentes |
| Interpolação bicúbica | Estima pixels ampliados a partir de uma vizinhança e funções cúbicas | Torna o zoom visualmente suave sem aumentar a resolução óptica da captura |

As seções seguintes detalham a combinação dessas operações, os parâmetros efetivamente usados e o resultado esperado em cada desafio.

## Pipeline completo

```mermaid
flowchart TD
    A[Gateway, câmera do robô ou arquivo local] --> B[Aquisição da imagem colorida]
    B --> C{Modo Original?}
    C -->|Sim| D[Cópia sem filtros]
    C -->|Não| E[Gaussiana opcional]
    E --> F[Mediana opcional]
    F --> G[FFT opcional]
    G --> H{Tratamento selecionado}
    H --> I[Noturna: brilho/contraste → gama LUT → zoom]
    H --> J[Segmentação: cinza → limiar adaptativo gaussiano]
    H --> K[Etiqueta: cinza → CLAHE → nitidez]
    I --> L[Exibição Pygame]
    J --> L
    K --> L
    D --> L
    L --> M[Salvar original, resultado e parâmetros]
    B --> N[Capturar cópia congelada para ROI]
    N --> O[Selecionar região na janela Tkinter]
    O --> P[Segmentar ou detectar e contar objetos]
    P --> Q[Exibir e salvar resultado da ROI]
```

A cada frame, `process_frame(frame)` aplica primeiro os filtros globais ligados e depois **um** tratamento selecionado. Noturna, Segmentação e Etiqueta são alternativas, não etapas acumuladas entre si. Os filtros globais permanecem configurados ao trocar de aba, mas o modo Original ignora todos eles.

A ROI constitui um fluxo separado: recebe uma cópia do **frame original**, sem os filtros globais. A janela trabalha com essa imagem congelada ou com um arquivo selecionado. A aquisição do console continua, mas o robô permanece parado enquanto a janela ROI estiver aberta.

## 1. Tratamento de ruídos

Os botões Gaussiana, Mediana e FFT podem ser ligados independentemente. Quando combinados, a ordem é sempre **Gaussiana → Mediana → FFT**. Todos começam desligados.

### Filtro gaussiano

Cada pixel é substituído por uma média ponderada da vizinhança, dando maior peso aos pixels próximos. A implementação usa `GaussianBlur`, com kernel padrão **5 × 5**. Isso reduz oscilações pequenas de intensidade e suaviza a imagem, mas também pode borrar bordas e barras estreitas.

### Filtro de mediana

Cada pixel é substituído pela mediana dos valores da vizinhança, usando `medianBlur` com kernel padrão **5 × 5**. É especialmente útil para ruído **sal e pimenta**, pois remove pontos claros e escuros isolados sem fazer uma média entre eles e o fundo.

O controle **Repetições**, de **1 a 10**, define a mesma quantidade de aplicações para Gaussiana e Mediana. Só os filtros ligados são executados. As aplicações são sucessivas sobre o mesmo frame; não há acumulação temporal. Para códigos de barras, começar com uma aplicação da mediana ajuda a evitar perda de barras finas.

### Filtro de frequências — FFT

1. **Preparação:** converte a imagem para cinza e calcula a transformada de Fourier bidimensional, deslocando as baixas frequências para o centro.
2. **Busca:** usa o espectro logarítmico e desconsidera uma região central na procura do pico mais forte. A exclusão padrão tem raio de **15 pixels do espectro**.
3. **Rejeição:** aplica uma máscara com dois discos de rejeição, de raio padrão **4**, no pico escolhido e em seu ponto simétrico.
4. **Reconstrução:** calcula a transformada inversa, limita os valores a 0–255 e devolve uma imagem cinza replicada em três canais.

Essa rejeição pode atenuar padrões periódicos, como faixas repetidas. A seleção de um par de picos é heurística: também pode remover detalhes legítimos, inclusive padrões de um código de barras. O filtro perde a informação de cor e não deve ser habilitado automaticamente para qualquer ruído. Frames com dimensão mínima menor que 32 pixels são devolvidos sem esse tratamento.

Os kernels e os raios citados são parâmetros definidos no código; o painel atual oferece os botões de ativação e o controle compartilhado de repetições. A repetição não se aplica à FFT.

## 2. Noturna: iluminação e zoom

**Ajuste linear:** aplica `I₁ = clip(α · I + β)`, em que `α` controla o contraste e `β` o brilho. O brilho desloca as intensidades; o contraste altera a diferença entre elas. Valores excessivos podem saturar pixels e eliminar detalhes.

**Correção gama:** aplica `I₂ = 255 · (I₁ / 255)^γ` por uma tabela de consulta de 256 entradas, usando `cv2.LUT`. A tabela é armazenada em cache para reutilização. Nesta implementação, **gama menor que 1 clareia**, gama igual a 1 mantém os valores e gama maior que 1 escurece. O ajuste não linear permite clarear tons escuros sem somar o mesmo valor a toda a imagem.

**Preset da interface:** ao ativar Noturna pela primeira vez, o painel inicia com **gama 0,5, brilho 0 e contraste 1**. Depois disso, os controles continuam manuais. O botão Restaurar retorna a esse preset, com zoom 1× e enquadramento centralizado.

**Zoom:** recorta a região escolhida e a amplia ao tamanho do frame com interpolação bicúbica. Com zoom acima de 1×, arrastar sobre a imagem desloca o enquadramento. A ampliação facilita observar detalhes existentes, mas não recupera informação que a câmera deixou de capturar.

| Controle | Faixa no painel |
|---|---|
| Brilho | −100 a 100 |
| Contraste | 0,5 a 2,5 |
| Gama | 0,1 a 2,0 |
| Zoom | 1× a 4× |

## 3. Segmentação ao vivo

**Pré-processamento:** após os filtros globais opcionais, converte o frame para escala de cinza.

**Limiar local:** utiliza `adaptiveThreshold` com `ADAPTIVE_THRESH_GAUSSIAN_C` e `THRESH_BINARY`. Para cada pixel, calcula um limiar a partir da média ponderada gaussiana da vizinhança, subtraindo a constante `C`. Pixels acima desse limiar ficam brancos; os demais ficam pretos.

**Ajustes:** a janela deve ser ímpar e varia de **3 a 51**, com padrão **15**. A constante `C` varia de **−20 a 20**, com padrão **4**. A janela define a escala da vizinhança; `C` altera a separação entre claro e escuro.

**Resultado:** a máscara evidencia diferenças locais entre objetos e fundo, sendo útil quando uma única intensidade de corte não atende a toda a cena. A ponderação gaussiana do limiar adaptativo é uma operação diferente do filtro gaussiano do bloco de ruídos. Esta etapa, sozinha, não conta objetos.

## 4. ROI: inspeção e contagem

Em Segmentação, use **Capturar ROI** para congelar o frame atual ou **Abrir imagem** para escolher um arquivo. Arraste sobre a imagem da janela para delimitar a região de interesse.

### Segmentação do recorte

Com a contagem desativada, a ferramenta oferece:

- **Original:** mantém o recorte sem segmentação.
- **Gaussiana:** converte para cinza e aplica limiarização adaptativa gaussiana, com janela e `C` ajustáveis.
- **Otsu:** escolhe um limiar global a partir da distribuição das intensidades, separando duas classes. Funciona melhor quando objeto e fundo apresentam intensidades suficientemente distintas.
- **Canny:** detecta bordas com limiares 50 e 150, destacando contornos em vez de preencher os objetos.

### Contagem de tampas coloridas

**Pré-processamento:** converte a ROI para cinza e suaviza com um filtro gaussiano **5 × 5**.

**Máscara de regiões escuras:** aplica binarização adaptativa gaussiana invertida para destacar regiões mais escuras que a vizinhança, como tampas pretas e sombras.

**Máscara de cores:** converte a ROI para HSV e seleciona pixels com saturação `S > mediana(S) + 40` e luminosidade `V > 35`. Isso ajuda a incluir tampas coloridas que apresentam brilho parecido com o fundo.

**União:** combina as duas máscaras com OU, aceitando pixels encontrados por qualquer uma delas.

**Limpeza:** uma abertura morfológica remove pequenas regiões e um fechamento preenche pequenos buracos, usando um elemento estruturante elíptico.

**Contagem:** busca contornos externos e aceita regiões acima da área mínima configurada, abaixo de **15% da área da ROI** e com ocupação do retângulo rotacionado de pelo menos **0,5**. Cada região aceita recebe uma marcação verde e conta como um objeto.

### Contagem de corpos alongados

**Pré-processamento:** converte para cinza e aplica suavização gaussiana **5 × 5**.

**Máscara:** usa Otsu ou limiar adaptativo gaussiano, escolhendo a polaridade conforme os objetos sejam claros ou escuros.

**Limpeza:** aplica abertura e fechamento com kernel elíptico.

**Seleção:** filtra contornos pela área mínima, área máxima de **60% da ROI**, ocupação do retângulo de pelo menos **0,45** e razão entre lado maior e menor. O alongamento padrão é **3**, favorecendo objetos compridos.

**Agrupamentos:** a opção de separar agrupados estima a quantidade pela razão entre a área de cada região e uma área de referência obtida do percentil 25 das áreas aceitas, quando há pelo menos duas regiões. É uma estimativa por área; não separa fisicamente os contornos unidos.

Os detectores têm pipeline próprio e substituem a segmentação simples quando a contagem está ligada. **Ver máscara** ajuda a conferir o que foi selecionado. A contagem é uma heurística dependente de enquadramento, sombras, oclusões e parâmetros; deve ser conferida visualmente. **Limpar ROI** desfaz a seleção, e **Salvar resultado** grava o resultado em PNG.

## 5. Etiqueta e código de barras

**Redução de ruído opcional:** para sal e pimenta, habilite Mediana no bloco de ruídos. Esse tratamento acontece antes da etapa de etiqueta e precisa ser escolhido pelo operador.

**Escala de cinza:** concentra o processamento nas intensidades que diferenciam barras, letras e fundo.

**Contraste local — CLAHE:** equaliza o histograma em pequenas regiões, limitando o ganho de contraste para conter a amplificação de ruído. Ajuda a evidenciar detalhes de uma etiqueta com iluminação desigual. O padrão é `clip_limit = 1,4` e grade **2 × 2**; a grade representa a quantidade de regiões, não um kernel em pixels.

**Nitidez — máscara de desfoque:** cria uma versão suavizada com Gaussiana e combina `saída = (1 + n) · imagem_CLAHE − n · imagem_suavizada`, com nitidez `n = 0,6` e `sigma = 1,0` por padrão. Isso realça transições entre barras e fundo, mas valores altos podem gerar halos e reforçar ruído residual.

**Lupa:** arrastar um retângulo sobre a imagem mostra a região ampliada ao lado do frame tratado. **Limpar lupa** retorna à visualização inteira. A lupa serve à inspeção visual; não executa leitura automática do código.

| Controle | Faixa no painel | Padrão |
|---|---|---|
| Clip Limit | 0,1 a 8,0 | 1,4 |
| Grade CLAHE | 1 × 1 a 16 × 16 | 2 × 2 |
| Nitidez | 0 a 3 | 0,6 |
| Sigma | 0,1 a 5,0 | 1,0 |

## Tecnologias utilizadas

| Tecnologia | Uso |
|---|---|
| Python | Aplicação, coordenação dos módulos e controle do processamento |
| OpenCV — `opencv-python >= 4.10` | Captura de arquivos, conversões de cor, filtros, limiarização, morfologia, contornos, redimensionamento e gravação PNG |
| NumPy — `numpy >= 2.0` | Matrizes de pixels, máscaras, operações numéricas, LUT e FFT bidimensional |
| Pygame — `pygame >= 2.6` | Janela principal, renderização, botões, sliders e eventos de teclado/mouse |
| Tkinter | Janela ROI e seleção de arquivos; sua disponibilidade depende da instalação do Python |
| Requests — `requests >= 2.32` | Acesso ao fluxo HTTP/MJPEG da câmera ou gateway |
| Biblioteca padrão Python | Comunicação UDP com `socket`, execução concorrente com `threading`, arquivos, configuração por ambiente e registros JSON |
| VS Code | Edição e execução/depuração com as configurações de `.vscode/launch.json` |

As versões listadas são os limites mínimos de `requirements.txt`, não um travamento das versões instaladas. O processamento usa técnicas clássicas de PDI, sem modelo de aprendizado de máquina.

## Instalação e execução

Na raiz do repositório, crie um ambiente virtual com Python 3.10 ou superior:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m tkinter
```

No Windows/PowerShell, ative com `.venv\Scripts\Activate.ps1`. O último comando verifica se o Tkinter abre uma janela; caso o módulo esteja ausente, instale o suporte Tk da distribuição do Python utilizada. A aplicação precisa de ambiente gráfico.

No VS Code, selecione o ambiente em **Python: Select Interpreter**. A configuração de interpretador do repositório pode apontar para um caminho específico de outra máquina. Em **Executar e Depurar**, escolha o teste com vídeo, o gateway oficial ou o robô de bancada e pressione **F5**.

### Testar com imagem ou vídeo local

```bash
PDI_MODE=video PDI_MEDIA_SOURCE="/caminho/absoluto/video.mp4" python pc_app/main.py
```

Esse modo também aceita imagem e não envia comandos aos motores. Vídeos são repetidos por padrão; use `PDI_MEDIA_LOOP=false` para desativar a repetição.

### Usar o gateway da atividade

```bash
PDI_MODE=gateway PDI_GATEWAY_HOST="IP_DO_GATEWAY" python pc_app/main.py
```

É o modo padrão. Usa HTTP/MJPEG em `http://HOST:8090/stream` e controle UDP na porta `4211`. Quando exigido pela infraestrutura, configure `PDI_SESSION_TOKEN` no ambiente, sem publicar credenciais no repositório.

### Usar robô de bancada

```bash
PDI_MODE=robot PDI_ROBOT_IP="IP_DO_ROBO" python pc_app/main.py
```

Usa HTTP/MJPEG em `http://IP:81/stream` e controle UDP na porta `4210`. Os comandos acima usam a sintaxe de shell do Linux/macOS. Endereços completos, portas, frequência de envio e demais opções podem ser definidos pelas variáveis descritas em [config.py](pc_app/config.py).

## Operação e registro dos resultados

| Ação | Controle |
|---|---|
| Original / Noturna / Segmentação / Etiqueta | `0` / `1` / `2` / `3` ou botões |
| Comparar temporariamente com o original | Manter `Tab` pressionado |
| Ajustar parâmetros | Arrastar os sliders com o mouse |
| Mover o enquadramento com zoom noturno | Arrastar sobre a imagem com zoom maior que 1× |
| Selecionar lupa da etiqueta | Arrastar um retângulo sobre a imagem |
| Conduzir o robô | `WASD` ou setas |
| Parar / alterar velocidade / alternar flash | `Espaço` / `+` e `−` / `L` |
| Salvar frame e parâmetros | Botão Salvar ou `F9` |
| Fechar ROI ou encerrar o console | `Esc` |

**Restaurar** retorna os parâmetros da aba aos padrões: preset noturno com gama 0,5; segmentação gaussiana com janela 15 e `C = 4`; ou parâmetros padrão da etiqueta. Os filtros globais continuam ligados. Para restaurá-los e desligá-los, use **Limpar**, no bloco Filtros de ruído.

**Salvar/F9** cria uma pasta com data e hora em `pc_app/registros/`, contendo `original.png`, `processada.png` e `parametros.json`. O JSON registra o modo, a seção, os filtros globais e os parâmetros dos desafios e da etiqueta. O salvamento da janela ROI é independente e grava seu PNG; não equivale ao registro completo do console.

O console força parada ao perder foco, ficar sem imagem processável, interagir com controles que bloqueiam movimento ou manter a janela ROI aberta. O limite de atualização configurado é 30 FPS por padrão; o desempenho efetivo depende da aquisição, resolução, filtros e computador. Verifique a resposta visual e a latência no equipamento da competição.

## Organização do código

```text
pc_app/
├── main.py                    # Loop de interface, aquisição e condução
├── config.py                  # Configuração por variáveis de ambiente
├── image_processing.py        # Estado e ordem do pipeline
├── camera_viewer.py           # Aquisição/exibição da câmera
├── media_source.py            # Arquivos de imagem e vídeo
├── gateway_client.py          # Controle via gateway
├── robot_client.py            # Controle direto do robô
├── null_robot_client.py       # Execução sem motores
├── pipelines/
│   ├── filtros_espaciais.py    # Gaussiana e mediana
│   ├── FFT.py                 # Rejeição de ruído periódico
│   ├── visao_noturna.py        # Ajuste linear e gama LUT
│   ├── etiqueta.py            # CLAHE e nitidez
│   └── roi_processing.py      # Presets de segmentação da ROI
└── ui/
    ├── painel_desafios.py     # Abas, sliders e registro dos parâmetros
    ├── etiqueta_inspection.py # Lupa interativa
    ├── roi_manager.py         # Ciclo de vida da janela ROI
    └── roi_tool.py            # Seleção, máscaras e contagem
```

## Registro para a defesa técnica

Para cada estação, registre a cena original, o problema observado, as técnicas escolhidas e os parâmetros aplicados. Compare o resultado com a imagem original e explique quais detalhes ficaram mais visíveis, quais limitações permaneceram e como o tratamento ajudou a resolver o desafio previsto no manual do participante.
