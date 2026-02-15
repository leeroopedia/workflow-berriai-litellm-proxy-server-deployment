# LiteLLM Proxy Server Deployment

> Deploy an OpenAI-compatible AI Gateway with authentication, rate limiting, and multi-provider model management using LiteLLM Proxy.

## Overview

### What is this?

LiteLLM Proxy is a server that sits between your applications and LLM providers (OpenAI, Anthropic, AWS Bedrock, Azure, etc.), exposing a single OpenAI-compatible API. This workflow automates the full deployment lifecycle: configuration, database setup, server startup, API key management, client integration, and monitoring.

### Why use this?

Without a proxy, each application team manages its own provider API keys, tracks spending manually, and builds custom integration code for each provider. LiteLLM Proxy centralizes all of this into one gateway with virtual API keys, per-team budgets, automatic failover between providers, and unified observability.

### When to use this?

Use this workflow when you need to:
- Provide a single API endpoint for multiple LLM providers across your organization
- Manage API keys with budget limits, rate limiting, and model access controls
- Track LLM spending per team, user, or API key
- Route requests across providers with automatic failover and load balancing

**Example use cases:**
- Platform team deploying a centralized AI gateway for multiple product teams
- Startup standardizing LLM access with spend controls and audit logging
- Enterprise migrating from direct OpenAI API access to a managed proxy with governance

---

## Quick Start

### Prerequisites

- Python 3.10+
- At least one LLM provider API key (e.g., `OPENAI_API_KEY`)
- PostgreSQL (recommended for production) or SQLite (for local development)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-berriai-litellm-proxy-server-deployment.git
cd workflow-berriai-litellm-proxy-server-deployment
pip install -r requirements.txt
```

### Basic Usage

```bash
# Set your API key
export OPENAI_API_KEY="sk-your-key"

# Deploy with the basic config
python scripts/deploy.py --config config/examples/basic_config.yaml

# Or use Docker Compose for a full production stack
docker compose -f docker/docker-compose.yaml up -d
```

---

## Project Structure

```
workflow-berriai-litellm-proxy-server-deployment/
├── README.md
├── requirements.txt
├── .env.example                        # Template for environment variables
├── .gitignore
├── config/
│   └── examples/
│       ├── basic_config.yaml           # Minimal single-provider config
│       ├── multi_provider_config.yaml  # Multi-provider with fallbacks
│       └── production_config.yaml      # Full production config with monitoring
├── src/
│   ├── __init__.py
│   ├── config_loader/                  # Step 1: Config parsing & validation
│   │   ├── __init__.py
│   │   ├── loader.py                   # YAML loading with env var resolution
│   │   └── validator.py                # Config structure validation
│   ├── database/                       # Step 2: Database setup
│   │   ├── __init__.py
│   │   └── setup.py                    # Prisma migration & connection checks
│   ├── server/                         # Step 3: Server startup
│   │   ├── __init__.py
│   │   └── startup.py                  # CLI command builder & process management
│   ├── key_management/                 # Step 4: API key lifecycle
│   │   ├── __init__.py
│   │   └── manager.py                  # Key create/list/update/delete client
│   ├── client/                         # Step 5: Client integration
│   │   ├── __init__.py
│   │   └── integration.py             # OpenAI-compatible proxy client
│   └── monitoring/                     # Step 6: Health & metrics
│       ├── __init__.py
│       ├── health.py                   # Liveness & model health checks
│       └── metrics.py                  # Prometheus metrics collection
├── scripts/
│   ├── deploy.py                       # End-to-end deployment entry point
│   ├── manage_keys.py                  # API key management CLI
│   ├── health_check.py                 # Health check & metrics CLI
│   └── test_connection.py              # Client integration test
├── docker/
│   ├── docker-compose.yaml             # Full stack: proxy + PostgreSQL + Prometheus
│   └── prometheus.yaml                 # Prometheus scrape config
└── tests/
    ├── __init__.py
    ├── test_config_loader.py           # Config loading & validation tests
    ├── test_key_management.py          # Key request serialization tests
    └── test_server_startup.py          # CLI command builder tests
