import logging
import time

import pygame

from camera_viewer import CameraViewer
from config import (
    APP_VERSION,
    CONTROL_ANGULAR_SIGN,
    CONTROL_COMMAND_TIMEOUT_SEC,
    CONTROL_PACKET_REPEATS,
    CONTROL_SEND_HZ,
    DEFAULT_SPEED,
    FLASH_OFF_VALUE,
    FLASH_ON_VALUE,
    FPS,
    GATEWAY_CONTROL_PORT,
    GATEWAY_HOST,
    GATEWAY_STREAM_URL,
    LOG_LEVEL,
    MAX_SPEED,
    MEDIA_LOOP,
    MEDIA_SOURCE,
    MIN_SPEED,
    ROBOT_CAMERA_URL,
    ROBOT_IP,
    ROBOT_UDP_PORT,
    RUN_MODE,
    SESSION_TOKEN,
    SPEED_STEP,
    VALID_RUN_MODES,
    WINDOW_H,
    WINDOW_W,
)
from gateway_client import GatewayRobotClient
import image_processing
from image_processing import process_frame
from painel_desafios import PainelDesafios
from roi_manager import RoiManager
from media_source import MediaFileSource
from null_robot_client import NullRobotClient
from robot_client import RobotClient


logger = logging.getLogger(__name__)


MODE_LABELS = {
    "gateway": "gateway da atividade",
    "robot": "robô direto de desenvolvimento",
    "video": "arquivo local",
}


PROFILE_KEYS = {pygame.K_0: 0, pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3}


def console_title():
    return "Console PDI | " + image_processing.NOMES[image_processing.modo_atual]


