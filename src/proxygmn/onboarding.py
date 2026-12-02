import uuid
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from proxygmn.config import load_config, save_config, validate_api_key

console = Console()

def run_onboarding() -> bool:
    """Runs the first-time setup onboarding. Returns True if a key was added."""
    console.clear()
    
    welcome_text = (
        "[bold cyan]Bem-vindo ao proxygmn![/bold cyan]\n\n"
        "O proxygmn roda [green]100% localmente[/green] no seu computador.\n"
        "• Zero servidores externos intermediários.\n"
        "• Zero telemetria ou coleta de dados.\n"
        "• Soberania total das suas chaves em [yellow]~/.config/proxygmn/config.json[/yellow]."
    )
    
    console.print(Panel(welcome_text, title="🚀 Onboarding - Configuração Inicial", border_style="cyan"))
    console.print("\nPara começar, precisamos cadastrar sua primeira API Key do Google AI Studio.\n")
    
    while True:
        api_key = Prompt.ask("[bold yellow]Cole sua API Key do Google AI Studio[/bold yellow]").strip()
        if not api_key:
            console.print("[red]A chave não pode estar vazia.[/red]")
            continue
            
        console.print("[dim]Validando chave junto à API do Google...[/dim]")
        valid, msg = validate_api_key(api_key)
        
        if valid:
            console.print(f"[bold green]✔ {msg}[/bold green]\n")
            
            label = Prompt.ask("[cyan]Apelido para esta chave[/cyan]", default="Chave Principal").strip()
            
            config = load_config()
            new_key = {
                "id": str(uuid.uuid4())[:8],
                "label": label or "Chave Principal",
                "api_key": api_key,
                "provider": "google_ai_studio",
                "enabled": True
            }
            
            config["keys"].append(new_key)
            # If 1 key, default delay is 4.2; if 2+, 0.0
            if len(config["keys"]) == 1:
                config["delay_seconds"] = 4.2
            else:
                config["delay_seconds"] = 0.0
                
            save_config(config)
            console.print(f"[bold green]✔ Chave salva com sucesso![/bold green]")
            return True
        else:
            console.print(f"[bold red]✖ {msg}[/bold red]")
            retry = Prompt.ask("Deseja tentar novamente?", choices=["s", "n"], default="s")
            if retry == "n":
                return False
