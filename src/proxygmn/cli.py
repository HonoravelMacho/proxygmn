import sys
import os
import shutil
import subprocess
import threading
import time
import uuid
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.live import Live

from proxygmn.config import load_config, save_config, find_available_port, validate_api_key
from proxygmn.onboarding import run_onboarding
from proxygmn.proxy import run_proxy_server, key_manager
from proxygmn.dashboard import generate_dashboard_renderable

console = Console()

def mask_key(api_key: str) -> str:
    if len(api_key) > 8:
        return f"{api_key[:6]}...{api_key[-4:]}"
    return "********"

def launch_gemini_cli_in_new_terminal(port: int):
    cwd = os.getcwd()
    gemini_path = shutil.which("gemini") or "gemini"
    
    inner_cmd = (
        f'export GOOGLE_GEMINI_BASE_URL="http://127.0.0.1:{port}"; '
        f'export GEMINI_API_BASE_URL="http://127.0.0.1:{port}"; '
        f'export GEMINI_API_KEY="proxygmn-local"; '
        f'echo "🚀 Gemini CLI conectado ao proxygmn na porta {port}"; '
        f'exec {gemini_path}'
    )
    
    terminals = [
        ["gnome-terminal", "--working-directory", cwd, "--", "bash", "-c", inner_cmd],
        ["konsole", "--workdir", cwd, "-e", "bash", "-c", inner_cmd],
        ["xfce4-terminal", "--working-directory", cwd, "-e", f"bash -c '{inner_cmd}'"],
        ["tilix", "--working-directory", cwd, "-e", f"bash -c '{inner_cmd}'"],
        ["alacritty", "--working-directory", cwd, "-e", "bash", "-c", inner_cmd],
        ["kitty", "--directory", cwd, "bash", "-c", inner_cmd],
        ["x-terminal-emulator", "-e", f"cd '{cwd}' && {inner_cmd}"]
    ]
    
    launched = False
    for term_args in terminals:
        if shutil.which(term_args[0]):
            try:
                subprocess.Popen(term_args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                launched = True
                break
            except Exception:
                continue
                
    if not launched:
        # Fallback if no graphical terminal emulator available
        console.print("[yellow]Aviso: Nenhum terminal gráfico encontrado. Abrindo Gemini CLI em segundo plano/processo filho...[/yellow]")
        env = os.environ.copy()
        env["GOOGLE_GEMINI_BASE_URL"] = f"http://127.0.0.1:{port}"
        env["GEMINI_API_BASE_URL"] = f"http://127.0.0.1:{port}"
        env["GEMINI_API_KEY"] = "proxygmn-local"
        try:
            subprocess.Popen([gemini_path], env=env)
        except Exception as e:
            console.print(f"[red]Erro ao iniciar Gemini CLI: {e}[/red]")

def run_two_terminal_session():
    config = load_config()
    keys = [k for k in config.get("keys", []) if k.get("enabled", True)]
    if not keys:
        console.print("[red]Nenhuma API Key ativa encontrada. Cadastre ao menos uma chave.[/red]")
        if not run_onboarding():
            return

    port = find_available_port(int(config.get("port", 8787)))
    stop_event = threading.Event()
    
    # Start proxy in background thread
    proxy_thread = threading.Thread(target=run_proxy_server, args=(port, stop_event), daemon=True)
    proxy_thread.start()
    time.sleep(0.4)

    # Launch Gemini CLI in separate terminal window
    launch_gemini_cli_in_new_terminal(port)

    console.print(f"[bold green]✔ Proxy server rodando em http://127.0.0.1:{port}[/bold green]")
    console.print("[bold cyan]Exibindo Dashboard em tempo real. Pressione Ctrl+C para encerrar o proxy e sair.[/bold cyan]\n")
    time.sleep(1.0)

    try:
        with Live(generate_dashboard_renderable(key_manager), refresh_per_second=2, console=console) as live:
            while not stop_event.is_set():
                live.update(generate_dashboard_renderable(key_manager))
                time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        proxy_thread.join(timeout=2.0)
        metrics = key_manager.get_metrics()
        console.print("\n[bold cyan]📊 Resumo da Sessão do Proxy:[/bold cyan]")
        console.print(f" • Total de requisições encaminhadas: [green]{metrics['total_requests']}[/green]")
        console.print(f" • Fallbacks/rotações por limite (429/503): [yellow]{metrics['fallbacks_count']}[/yellow]")
        console.print("\n[dim]Proxy local encerrado com sucesso.[/dim]")

def view_and_test_keys():
    config = load_config()
    keys = config.get("keys", [])
    if not keys:
        console.print("[yellow]Nenhuma chave cadastrada.[/yellow]")
        return

    table = Table(title="Chaves Cadastradas (proxygmn)")
    table.add_column("ID", style="dim")
    table.add_column("Apelido", style="cyan")
    table.add_column("API Key", style="magenta")
    table.add_column("Status", style="green")
    table.add_column("Cooldown", style="yellow")

    now = time.time()
    for k in keys:
        kid = k["id"]
        label = k["label"]
        masked = mask_key(k["api_key"])
        enabled = "[green]Ativa[/green]" if k.get("enabled", True) else "[red]Desativada[/red]"
        
        cooldown_expiry = key_manager.cooldowns.get(kid, 0)
        if now < cooldown_expiry:
            cd_left = int(cooldown_expiry - now)
            cd_status = f"[red]Cooldown ({cd_left}s)[/red]"
        else:
            cd_status = "[green]Pronta[/green]"

        table.add_row(kid, label, masked, enabled, cd_status)

    console.print(table)

    metrics = key_manager.get_metrics()
    console.print(Panel(
        f"[bold]Total de Requisições na Sessão:[/bold] [cyan]{metrics['total_requests']}[/cyan] | "
        f"[bold]Fallbacks por 429/503:[/bold] [yellow]{metrics['fallbacks_count']}[/yellow]",
        title="📊 Métricas de Consumo e Resiliência",
        border_style="cyan"
    ))

    if Confirm.ask("\nDeseja testar a conexão de todas las chaves agora?"):
        for k in keys:
            console.print(f"Testando [cyan]{k['label']}[/cyan] ({mask_key(k['api_key'])})...", end=" ")
            valid, msg = validate_api_key(k['api_key'])
            if valid:
                console.print(f"[bold green]✔ {msg}[/bold green]")
            else:
                console.print(f"[bold red]✖ {msg}[/bold red]")

def add_new_key():
    console.print("\n[bold cyan]Adicionar Nova API Key (Google AI Studio)[/bold cyan]")
    api_key = Prompt.ask("Cole a API Key").strip()
    if not api_key:
        console.print("[red]Chave vazia.[/red]")
        return

    console.print("[dim]Validando chave...[/dim]")
    valid, msg = validate_api_key(api_key)
    if not valid:
        console.print(f"[bold red]✖ {msg}[/bold red]")
        if not Confirm.ask("Deseja salvar mesmo assim?"):
            return

    label = Prompt.ask("Apelido para a chave", default="Chave Adicional").strip()
    config = load_config()
    new_key = {
        "id": str(uuid.uuid4())[:8],
        "label": label or "Chave Adicional",
        "api_key": api_key,
        "provider": "google_ai_studio",
        "enabled": True
    }
    config["keys"].append(new_key)
    
    if len(config["keys"]) >= 2 and config["delay_seconds"] > 0:
        if Confirm.ask("Você tem 2 ou mais chaves. Deseja zerar o delay automático para velocidade máxima (rotação e fallback ativos)?", default=True):
            config["delay_seconds"] = 0.0

    save_config(config)
    console.print("[bold green]✔ Chave adicionada com sucesso![/bold green]")

def manage_keys_toggle_remove():
    config = load_config()
    keys = config.get("keys", [])
    if not keys:
        console.print("[yellow]Nenhuma chave cadastrada.[/yellow]")
        return

    table = Table(title="Gerenciar Chaves")
    table.add_column("#", style="cyan")
    table.add_column("ID", style="dim")
    table.add_column("Apelido")
    table.add_column("Status")

    for idx, k in enumerate(keys, 1):
        status = "Ativa" if k.get("enabled", True) else "Desativada"
        table.add_row(str(idx), k["id"], k["label"], status)

    console.print(table)
    choice = Prompt.ask("Escolha o número da chave para gerenciar (ou 0 para voltar)", default="0")
    if not choice.isdigit() or int(choice) == 0:
        return

    idx = int(choice) - 1
    if 0 <= idx < len(keys):
        target = keys[idx]
        action = Prompt.ask(
            f"O que deseja fazer com [cyan]{target['label']}[/cyan]?",
            choices=["alternar", "remover", "cancelar"],
            default="alternar"
        )
        if action == "alternar":
            target["enabled"] = not target.get("enabled", True)
            save_config(config)
            console.print("[green]Status alterado com sucesso![/green]")
        elif action == "remover":
            if Confirm.ask(f"Tem certeza que deseja remover '{target['label']}'?"):
                config["keys"].pop(idx)
                save_config(config)
                console.print("[green]Chave removida![/green]")

def configure_delay():
    config = load_config()
    current_delay = config.get("delay_seconds", 4.2)
    
    console.print(Panel(
        f"[bold]Modo 1 Conta / Ritmo Calmo (Delay Atual: {current_delay}s)[/bold]\n\n"
        "Quando você utiliza apenas uma chave, o Google AI Studio impõe limite rígido de requisições por minuto (RPM).\n"
        "Aumentar o delay insere uma pausa inteligente entre as chamadas para evitar erros HTTP 429,\n"
        "respeitando o teto da sua conta ao custo de maior tempo de execução.\n"
        "Se você possui 2+ chaves, o ideal é 0.0s (rotação e fallback cuidam do limite).",
        title="⚙️ Configuração de Delay",
        border_style="yellow"
    ))
    
    new_delay_str = Prompt.ask("Digite o novo delay em segundos (ex: 4.2 ou 0.0)", default=str(current_delay))
    try:
        new_delay = float(new_delay_str)
        if new_delay < 0:
            raise ValueError()
        config["delay_seconds"] = new_delay
        save_config(config)
        console.print(f"[bold green]✔ Delay atualizado para {new_delay}s com sucesso![/bold green]")
    except ValueError:
        console.print("[red]Valor inválido. Insira um número decimal positivo.[/red]")

def main():
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        run_two_terminal_session()
        return

    config = load_config()
    if not config.get("keys"):
        if not run_onboarding():
            console.print("[red]Nenhuma chave configurada. Encerrando.[/red]")
            return

    while True:
        console.clear()
        title_panel = Panel(
            "[bold cyan]proxygmn[/bold cyan] v2.0 — Proxy Local & Observabilidade para Google Gemini CLI\n"
            "[dim]Dois Terminais (Dashboard + CLI) • Telemetria em Tempo Real • Quota PST • Fallback Inteligente[/dim]",
            border_style="cyan"
        )
        console.print(title_panel)

        console.print("\n[bold]Menu Principal:[/bold]")
        console.print(" [1] [green]Iniciar Arquitetura de Dois Terminais (Dashboard no Proxy + Nova Janela Gemini CLI)[/green]")
        console.print(" [2] [cyan]Consultar chaves cadastradas e testar status[/cyan]")
        console.print(" [3] [yellow]Adicionar nova API Key (Google AI Studio)[/yellow]")
        console.print(" [4] [magenta]Remover ou ativar/desativar API Key[/magenta]")
        console.print(" [5] [blue]Configurar delay entre requisições (Modo Ritmo Calmo)[/blue]")
        console.print(" [0] [red]Sair[/red]\n")

        choice = Prompt.ask("Escolha uma opção", choices=["0", "1", "2", "3", "4", "5"], default="1")

        if choice == "0":
            console.print("[cyan]Até logo![/cyan]")
            break
        elif choice == "1":
            run_two_terminal_session()
            Prompt.ask("\nPressione Enter para voltar ao menu...")
        elif choice == "2":
            view_and_test_keys()
            Prompt.ask("\nPressione Enter para voltar ao menu...")
        elif choice == "3":
            add_new_key()
            Prompt.ask("\nPressione Enter para voltar ao menu...")
        elif choice == "4":
            manage_keys_toggle_remove()
            Prompt.ask("\nPressione Enter para voltar ao menu...")
        elif choice == "5":
            configure_delay()
            Prompt.ask("\nPressione Enter para voltar ao menu...")

if __name__ == "__main__":
    main()
