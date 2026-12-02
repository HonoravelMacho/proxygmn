# proxygmn

[Português](#português) | [English](#english)

---

## Português

O **proxygmn** é um proxy HTTP local e gerenciador TUI 100% local para o **Google Gemini CLI**, projetado para garantir soberania total dos seus dados e chaves, sem servidores externos intermediários e sem qualquer telemetria.

### Filosofia 100% Local
- **Zero Servidores Externos:** Todo o tráfego HTTP é redirecionado diretamente do seu terminal para a API oficial do Google AI Studio (`generativelanguage.googleapis.com`).
- **Zero Telemetria:** Nenhuma informação sobre uso, prompts ou chaves sai da sua máquina.
- **Soberania de Dados:** Suas chaves ficam armazenadas estritamente em `~/.config/proxygmn/config.json` com permissão restrita `0600`.

### O Dilema do Rate Limit e a Troca Honesta
Contas gratuitas do Google AI Studio possuem limites rígidos de requisições por minuto (RPM) — tipicamente 15 RPM. 
- **Com 1 chave:** Para evitar erros `429 (Too Many Requests)`, o `proxygmn` insere um **delay automático inteligente** entre as chamadas (padrão de 4.2 segundos), garantindo estabilidade ao custo de velocidade.
- **Com 2+ chaves:** O `proxygmn` faz **rotação round-robin** entre as chaves e **fallback automático** (em caso de 429 ou 503, troca de chave instantaneamente sem falhar a requisição), permitindo velocidade máxima sem pausas.

---

## English

**proxygmn** is a 100% local HTTP proxy and TUI manager for the **Google Gemini CLI**, built to ensure complete data sovereignty and key privacy, with zero intermediate servers and zero telemetry.

### 100% Local Philosophy
- **Zero External Servers:** All HTTP traffic is routed directly from your terminal to the official Google AI Studio API (`generativelanguage.googleapis.com`).
- **Zero Telemetry:** No usage data, prompts, or keys ever leave your machine.
- **Data Sovereignty:** Your keys are stored securely in `~/.config/proxygmn/config.json` with strict `0600` permissions.

### Rate Limit Dilemma & Honest Trade-Off
Free tier Google AI Studio accounts have strict Requests Per Minute (RPM) limits — typically 15 RPM.
- **With 1 key:** To prevent `429 (Too Many Requests)` errors, `proxygmn` enforces an **intelligent automatic delay** between calls (default 4.2s), ensuring stability at the expense of speed.
- **With 2+ keys:** `proxygmn` performs **round-robin rotation** and **automatic fallback** (instantly switching keys on 429 or 503 without failing the request), enabling maximum speed without pauses.
