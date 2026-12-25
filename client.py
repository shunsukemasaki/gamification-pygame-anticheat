import pygame
import sys
import math
import random
import socket
import json
import threading
import os
import time
from PIL import Image, ImageSequence

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ==========================================================
# TRATAMENTO DE ARGUMENTOS E BLINDAGEM DE ÁUDIO (BOT / HEADLESS)
# ==========================================================
is_bot_mode = "--bot-circular" in sys.argv
bot_vel = 1.0
if is_bot_mode:
    try:
        idx = sys.argv.index("--bot-circular")
        if idx + 1 < len(sys.argv):
            bot_vel = float(sys.argv[idx + 1])
    except (ValueError, IndexError):
        bot_vel = 1.0
    
    # Evita o erro de ALSA / PulseAudio ao abrir múltiplos clientes/bots simultâneos
    os.environ['SDL_AUDIODRIVER'] = 'dummy'

SERVER_IP = "127.0.0.1"
PORT = 5555

SCREEN_WIDTH, SCREEN_HEIGHT = 600, 600
TARGET_FPS = 60

my_player_id = "1"
remote_players = {}
network_lock = threading.Lock()
is_connected = False

player_x, player_y = 20.0, 400.0
player_hp = 100.0
is_dead = False
death_time = None

is_banned = False
ban_reason = ""
ban_time = None

target_x, target_y = None, None
MOVE_SPEED = 250.0
current_direction = 'down'
current_frame = 0
frame_timer = 0.0

is_attacking = False
attack_frame = 0
attack_timer = 0.0

client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    client_socket.settimeout(2.0)
    client_socket.connect((SERVER_IP, PORT))
    initial_data = client_socket.makefile('r').readline()
    if initial_data:
        parsed = json.loads(initial_data)
        my_player_id = str(parsed.get("id", "1"))
        is_connected = True
        client_socket.settimeout(None)
        print(f"[REDE] Conectado! Player #{my_player_id}")
except Exception as e:
    print(f"[REDE AVISO] Servidor offline ({e}). Modo Local Ativo.")

def network_thread():
    global remote_players, is_connected, player_hp, is_dead, death_time, is_banned, ban_reason, ban_time
    buffer = ""
    while is_connected:
        try:
            data = client_socket.recv(4096).decode('utf-8')
            if not data:
                break
            buffer += data
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                if line.strip():
                    msg = json.loads(line)
                    if isinstance(msg, dict):
                        # Verifica se o servidor enviou ordem de Banimento
                        if msg.get("type") == "ban":
                            is_banned = True
                            ban_reason = msg.get("reason", "Uso de bot detectado")
                            ban_time = time.time()
                            print(f"[BAN] Você foi banido do servidor: {ban_reason}")
                            is_connected = False
                            break
                        else:
                            with network_lock:
                                remote_players = msg
                                if my_player_id in remote_players:
                                    my_data = remote_players[my_player_id]
                                    player_hp = float(my_data.get("hp", player_hp))
                                    if player_hp <= 0 and not is_dead:
                                        is_dead = True
                                        death_time = time.time()
                                        print("[CLIENTE] Você morreu! O jogo fechará em 5 segundos.")
        except Exception:
            is_connected = False
            break

if is_connected:
    threading.Thread(target=network_thread, daemon=True).start()

pygame.init()
try:
    pygame.mixer.init()
except Exception as e:
    print(f"[AVISO] Mixer de áudio desativado para esta instância: {e}")

is_fullscreen = False
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption(f"TuxGuard - Player #{my_player_id}")
clock = pygame.time.Clock()

class AnimatedGIF:
    def __init__(self, filename):
        self.frames = []
        self.durations = []
        self.current_frame = 0
        self.last_update = time.time()
        self.loaded = False

        path = resource_path(filename)
        if os.path.exists(path):
            try:
                pil_gif = Image.open(path)
                for frame in ImageSequence.Iterator(pil_gif):
                    frame_rgba = frame.convert("RGBA")
                    data = frame_rgba.tobytes()
                    py_surf = pygame.image.frombytes(data, frame_rgba.size, "RGBA").convert()
                    py_surf = pygame.transform.scale(py_surf, (SCREEN_WIDTH, SCREEN_HEIGHT))
                    duration = frame.info.get("duration", 50) / 1000.0
                    if duration <= 0: duration = 0.05
                    self.frames.append(py_surf)
                    self.durations.append(duration)
                if self.frames:
                    self.loaded = True
            except Exception as e:
                print(f"[GIF ERRO] {e}")

    def update_and_draw(self, surface):
        if not self.loaded or not self.frames:
            surface.fill((30, 30, 35))
            return
        now = time.time()
        if now - self.last_update >= self.durations[self.current_frame]:
            self.current_frame = (self.current_frame + 1) % len(self.frames)
            self.last_update = now
        surface.blit(self.frames[self.current_frame], (0, 0))

