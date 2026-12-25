import socket
import threading
import json
import time
import sys
import statistics
import math
import multiprocessing as mp
import ctypes

HOST = "0.0.0.0"
PORT = 5555
MAX_PLAYERS = 10

class PlayerStruct(ctypes.Structure):
    _fields_ = [
        ("active", ctypes.c_int),
        ("id", ctypes.c_int),
        ("x", ctypes.c_double),
        ("y", ctypes.c_double),
        ("hp", ctypes.c_double),
        ("dir", ctypes.c_char * 10),
        ("frame", ctypes.c_int),
        ("is_moving", ctypes.c_int),
        ("is_attacking", ctypes.c_int),
        ("attack_frame", ctypes.c_int)
    ]

shared_players = mp.Array(PlayerStruct, MAX_PLAYERS)
for i in range(MAX_PLAYERS):
    shared_players[i].active = 0

active_connections = {}
conn_lock = threading.Lock()

def ban_player(player_id, reason="Uso de automação / bot detectado"):
    with conn_lock:
        conn = active_connections.get(player_id)
        if conn:
            try:
                ban_payload = {
                    "type": "ban",
                    "reason": reason
                }
                conn.sendall((json.dumps(ban_payload) + "\n").encode('utf-8'))
                print(f"[SERVIDOR] Comando de Banimento enviado para o Player #{player_id}")
                sys.stdout.flush()
            except Exception as e:
                print(f"[SERVIDOR ERRO] Falha ao enviar ban para #{player_id}: {e}")
                sys.stdout.flush()

def handle_client(conn, addr, player_id):
    client_ip, client_port = addr
    
    print(json.dumps({
        "source": "tuxguard_audit",
        "event": "client_connect",
        "timestamp": time.time(),
        "player_id": player_id,
        "ip": client_ip,
        "port": client_port
    }))
    sys.stdout.flush()
    
    conn.sendall((json.dumps({"id": str(player_id)}) + "\n").encode('utf-8'))
    
    with conn_lock:
        active_connections[player_id] = conn

    slot = player_id % MAX_PLAYERS

    with shared_players.get_lock():
        p = shared_players[slot]
        p.active = 1
        p.id = player_id
        p.x, p.y, p.hp = 300.0, 300.0, 100.0
        p.dir = b"right"

    last_action_time = time.time()
    last_hit_time = 0.0
    player_deltas = []

    try:
        buffer = ""
        while True:
            data = conn.recv(2048).decode('utf-8')
            if not data:
                break
            buffer += data
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                if not line.strip():
                    continue
                
                req = json.loads(line)

                with shared_players.get_lock():
                    p = shared_players[slot]
                    p.x = req.get("x", p.x)
                    p.y = req.get("y", p.y)
                    p.dir = req.get("dir", "right").encode('utf-8')
                    p.frame = req.get("frame", 0)
                    p.is_moving = int(req.get("is_moving", False))
                    p.is_attacking = int(req.get("is_attacking", False))
                    p.attack_frame = req.get("attack_frame", 0)

                    # --- LÓGICA DE COMBATE / DANO AUTORITATIVA PELO SERVIDOR ---
                    if p.is_attacking and (time.time() - last_hit_time > 0.4):
                        # Verifica se atingiu algum outro jogador próximo
                        for i in range(MAX_PLAYERS):
                            if i == slot: continue
                            other = shared_players[i]
                            if other.active:
                                dist = math.hypot(p.x - other.x, p.y - other.y)
                                if dist < 55.0:  # Raio de alcance do ataque
                                    other.hp = max(0.0, other.hp - 10.0) # Aplica 10 de dano
                                    last_hit_time = time.time()
                                    print(f"[COMBATE] Player #{p.id} atingiu Player #{other.id}! HP restante: {other.hp}")
                                    sys.stdout.flush()

                    # Perfilamento e Detecção Automática de Bot (TuxGuard)
                    if p.is_attacking or p.is_moving:
                        current_time = time.time()
                        input_delta = current_time - last_action_time
                        last_action_time = current_time

                        if input_delta > 0.002:
                            player_deltas.append(input_delta)
                            if len(player_deltas) > 200:
                                player_deltas.pop(0)

                            if len(player_deltas) >= 200:
                                stdev = statistics.stdev(player_deltas)
                                if stdev < 0.0011:  # Limiar calibrado para evitar falsos positivos em humanos
                                    print(f"[TUXGUARD] Bot detectado no Player #{player_id}! Stdev: {stdev*1000:.3f}ms")
                                    sys.stdout.flush()
                                    ban_player(player_id, f"Automação mecânica detectada (Stdev: {stdev*1000:.3f}ms)")
                                    raise ConnectionAbortedError("Bot banido.")

                            print(json.dumps({
                                "source": "tuxguard_profiler",
                                "event": "player_input",
                                "timestamp": current_time,
                                "player_id": player_id,
                                "ip": client_ip,
                                "is_moving": bool(p.is_moving),
                                "is_attacking": bool(p.is_attacking),
                                "input_interval_delta": input_delta
                            }))
                            sys.stdout.flush()

                    # Compila o estado global do mundo incluindo o HP atualizado
                    world_state = {}
                    for i in range(MAX_PLAYERS):
                        pl = shared_players[i]
                        if pl.active:
                            world_state[str(pl.id)] = {
                                "x": pl.x, "y": pl.y, "hp": pl.hp,
                                "dir": pl.dir.decode('utf-8', errors='ignore'),
                                "frame": pl.frame, "is_moving": bool(pl.is_moving),
                                "is_attacking": bool(pl.is_attacking),
                                "attack_frame": pl.attack_frame
                            }

                conn.sendall((json.dumps(world_state) + "\n").encode('utf-8'))

    except Exception:
        pass
    finally:
        with shared_players.get_lock():
            shared_players[slot].active = 0
            
        with conn_lock:
            if player_id in active_connections:
                del active_connections[player_id]
            
        print(json.dumps({
            "source": "tuxguard_audit",
            "event": "client_disconnect",
            "timestamp": time.time(),
            "player_id": player_id,
            "ip": client_ip
        }))
        sys.stdout.flush()
        conn.close()

def run_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(MAX_PLAYERS)
    print(f"[SERVIDOR] Rodando em {HOST}:{PORT} (Combate & Auto-Ban Ativos)", flush=True)

    next_id = 1
    try:
        while True:
            conn, addr = server.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr, next_id), daemon=True)
            t.start()
            next_id += 1
    except KeyboardInterrupt:
        print("\n[SERVIDOR] Encerrando...")
    finally:
        server.close()

if __name__ == "__main__":
    run_server()