```

**Why this structure?** The `src/` modules mirror the six deployment steps in order: config loading, database setup, server startup, key management, client integration, and monitoring. Each step is independently usable and testable. The `scripts/` directory provides CLI entry points that compose these modules together.

---

## Configuration

The proxy is configured via YAML files. Three example configurations are provided:

| Config | Description | Use Case |
|--------|-------------|----------|
| `basic_config.yaml` | Single OpenAI provider | Local development, quick testing |
| `multi_provider_config.yaml` | Multiple providers with fallbacks | Multi-team with redundancy |
| `production_config.yaml` | Full monitoring, caching, alerting | Production deployment |

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `model_list` | List of model deployments with provider params | Required |
| `general_settings.master_key` | Admin key for management endpoints | `sk-1234` |
| `general_settings.database_url` | PostgreSQL connection string | None (SQLite) |
| `router_settings.routing_strategy` | Load balancing algorithm | `simple-shuffle` |
| `router_settings.num_retries` | Max retries on failure | `0` |
| `router_settings.fallbacks` | Fallback model group mappings | `[]` |
| `litellm_settings.success_callback` | Observability integrations | `[]` |
| `litellm_settings.cache` | Enable response caching | `false` |

### Environment Variable References

API keys and secrets in config files use the `os.environ/VAR_NAME` syntax:

```yaml
model_list:
  - model_name: gpt-4o
    litellm_params:
      model: openai/gpt-4o
      api_key: os.environ/OPENAI_API_KEY  # Resolved at startup
```

---

## Detailed Usage

### Step-by-Step Guide

#### 1. Create Your Configuration

Copy and customize an example config:

```bash
cp config/examples/basic_config.yaml config/proxy_config.yaml
# Edit config/proxy_config.yaml with your models and settings
```

#### 2. Set Environment Variables

```bash
cp .env.example .env
# Edit .env with your API keys and database URL
```

#### 3. Deploy the Proxy

**Option A: Script-based deployment**

```bash
python scripts/deploy.py --config config/proxy_config.yaml --port 4000
```

**Option B: Docker Compose**

```bash
docker compose -f docker/docker-compose.yaml up -d
```

**Option C: Direct CLI**

```bash
litellm --config config/proxy_config.yaml --port 4000
```

#### 4. Create API Keys

```bash
# Create a key with budget and model restrictions
python scripts/manage_keys.py create \
  --alias "team-frontend" \
  --models gpt-4o gpt-4o-mini \
  --budget 100.0 \
  --duration 30d

# List all keys
python scripts/manage_keys.py list
```

#### 5. Connect Clients

```python
from openai import OpenAI

client = OpenAI(
    api_key="sk-generated-key",       # Virtual key from step 4
    base_url="http://localhost:4000/v1" # Proxy URL
)

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello!"}]
)
print(response.choices[0].message.content)
```

#### 6. Monitor Health

```bash
# Basic health check
python scripts/health_check.py

# With Prometheus metrics
python scripts/health_check.py --metrics

# JSON output for automation
python scripts/health_check.py --json
```

### Advanced Options

| Flag | Description |
|------|-------------|
| `--dry-run` | Validate config and show startup command without running |
| `--skip-db` | Skip database setup (for SQLite or pre-configured DB) |
| `--gunicorn` | Use Gunicorn process manager for production |
| `--workers N` | Number of worker processes |
| `--debug` | Enable verbose debug logging |

---

## Development

### Running Tests

```bash
pip install pytest pyyaml
pytest tests/ -v
```

### Validating a Config

```bash
python scripts/deploy.py --config your_config.yaml --dry-run
```

---

## Deployment Workflow Diagram

```
Configuration File Creation
         │
         ▼
    Database Setup
         │
         ▼
    Server Startup
         │
         ▼
  API Key Management
         │
         ▼
  Client Integration
         │
         ▼
Monitoring & Operations
```

---

## References

- [LiteLLM Documentation](https://docs.litellm.ai)
- [LiteLLM GitHub Repository](https://github.com/BerriAI/litellm)
- [LiteLLM Proxy Deployment Guide](https://docs.litellm.ai/docs/proxy/deploy)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)

---

## License

MIT
