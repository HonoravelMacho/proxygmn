# proxygmn 🚀

<p align="center">
  <b>Local HTTP Proxy & Live Telemetry Dashboard for Google Gemini CLI</b><br>
  <i>100% Local • Two-Terminal Architecture • Real-Time Telemetry & Token Accounting • PST Quota Reset • Smart Fallback</i>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue.svg" alt="Python Version">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Telemetry-100%25%20Local-success.svg" alt="Local Telemetry">
  <img src="https://img.shields.io/badge/PyPI-v0.2.0-orange.svg" alt="PyPI">
</p>

<p align="center">
  <img src="./demo.gif" alt="proxygmn demo" width="800">
</p>

[Português](#português) | [English](#english)

---

## Português

O **proxygmn** é um proxy HTTP local e painel de observabilidade em tempo real para o **Google Gemini CLI**, projetado para garantir soberania total dos seus dados e chaves, com zero servidores externos intermediários, telemetria 100% local, arquitetura de dois terminais e contagem precisa de tokens e cotas.

### ⚡ Instalação Rápida

Instale ou atualize diretamente com um único comando:

```bash
pip install --upgrade proxygmn
```

---

### ✨ O que há de novo no v2.0
1. **Arquitetura de Dois Terminais:** O terminal atual fica dedicado ao **Dashboard ao Vivo do Proxy** (exibindo RPM, RPD, tokens e logs recentes sem poluir a tela), enquanto uma nova janela de terminal abre automaticamente em `os.getcwd()` rodando o **Gemini CLI** conectado ao proxy local.
2. **Telemetria Avançada & Contagem de Tokens:** Extração automática de `usageMetadata` (`promptTokenCount`, `candidatesTokenCount`, `totalTokenCount`) tanto de respostas JSON quanto de streams SSE (`data: {...}`), acumulando estatísticas por chave e barras de progresso visuais (`[████░░░░░░]`).
3. **Reset Diário no Fuso do Google (PST):** Os contadores diários (RPD e tokens) são zerados automaticamente à meia-noite no fuso horário do Google AI Studio (`America/Los_Angeles`).
4. **Limites por Modelo & Fallback Inteligente:** Definição de limites customizáveis de RPM, RPD e TPM por modelo (`gemini-2.5-flash-lite`, `gemini-2.5-flash`, `gemini-3.0-flash`). Erros `429` ou `503` acionam cooldown automático e fallback imediato para a próxima chave saudável.

---

### 📋 Guia Detalhado do Menu Principal

Ao executar `proxygmn` no seu terminal, você terá acesso a um menu interativo completo:

#### [1] 🚀 Iniciar Arquitetura de Dois Terminais (Dashboard no Proxy + Nova Janela Gemini CLI)
- **O que faz:** Inicia o servidor proxy local em background, abre uma nova janela de terminal exatamente na pasta atual executando o Gemini CLI, e exibe o **Dashboard ao Vivo** no terminal atual com métricas em tempo real.

#### [2] 🔍 Consultar chaves cadastradas e testar status
- **O que faz:** Exibe uma tabela organizada contendo ID, Apelido, Chave Mascarada, Status e Cooldown, acompanhada do resumo de consumo da sessão.

#### [3] ➕ Adicionar nova API Key (Google AI Studio)
- **O que faz:** Cadastra novas chaves validando-as diretamente com a API do Google AI Studio.

#### [4] ⚙️ Remover ou ativar/desativar API Key
- **O que faz:** Permite alternar o status entre Ativa/Desativada ou remover permanentemente chaves.

#### [5] ⏱️ Configurar delay entre requisições (Modo Ritmo Calmo)
- **O que faz:** Ajusta o intervalo de pausa entre requisições (padrão: `4.2s`) para contas com apenas uma chave.

---

### 🏛️ Arquitetura

```text
[ Terminal 1: Proxy Dashboard ] ◄──────(Live Telemetry & Metrics)
       │
       ▼ (HTTP Proxy on localhost:8787)
[ Terminal 2: Gemini CLI Window ] ────(Round-Robin / Fallback / SSE Tokens)────► [ Google AI Studio API ]
```

---

## English

**proxygmn** is a 100% local HTTP proxy and real-time telemetry dashboard for the **Google Gemini CLI**, ensuring complete data sovereignty, key privacy, two-terminal isolation, precise token accounting, and smart fallback.

### ⚡ Quick Installation

```bash
pip install --upgrade proxygmn
```

---

### ✨ What's New in v2.0
1. **Two-Terminal Architecture:** Current terminal hosts the live proxy telemetry dashboard while a new terminal window automatically opens at `os.getcwd()` running the Gemini CLI.
2. **Real-Time Token Accounting:** Automatically extracts `usageMetadata` from both standard JSON responses and SSE streams (`data: {...}`), tracking input/output tokens per key with visual progress bars (`[████░░░░░░]`).
3. **Google API Quota Reset (PST):** Automatically resets daily counters at midnight PT (`America/Los_Angeles`).
4. **Model Limits & Smart Fallback:** Configurable limits per model (`gemini-2.5-flash-lite`, `gemini-2.5-flash`, `gemini-3.0-flash`) with instant rotation on HTTP 429/503.

---

## License
MIT
