# proxygmn 🚀

<p align="center">
  <b>Local HTTP Proxy & TUI Key Manager for Google Gemini CLI</b><br>
  <i>100% Local • Zero External Servers • Zero Telemetry • Automatic Rate-Limit Fallback • Live Metrics</i>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue.svg" alt="Python Version">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Telemetry-None-success.svg" alt="Zero Telemetry">
  <img src="https://img.shields.io/badge/PyPI-v0.1.2-orange.svg" alt="PyPI">
</p>

<p align="center">
  <img src="./demo.gif" alt="proxygmn demo" width="800">
</p>

[Português](#português) | [English](#english)

---

## Português

O **proxygmn** é um proxy HTTP local e gerenciador TUI 100% local para o **Google Gemini CLI**, projetado para garantir soberania total dos seus dados e chaves, sem servidores externos intermediários e sem qualquer telemetria.

### ⚡ Instalação Rápida

Instale diretamente do PyPI com um único comando:

```bash
pip install proxygmn
```

---

### 📋 Guia Detalhado do Menu Principal

Ao executar `proxygmn` no seu terminal, você terá acesso a um menu interativo completo. Abaixo está a explicação detalhada de cada uma das **5 opções** disponíveis:

#### [1] 🚀 Iniciar Gemini CLI com Proxy ativo
- **O que faz:** Inicia o servidor proxy local em background na sua máquina (em uma porta disponível, ex: `8787`), configura automaticamente as variáveis de ambiente necessárias (`GOOGLE_GEMINI_BASE_URL`) e abre o **Google Gemini CLI** oficial conectado ao proxy.
- **Vantagem:** Todas as suas chamadas de IA passam a contar com **rotação round-robin** e **fallback automático** (em caso de erro `429 Too Many Requests`, o proxy troca de chave instantaneamente sem que sua requisição falhe).

#### [2] 🔍 Consultar chaves cadastradas e testar status
- **O que faz:** Exibe uma tabela organizada contendo o ID, Apelido, Chave Mascarada, Status (Ativa/Desativada) e Estado de Cooldown de cada chave. Também exibe o **Dashboard de Métricas em Tempo Real** (total de requisições e fallbacks acionados).
- **Recurso interativo:** Pergunta se você deseja testar a conexão de todas as chaves instantaneamente com a API do Google AI Studio (`y/n`).

#### [3] ➕ Adicionar nova API Key (Google AI Studio)
- **O que faz:** Permite cadastrar novas chaves de forma interativa.
- **Fluxo:** Você cola sua API Key, o sistema valida a chave automaticamente com o Google AI Studio e solicita um apelido amigável (ex: `Chave Secundária`). Se você possuir 2 ou mais chaves cadastradas, o proxy sugere otimizar o delay automático para velocidade máxima (`0.0s`).

#### [4] ⚙️ Remover ou ativar/desativar API Key
- **O que faz:** Permite gerenciar o ciclo de vida das suas chaves cadastradas.
- **Ações disponíveis:** Você pode alternar o status de uma chave entre **Ativa** e **Desativada** temporariamente, ou **Remover** permanentemente a chave da sua configuração local.

#### [5] ⏱️ Configurar delay entre requisições (Modo Ritmo Calmo)
- **O que faz:** Permite ajustar o intervalo (em segundos) entre as requisições (padrão: `4.2s`).
- **Quando usar:** Essencial se você utiliza **apenas 1 chave**, pois o Google AI Studio impõe limite rígido de requisições por minuto (RPM) no plano gratuito. O delay inteligente insere uma pausa calculada para evitar erros `429`. Se você tiver 2+ chaves, o recomendado é definir como `0.0s` para máxima velocidade com rotação automática.

---

### 🏛️ Arquitetura

```text
[ Google Gemini CLI ] 
       │ (GOOGLE_GEMINI_BASE_URL)
       ▼
[ proxygmn Local Proxy ] ──(Round-Robin / Fallback / Cooldown)──► [ Google AI Studio API ]
       │
       └─► Gerenciador TUI (~/.config/proxygmn/config.json)
```

---

## English

**proxygmn** is a 100% local HTTP proxy and TUI manager for the **Google Gemini CLI**, built to ensure complete data sovereignty and key privacy, with zero intermediate servers and zero telemetry.

### ⚡ Quick Installation

```bash
pip install proxygmn
```

---

### 📋 Detailed Menu Options Guide

#### [1] 🚀 Start Gemini CLI with Active Proxy
- Starts the local background HTTP proxy server, injects `GOOGLE_GEMINI_BASE_URL`, and launches the official Google Gemini CLI with automatic fallback protection against `429` rate limit errors.

#### [2] 🔍 View Registered Keys & Test Status
- Displays a clean table of all saved keys along with the **Live Metrics Dashboard** (total requests served and fallback count). Optionally tests live connectivity for all keys.

#### [3] ➕ Add New API Key (Google AI Studio)
- Interactively prompts for a new Google AI Studio API key, validates it against official endpoints, and lets you assign a custom label.

#### [4] ⚙️ Remove or Enable/Disable API Key
- Toggle any key's enabled/disabled state or securely remove it from your local storage.

#### [5] ⏱️ Configure Request Delay (Calm Mode)
- Adjust the smart pause interval between requests (default: `4.2s`) to prevent rate limits when using a single API key.

---

## License
MIT
