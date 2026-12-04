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

### 🎯 Como Usar (Simples em 3 Passos)

Usar o **proxygmn** é extremamente simples e não exige nenhuma configuração complexa:

1. **Abra o Gerenciador:**
   ```bash
   proxygmn
   ```
   *(Na primeira execução, o assistente interativo pedirá sua API Key do Google AI Studio. Você pode cadastrar quantas chaves quiser para habilitar o balanceamento e fallback automático).*

2. **Gerencie e Teste suas Chaves:**
   No menu interativo, você pode testar a conexão das chaves cadastradas, adicionar novas chaves ou configurar o ritmo de requisições.

3. **Inicie com o Gemini CLI:**
   Escolha a opção **[1] Iniciar Gemini CLI com Proxy ativo**. O `proxygmn` sobe o servidor proxy local em background, injeta automaticamente as variáveis de ambiente necessárias (`GOOGLE_GEMINI_BASE_URL`) e abre o seu Gemini CLI com proteção total contra erros de Rate Limit (`HTTP 429`).

---

### 💡 Por que o proxygmn é Indispensável?
- **Rotação Round-Robin & Fallback Automático:** Se você possui 2 ou mais chaves, o proxy alterna entre elas. Se uma chave atingir o limite de requisições por minuto (`429`), ela entra em cooldown temporário e a requisição é redirecionada instantaneamente para outra chave ativa sem falhar.
- **Modo Ritmo Calmo:** Para quem usa apenas 1 chave, o proxy insere um delay inteligente configurável entre as chamadas para respeitar o teto do seu plano gratuito.
- **Dashboard de Métricas:** Acompanhe o consumo e a resiliência em tempo real.

---

## English

**proxygmn** is a 100% local HTTP proxy and TUI manager for the **Google Gemini CLI**, built to ensure complete data sovereignty and key privacy, with zero intermediate servers and zero telemetry.

### ⚡ Quick Installation

Install directly from PyPI with a single command:

```bash
pip install proxygmn
```

---

### 🎯 How to Use (Simple 3-Step Guide)

1. **Launch the TUI Manager:**
   ```bash
   proxygmn
   ```
   *(During first-run onboarding, enter your Google AI Studio API key. You can add multiple keys to enable automatic fallback).*

2. **Manage & Test Keys:**
   Use the interactive menu to test key status, add new API keys, or adjust delays.

3. **Run with Gemini CLI:**
   Select option **[1] Start Gemini CLI with Active Proxy**. The local proxy starts in the background, injects environment variables, and launches the Gemini CLI with 100% protection against `429 Rate Limit` errors.

---

## License
MIT
