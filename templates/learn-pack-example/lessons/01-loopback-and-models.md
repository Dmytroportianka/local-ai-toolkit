---
title: Loopback Isolation & Model Sizing
---

# Loopback Isolation & Model Sizing

Running AI tools locally gives you privacy, zero per-token cost, and offline reliability—but only if your local services stay bound to the loopback interface and fit your hardware budget.

## 1. Loopback-Only Networking

A local inference server or study webapp should bind strictly to **`127.0.0.1`** (IPv4 loopback) or **`::1`** (IPv6 loopback), never `0.0.0.0`.

- Binding to `0.0.0.0` exposes your local API and notes to other devices on the same LAN or Wi-Fi network.
- Client code should reject non-loopback URLs, disable HTTP redirects, and bypass system HTTP proxies by default so local requests never leak off-machine.

## 2. Matching Model Size to Hardware

Quantized GGUF weights (such as `Q4_K_M`) trade tiny quality differences for large memory and speed gains:

- **Small classifiers / decision models (~0.4B–1B, Q8_0)**: Fast single-pass routing and tagging in tens of milliseconds on CPU.
- **Compact text models (4B–8B, Q4_K_M)**: Practical on 8–16 GB RAM laptops for Q&A, shell commands, and concise explanations.
- **KV cache quantization (`q8_0`)**: Reduces memory footprint at long context lengths (e.g., 32K tokens) while preserving recall.

## 3. Privacy Boundary for Optional Remote Providers

Even when a tool supports optional remote AI providers:
1. Default to `none` or `local`.
2. Require explicit opt-in (`allow_remote: true` or per-action confirmation) before any text leaves the machine.
3. Send **only the minimal scope** (current lesson excerpt, question, answer, rubric)—never the entire vault.

See [sources.md](../sources.md) for reference links and [project/README.md](../project/README.md) for the hands-on mini-project.
