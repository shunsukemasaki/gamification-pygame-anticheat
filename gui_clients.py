import subprocess
import sys
import time

def main():
    num_clients = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    print(f"\n[GUI] Abrindo {num_clients} janelas do client.py...")

    processes = []

    try:
        for i in range(num_clients):
            # Executa 'python3 client.py' como um processo de janela independente
            p = subprocess.Popen([sys.executable, "client.py"])
            processes.append(p)
            print(f" -> Janela #{i + 1} iniciada (PID: {p.pid})")
            time.sleep(0.3)  # Intervalo para o Pygame/SDL inicializar a janela sem conflitos de contexto

        print(f"\n[GUI BENCHMARK] {len(processes)} clientes gráficos ativos.")
        print(">>> Pressione Ctrl+C neste terminal para ENCERRAR TODAS as janelas. <<<\n")

        # Mantém o processo mestre rodando até ser interrompido
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n[GUI BENCHMARK] Sinal de encerramento recebido! Fechando todas as janelas...")
        for p in processes:
            p.terminate()  # Envia SIGTERM para cada janela do Pygame
        
        for p in processes:
            p.wait()  # Aguarda a liberação dos recursos no sistema
        
        print("[GUI BENCHMARK] Todas as sessões gráficas foram encerradas.")

if __name__ == "__main__":
    main()