bg_gif = AnimatedGIF("imagens/fundo.gif")

try:
    pygame.mixer.music.load(resource_path("audio/bgm.mp3"))
    pygame.mixer.music.set_volume(0.3)
    pygame.mixer.music.play(-1)
except Exception: pass

try:
    footstep_sfx = pygame.mixer.Sound(resource_path("audio/footstep.wav"))
    footstep_sfx.set_volume(0.3)
except Exception: footstep_sfx = None

try:
    magic_sfx = pygame.mixer.Sound(resource_path("audio/magic.mp3"))
    magic_sfx.set_volume(0.5)
except Exception: magic_sfx = None

ROWS, COLS = 8, 8
DIRECTIONS = ['down', 'left', 'right', 'up', 'extra1', 'extra2', 'extra3', 'extra4']

def load_spritesheet():
    for fname in ["imagens/player.png", "imagens/custom_sprites.png"]:
        path = resource_path(fname)
        if os.path.exists(path):
            sheet = pygame.image.load(path).convert_alpha()
            sw, sh = sheet.get_size()
            fw, fh = sw // COLS, sh // ROWS
            sprites = {d: [] for d in DIRECTIONS}
            for r, d in enumerate(DIRECTIONS):
                for c in range(COLS):
                    sprites[d].append(sheet.subsurface(pygame.Rect(c*fw, r*fh, fw, fh)))
            return sprites, fw, fh
    raise FileNotFoundError("Spritesheet não encontrada!")

sprites, frame_w, frame_h = load_spritesheet()

def load_attack_effect():
    try:
        sheet = pygame.image.load(resource_path("imagens/attack_effect.png")).convert_alpha()
        sw, sh = sheet.get_size()
        fw = sw // 2
        return [sheet.subsurface(pygame.Rect(i*fw, 0, fw, sh)) for i in range(2)]
    except Exception: return []

attack_sprites = load_attack_effect()

def get_direction(dx, dy):
    return ('right' if dx > 0 else 'left') if abs(dx) > abs(dy) else ('down' if dy > 0 else 'up')

def draw_hp_bar(surface, x, y, hp, max_hp=100, width=50, height=6):
    hp = max(0, min(max_hp, hp))
    pygame.draw.rect(surface, (180, 0, 0), (x, y, width, height))
    fill_w = int(width * (hp / max_hp))
    if fill_w > 0:
        pygame.draw.rect(surface, (0, 220, 0), (x, y, fill_w, height))
    pygame.draw.rect(surface, (0, 0, 0), (x, y, width, height), 1)

