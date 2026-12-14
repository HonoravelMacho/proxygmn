import time
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from proxygmn.config import load_config
from proxygmn.telemetry import telemetry

def mask_key(api_key: str) -> str:
    if len(api_key) > 8:
        return f"{api_key[:6]}...{api_key[-4:]}"
    return "********"

def make_progress_bar(used: int, limit: int, width: int = 10) -> str:
    if limit <= 0:
        return "[green]" + "░" * width + "[/green] (Sem limite)"
    ratio = min(1.0, max(0.0, used / limit))
    filled = int(round(ratio * width))
    empty = width - filled
    
    color = "green"
    if ratio >= 0.9:
        color = "red"
    elif ratio >= 0.7:
        color = "yellow"
        
    bar = f"[{color}]" + "█" * filled + "[dim]" + "░" * empty + f"[/dim][/{color}]"
    pct = int(ratio * 100)
    return f"{bar} {pct}%"

def generate_dashboard_renderable(key_manager) -> Group:
    config = load_config()
    keys = config.get("keys", [])
    model_limits = config.get("model_limits", {})
    default_limit = model_limits.get("gemini-2.5-flash", {"rpm_limit": 15, "rpd_limit": 1500})
    
    now = time.time()
    
    # 1. Header & Global Metrics
    global_rpm = telemetry.get_global_rpm()
    global_stats = telemetry.data.get("global", {})
    total_reqs = global_stats.get("total_requests", 0)
    total_tokens = global_stats.get("total_tokens", 0)
    fallbacks = key_manager.get_metrics()["fallbacks_count"]

    header_text = (
        f"[bold cyan]🚀 proxygmn v2.0 Dashboard[/bold cyan] | "
        f"[green]● Proxy Ativo na porta {config.get('port', 8787)}[/green]\n"
        f"[dim]Data (PT/Google): {telemetry.data.get('date')} | Fuso: América/Los_Angeles[/dim]"
    )
    
    metrics_table = Table.grid(expand=True)
    metrics_table.add_column(ratio=1)
    metrics_table.add_column(ratio=1)
    metrics_table.add_column(ratio=1)
    metrics_table.add_column(ratio=1)
    
    metrics_table.add_row(
        f"[bold]RPM Global:[/bold] [cyan]{global_rpm}[/cyan]",
        f"[bold]RPD Hoje:[/bold] [cyan]{total_reqs}[/cyan]",
        f"[bold]Tokens Gastos:[/bold] [magenta]{total_tokens:,}[/magenta]",
        f"[bold]Fallbacks (429/503):[/bold] [yellow]{fallbacks}[/yellow]"
    )

    global_panel = Panel(
        Group(header_text, "", metrics_table),
        border_style="cyan",
        title="📊 Métricas Globais da Sessão"
    )

    # 2. Keys Status Table
    keys_table = Table(title="Chaves API & Status de Consumo em Tempo Real", expand=True)
    keys_table.add_column("ID", style="dim", width=8)
    keys_table.add_column("Apelido", style="cyan", width=16)
    keys_table.add_column("Chave", style="magenta", width=14)
    keys_table.add_column("Status", width=18)
    keys_table.add_column("RPM (Atual/Lim)", justify="right", width=14)
    keys_table.add_column("RPD (Hoje/Lim)", justify="right", width=14)
    keys_table.add_column("Progresso RPD", width=22)
    keys_table.add_column("Tokens", justify="right", width=12)

    for k in keys:
        kid = k["id"]
        label = k["label"]
        masked = mask_key(k["api_key"])
        enabled = k.get("enabled", True)
        
        cooldown_expiry = key_manager.cooldowns.get(kid, 0)
        k_stats = telemetry.get_key_stats(kid)
        current_rpm = telemetry.get_current_rpm(kid)
        current_rpd = k_stats.get("rpd", 0)
        k_tokens = k_stats.get("total_tokens", 0)

        rpm_limit = default_limit.get("rpm_limit", 15)
        rpd_limit = default_limit.get("rpd_limit", 1500)

        if not enabled:
            status_str = "[red]DESATIVADA[/red]"
        elif now < cooldown_expiry:
            cd_left = int(cooldown_expiry - now)
            status_str = f"[yellow]COOLDOWN ({cd_left}s)[/yellow]"
        else:
            status_str = "[bold green]ATIVA (PRONTA)[/bold green]"

        prog_bar = make_progress_bar(current_rpd, rpd_limit, width=8)

        keys_table.add_row(
            kid,
            label,
            masked,
            status_str,
            f"{current_rpm}/{rpm_limit}",
            f"{current_rpd}/{rpd_limit}",
            prog_bar,
            f"{k_tokens:,}"
        )

    # 3. Recent Requests Log Table
    recent_reqs = telemetry.get_recent_requests()
    log_table = Table(title="Últimas Requisições Processadas", expand=True, show_lines=False)
    log_table.add_column("Horário", style="dim", width=10)
    log_table.add_column("Chave ID", style="cyan", width=10)
    log_table.add_column("Modelo", style="yellow", width=22)
    log_table.add_column("Status", width=8)
    log_table.add_column("Tokens", justify="right", width=10)
    log_table.add_column("Latência", justify="right", width=10)

    if not recent_reqs:
        log_table.add_row("[dim]Nenhuma requisição registrada ainda nesta sessão...[/dim]", "", "", "", "", "")
    else:
        for req in recent_reqs:
            status_code = req["status"]
            status_style = "[green]200 OK[/green]" if status_code == 200 else f"[red]{status_code}[/red]"
            log_table.add_row(
                req["time"],
                req["kid"],
                req["model"],
                status_style,
                f"{req['tokens']:,}",
                f"{req['latency']}s"
            )

    return Group(
        global_panel,
        "",
        keys_table,
        "",
        log_table
    )
