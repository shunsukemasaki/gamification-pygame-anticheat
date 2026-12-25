import subprocess
import sys
import time

def main():
    num_bots = 3
    vel = 1.0

    # Parser de argumentos robusto para aceitar '-5' e '-vel 4'
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        arg = args[i]
        if arg.startswith('-') and arg[1:].isdigit():
            num_bots = int(arg[1:])
        elif arg == '-vel' and i + 1 < len(args):
            vel = float(args[i+1])
            i += 1
        elif arg.startswith('-n') and i + 1 < len(args):
            num_bots = int(args[i+1])
            i += 1
        i += 1

    print(f"\n[BOTS LAUNCHER] Iniciando {num_bots} instâncias de client/bot (Velocidade: {vel}x)...")
    processes = []

    try:
        for i in range(num_bots):
            # Invoca o client.py como um processo independente do S.O. (exatamente como o gui_clients.py faz)
            # Passamos parâmetros opcionais para o client se comportar como bot circular
            p = subprocess.Popen([sys.executable, "client.py", "--bot-circular", str(vel)])
            processes.append(p)
            print(f" -> Client-Bot Processo #{i + 1} iniciado (PID: {p.pid})")
            time.sleep(0.1)  # Intervalo de segurança para o S.O. alocar recursos sem pico de RAM

        print(f"\n[BOTS LAUNCHER] {len(processes)} instâncias ativas controladas.")
        print(">>> Pressione Ctrl+C neste terminal para ENCERRAR TODAS as instâncias de uma vez. <<<\n")

        # Mantém o launcher vivo monitorando os processos
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n[BOTS LAUNCHER] Sinal de encerramento recebido! Fechando todos os clientes...")
        for p in processes:
            p.terminate()  # Envia SIGTERM limpo para cada processo
        
        for p in processes:
            p.wait()  # Aguarda a liberação total dos recursos no S.O.
        
        print("[BOTS LAUNCHER] Todos os processos foram encerrados com segurança.")

if __name__ == "__main__":
    main()