def draw_minimap(surface, players, my_id):
    mw, mh = 140, 140
    mx = SCREEN_WIDTH - mw - 15
    my = 15

    bg = pygame.Surface((mw, mh), pygame.SRCALPHA)
    bg.fill((10, 10, 25, 200))
    surface.blit(bg, (mx, my))
    pygame.draw.rect(surface, (200, 200, 220), (mx, my, mw, mh), 2)

    sx, sy = mw / SCREEN_WIDTH, mh / SCREEN_HEIGHT
    for p_id, p_info in players.items():
        if not isinstance(p_info, dict): continue
        cx = float(p_info.get("x", 0)) + (frame_w // 2)
        cy = float(p_info.get("y", 0)) + (frame_h // 2)
        dx = max(mx + 3, min(mx + mw - 3, int(mx + (cx * sx))))
        dy = max(my + 3, min(my + mh - 3, int(my + (cy * sy))))
        is_me = str(p_id) == str(my_id)
        pygame.draw.circle(surface, (0, 255, 0) if is_me else (255, 50, 50), (dx, dy), 4 if is_me else 3)

    f = pygame.font.SysFont(None, 14)
    surface.blit(f.render("RADAR", True, (180, 180, 180)), (mx + 6, my + 4))

running = True
font_player = pygame.font.SysFont(None, 18)
font_large = pygame.font.SysFont(None, 42)
font_hud = pygame.font.SysFont(None, 22)

# ==========================================================
# INICIALIZAÇÃO DA LÓGICA DO BOT CIRCULAR (CASO ATIVO)
# ==========================================================
if is_bot_mode:
    print(f"[BOT] Processo iniciado em modo circular (Velocidade: {bot_vel}x)")
    cx = random.uniform(150.0, 450.0)
    cy = random.uniform(150.0, 450.0)
    radius = random.uniform(60.0, 120.0)
    angle = random.uniform(0.0, 2.0 * math.pi)
    rot_sign = random.choice([1, -1])
    spawn_time = time.time()

while running:
    dt = clock.tick(TARGET_FPS) / 1000.0
    if dt > 0.1: dt = 0.1

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and not is_bot_mode:
            if event.key == pygame.K_F11:
                is_fullscreen = not is_fullscreen
                screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN | pygame.SCALED) if is_fullscreen else pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
            elif event.key == pygame.K_SPACE and not is_attacking and not is_dead and not is_banned:
                is_attacking = True
                attack_frame, attack_timer = 0, 0.0
                if magic_sfx: magic_sfx.play()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not is_dead and not is_banned and not is_bot_mode:
            target_x = float(event.pos[0] - frame_w // 2)
            target_y = float(event.pos[1] - frame_h // 2)

    is_moving = False
    dx, dy = 0.0, 0.0

    # ==========================================================
    # PROCESSAMENTO DE MOVIMENTO: BOT CIRCULAR vs HUMANO
    # ==========================================================
    if not is_dead and not is_banned:
        if is_bot_mode:
            t0 = time.time()
            
            angle += 0.05 * rot_sign * bot_vel
            player_x = cx + radius * math.cos(angle)
            player_y = cy + radius * math.sin(angle)

            dx_val = -rot_sign * math.sin(angle)
            current_direction = "right" if dx_val > 0 else "left"
            is_moving = True
            is_attacking = (int(angle * 10) % 10 == 0)
            attack_frame = 0 if is_attacking else 1
            
            frame_timer += dt
            if frame_timer >= 0.1:
                frame_timer = 0.0
                current_frame = (current_frame + 1) % COLS

            current_time = time.time()
            msg = "Os Bots chegaram com os refri" if current_time - spawn_time <= 5.0 else ""
        else:
            keys = pygame.key.get_pressed()
            kbd_dx = (1 if keys[pygame.K_RIGHT] or keys[pygame.K_d] else 0) - (1 if keys[pygame.K_LEFT] or keys[pygame.K_a] else 0)
            kbd_dy = (1 if keys[pygame.K_DOWN] or keys[pygame.K_s] else 0) - (1 if keys[pygame.K_UP] or keys[pygame.K_w] else 0)

            step = MOVE_SPEED * dt

            if kbd_dx != 0 or kbd_dy != 0:
                target_x, target_y = None, None
                length = math.hypot(kbd_dx, kbd_dy)
                dx, dy = (kbd_dx / length) * step, (kbd_dy / length) * step
                is_moving = True
            elif target_x is not None and target_y is not None:
                dist_x, dist_y = target_x - player_x, target_y - player_y
                dist = math.hypot(dist_x, dist_y)
                if dist > step:
                    dx, dy = (dist_x / dist) * step, (dist_y / dist) * step
                    is_moving = True
                else:
                    player_x, player_y = target_x, target_y
                    target_x, target_y = None, None

            if is_moving:
                player_x += dx
                player_y += dy
                player_x = max(0.0, min(float(SCREEN_WIDTH - frame_w), player_x))
                player_y = max(0.0, min(float(SCREEN_HEIGHT - frame_h), player_y))
                current_direction = get_direction(dx, dy)
                frame_timer += dt
                if frame_timer >= 0.1:
                    frame_timer = 0.0
                    current_frame = (current_frame + 1) % COLS
                    if footstep_sfx and current_frame in (1, 3, 5, 7): footstep_sfx.play()
            else:
                current_frame = 0

            if is_attacking:
                attack_timer += dt
                if attack_timer >= 0.06:
                    attack_timer = 0.0
                    attack_frame += 1
                    if attack_frame >= (len(attack_sprites) if attack_sprites else 3):
                        is_attacking = False
                        attack_frame = 0

    if is_connected and not is_banned:
        my_data = {
            "x": player_x, "y": player_y, "dir": current_direction,
            "frame": current_frame, "is_moving": is_moving, "is_attacking": is_attacking,
            "attack_frame": attack_frame, "hp": player_hp, "delta_time": dt
        }
        if is_bot_mode:
            my_data["message"] = msg if 'msg' in locals() else ""

        try:
            client_socket.sendall((json.dumps(my_data) + "\n").encode('utf-8'))
        except Exception: is_connected = False

    if bg_gif.loaded: bg_gif.update_and_draw(screen)
    else: screen.fill((30, 30, 35))

    if target_x is not None and target_y is not None and not is_dead and not is_banned and not is_bot_mode:
        pygame.draw.circle(screen, (255, 215, 0), (int(target_x + frame_w // 2), int(target_y + frame_h // 2)), 6, 1)

    with network_lock:
        players_to_draw = dict(remote_players) if isinstance(remote_players, dict) else {}

    if my_player_id not in players_to_draw or not isinstance(players_to_draw[my_player_id], dict):
        players_to_draw[my_player_id] = {
            "x": player_x, "y": player_y, "dir": current_direction, "frame": current_frame,
            "is_moving": is_moving, "is_attacking": is_attacking, "attack_frame": attack_frame, "hp": player_hp
        }

    for p_id, p_info in players_to_draw.items():
        if not isinstance(p_info, dict): continue
        p_dir = str(p_info.get("dir", "down"))
        p_frame = int(p_info.get("frame", 0)) % COLS
        px, py = float(p_info.get("x", 0)), float(p_info.get("y", 0))
        php = float(p_info.get("hp", 100))
        p_is_att = p_info.get("is_attacking", False)
        p_att_f = int(p_info.get("attack_frame", 0))

        if p_dir not in sprites: p_dir = "down"
        screen.blit(sprites[p_dir][p_frame], (int(px), int(py)))

        if p_is_att:
            if attack_sprites and p_att_f < len(attack_sprites):
                screen.blit(attack_sprites[p_att_f], (int(px), int(py)))
            else:
                pygame.draw.circle(screen, (255, 120, 0), (int(px + frame_w // 2), int(py + frame_h // 2)), int(frame_w * 0.7), 3)

        draw_hp_bar(screen, int(px + (frame_w // 2) - 25), int(py - 22), php)
        label = font_player.render(f"P{p_id}" + (" (Você)" if str(p_id) == str(my_player_id) else ""), True, (255, 255, 255))
        screen.blit(label, (int(px), int(py) - 10))

    draw_minimap(screen, players_to_draw, my_player_id)

    # ---------------------------------------------------------
    # TELA DE BANIMENTO POR BOT
    # ---------------------------------------------------------
    if is_banned:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((40, 0, 0, 230))
        screen.blit(overlay, (0, 0))

        ban_surf = font_large.render("VOCÊ FOI BANIDO!", True, (255, 50, 50))
        reason_surf = font_hud.render(f"Motivo: {ban_reason}", True, (255, 200, 200))
        closing_surf = font_player.render("Encerrando cliente...", True, (200, 200, 200))

        screen.blit(ban_surf, (SCREEN_WIDTH // 2 - ban_surf.get_width() // 2, SCREEN_HEIGHT // 2 - 40))
        screen.blit(reason_surf, (SCREEN_WIDTH // 2 - reason_surf.get_width() // 2, SCREEN_HEIGHT // 2 + 10))
        screen.blit(closing_surf, (SCREEN_WIDTH // 2 - closing_surf.get_width() // 2, SCREEN_HEIGHT // 2 + 40))

        if ban_time and (time.time() - ban_time >= 5.0):
            running = False

    # ---------------------------------------------------------
    # TELA DE MORTE
    # ---------------------------------------------------------
    elif is_dead:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 10, 15, 200))
        screen.blit(overlay, (0, 0))

        death_surf = font_large.render("E... MORREU", True, (255, 60, 60))
        respawn_surf = font_hud.render("No céu tem pão?", True, (220, 220, 220))
        
        screen.blit(death_surf, (SCREEN_WIDTH // 2 - death_surf.get_width() // 2, SCREEN_HEIGHT // 2 - 40))
        screen.blit(respawn_surf, (SCREEN_WIDTH // 2 - respawn_surf.get_width() // 2, SCREEN_HEIGHT // 2 + 15))

        if death_time and (time.time() - death_time >= 5.0):
            running = False

    pygame.display.flip()

    # Pausa controlada ultra-precisa no modo bot circular para fixar stdev < 0.0006
    if is_bot_mode:
        elapsed = time.time() - t0
        target_sleep = max(0.0005, (0.015 / bot_vel) - elapsed)
        time.sleep(target_sleep)

if is_connected: client_socket.close()
pygame.quit()
sys.exit()