def configure_logging():
    level = getattr(logging, LOG_LEVEL, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def draw_text(screen, text, x, y, font, color=(235, 235, 235)):
    screen.blit(font.render(str(text), True, color), (x, y))


def get_manual_command(keys):
    if keys[pygame.K_w] or keys[pygame.K_UP]:
        return "forward"
    if keys[pygame.K_s] or keys[pygame.K_DOWN]:
        return "backward"
    if keys[pygame.K_a] or keys[pygame.K_LEFT]:
        return "left"
    if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
        return "right"
    return "stop"


def send_robot_command(robot, command):
    actions = {
        "forward": robot.forward,
        "backward": robot.backward,
        "left": robot.left,
        "right": robot.right,
        "stop": robot.stop,
    }
    return actions.get(command, robot.stop)()


def build_runtime():
    if RUN_MODE not in VALID_RUN_MODES:
        valid = ", ".join(sorted(VALID_RUN_MODES))
        raise ValueError(f"PDI_MODE inválido: {RUN_MODE}. use: {valid}")

    if RUN_MODE == "gateway":
        source = CameraViewer(GATEWAY_STREAM_URL)
        robot = GatewayRobotClient(
            gateway_host=GATEWAY_HOST,
            control_port=GATEWAY_CONTROL_PORT,
            session_token=SESSION_TOKEN,
            send_hz=CONTROL_SEND_HZ,
            packet_repeats=CONTROL_PACKET_REPEATS,
            angular_sign=CONTROL_ANGULAR_SIGN,
            command_timeout_sec=CONTROL_COMMAND_TIMEOUT_SEC,
        )
        source_description = GATEWAY_STREAM_URL
        control_description = f"{GATEWAY_HOST}:{GATEWAY_CONTROL_PORT}"
        control_enabled = True
        return source, robot, source_description, control_description, control_enabled

    if RUN_MODE == "robot":
        source = CameraViewer(ROBOT_CAMERA_URL)
        robot = RobotClient(
            robot_ip=ROBOT_IP,
            udp_port=ROBOT_UDP_PORT,
            send_hz=CONTROL_SEND_HZ,
            packet_repeats=CONTROL_PACKET_REPEATS,
            angular_sign=CONTROL_ANGULAR_SIGN,
            command_timeout_sec=CONTROL_COMMAND_TIMEOUT_SEC,
        )
        source_description = ROBOT_CAMERA_URL
        control_description = f"{ROBOT_IP}:{ROBOT_UDP_PORT}"
        control_enabled = True
        return source, robot, source_description, control_description, control_enabled

    if not MEDIA_SOURCE:
        raise ValueError(
            "PDI_MEDIA_SOURCE precisa apontar para uma imagem ou vídeo quando PDI_MODE=video"
        )

    source = MediaFileSource(MEDIA_SOURCE, loop=MEDIA_LOOP)
    robot = NullRobotClient()
    source_description = MEDIA_SOURCE
    control_description = "desativado"
    control_enabled = False
    return source, robot, source_description, control_description, control_enabled


def main():
    configure_logging()
    logger.info("iniciando pdi student console v%s", APP_VERSION)
    logger.info("modo: %s", RUN_MODE)

    source, robot, source_description, control_description, control_enabled = build_runtime()
    logger.info("fonte: %s", source_description)
    logger.info("controle: %s", control_description)

    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    pygame.display.set_caption(console_title())
    clock = pygame.time.Clock()
    panel = PainelDesafios()
    roi_manager = RoiManager()
    roi_request = None
    save_requested = False
    focused = True

    font = pygame.font.SysFont("monospace", 24)
    small_font = pygame.font.SysFont("monospace", 16)
    tiny_font = pygame.font.SysFont("monospace", 14)

    speed = DEFAULT_SPEED
    flash_enabled = False
    running = True
    processing_error = None
    processing_ms = 0.0
    last_processing_log = 0.0

    robot.set_speed(speed)
    robot.set_flash(FLASH_OFF_VALUE)
    robot.stop()

    try:
        while running:
            clock.tick(FPS)

            for event in pygame.event.get():
                action = panel.handle_event(event)
                if action in ("open_roi", "open_image"):
                    robot.stop()
                    roi_request = action
                if action == "save":
                    save_requested = True
                if event.type == pygame.WINDOWFOCUSLOST:
                    focused = False
                    robot.stop()
                elif event.type == pygame.WINDOWFOCUSGAINED:
                    focused = True
                if event.type == pygame.QUIT:
                    running = False
                    continue
                if event.type != pygame.KEYDOWN:
                    continue

                if event.key == pygame.K_F9:
                    save_requested = True
                elif event.key == pygame.K_SPACE:
                    robot.stop()
                elif event.key in PROFILE_KEYS:
                    image_processing.set_modo(PROFILE_KEYS[event.key])
                    logger.info("perfil PDI: %s", image_processing.NOMES[image_processing.modo_atual])
                    pygame.display.set_caption(console_title())
                elif event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    speed = min(MAX_SPEED, speed + SPEED_STEP)
                    robot.set_speed(speed)
                    logger.info("velocidade manual: %s", speed)
                elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    speed = max(MIN_SPEED, speed - SPEED_STEP)
                    robot.set_speed(speed)
                    logger.info("velocidade manual: %s", speed)
                elif event.key == pygame.K_l and control_enabled:
                    flash_enabled = not flash_enabled
                    robot.set_flash(FLASH_ON_VALUE if flash_enabled else FLASH_OFF_VALUE)
                    logger.info("flash: %s", "on" if flash_enabled else "off")

            if not running:
                robot.stop()
                break
            input_frame = source.read_frame()
            processed_frame = None
            processing_error = None

            if input_frame is not None:
                started_at = time.perf_counter()
                try:
                    processed_frame = process_frame(input_frame)
                    if processed_frame is None:
                        raise ValueError("process_frame retornou none")
                except Exception as exc:
                    processing_error = str(exc)
                    now = time.monotonic()
                    if now - last_processing_log >= 2.0:
                        logger.exception("falha no pipeline de processamento")
                        last_processing_log = now
                finally:
                    processing_ms = (time.perf_counter() - started_at) * 1000.0

            if roi_request is not None:
                robot.stop()
                try:
                    roi_manager.open(input_frame, from_file=roi_request == "open_image")
                    panel.message = "ROI: frame congelado; robo parado"
                except Exception as exc:
                    logger.exception("falha ao abrir ROI")
                    panel.message = f"Erro ROI: {exc}"
                roi_request = None
            if roi_manager.active:
                robot.stop()
            roi_manager.update()

            keys = pygame.key.get_pressed()
            command = get_manual_command(keys) if control_enabled else "stop"

            # quando existe robô, ausência de referência visual sempre força parada.
            if keys[pygame.K_SPACE] or processed_frame is None or not focused or panel.interacting or roi_manager.active:
                command = "stop"

            send_robot_command(robot, command)

            robot_status = robot.get_status()
            source_status = source.get_status()

            if save_requested:
                panel.save(input_frame, processed_frame, RUN_MODE)
                save_requested = False

            screen.fill((18, 23, 31))
            panel.draw(screen)
            draw_text(screen, "MISSAO NO TUNEL | Console PDI", 365, 16, font)
            draw_text(screen, f"{MODE_LABELS[RUN_MODE]} | perfil: {image_processing.NOMES[image_processing.modo_atual]}",
                      365, 52, small_font, (110, 222, 190))
            for frame, x, label in [(input_frame, 360, "CAMERA ORIGINAL"),
                                    (processed_frame, 820, "IMAGEM PROCESSADA")]:
                draw_text(screen, label, x, 92, small_font)
                pygame.draw.rect(screen, (8, 11, 16), (x, 122, 440, 330))
                if frame is not None:
                    height, width = frame.shape[:2]
                    scale = min(440 / width, 330 / height)
                    size = (max(1, int(width * scale)), max(1, int(height * scale)))
                    surface = CameraViewer.frame_to_surface(frame, target_size=size)
                    position = (x + (440-size[0])//2, 122+(330-size[1])//2)
                    screen.blit(surface, position)
                    if x == 360:
                        panel.original_rect = pygame.Rect(position, size)
                else:
                    draw_text(screen, "Sem imagem valida", x+20, 270, small_font, (255,180,100))

            panel.draw_roi(screen)
            status_lines = [
                f"Fonte: {source_description[:88]}",
                f"Stream: {'OK' if source_status['opened'] else 'SEM IMAGEM'} | "
                f"Frames: {source_status['frames_received']} | Reconexoes: {source_status['reconnects']}",
                f"Processamento: {processing_ms:.1f} ms | Interface: {clock.get_fps():.1f} FPS",
                f"Comando: {command} | Velocidade: {speed} | Flash: {'on' if flash_enabled else 'off'}",
                f"UDP: {robot_status['packets_sent']} pacotes | Erros: {robot_status['send_errors']} | "
                f"Fail-safe: {'ativo' if robot_status['failsafe_active'] else 'normal'}",
                "WASD / setas: dirigir | ESPACO: parar | +/-: velocidade | L: flash",
                "0: original | 1/2/3: desafio | F9: salvar | ESC: sair",
                "Ao arrastar um ajuste ou perder foco, o console comanda parada.",
                "Restaurar desafio preserva ruidos. Use Restaurar ruidos para limpa-los.",
            ]
            if roi_manager.active:
                status_lines[3] = "ROI ABERTA: frame congelado; comando de parada mantido"
            if not control_enabled:
                status_lines[3] = "MODO VIDEO: nenhum comando enviado a motores"
            for index, text in enumerate(status_lines):
                draw_text(screen, text, 365, 482+index*27, tiny_font)
            if processing_error:
                draw_text(screen, "ERRO: " + processing_error[:85], 365, 754,
                          tiny_font, (255, 125, 125))

            pygame.display.flip()
    finally:
        logger.info("encerrando aplicação")
        robot.stop()
        robot.set_flash(FLASH_OFF_VALUE)
        robot.close()
        source.release()
        roi_manager.close()
        pygame.quit()


if __name__ == "__main__":
    main()
