# Ethereum Anomaly Intelligence Pipeline — ML & Inference (Fases 3 a 7)

Este repositório consolida as **Fases 3 a 7** do estudo de caso **Ethereum Anomaly Intelligence Pipeline**, focado em engenharia de dados, detecção não supervisionada de anomalias com **Isolation Forest** e inferência via API.

> **Aviso de Escopo:** Este projeto utiliza exclusivamente **dados históricos públicos / sintéticos em modo somente leitura**. Não executa transações reais, flash loans, operações com carteira ou movimentação financeira em mainnet.

## Evolução do Estudo de Caso (7 Fases)

1. **Fase 1 (`arbitragem-kafka-ia`)**: Protótipo inicial em Python, Kafka e Solidity (contratos de estudo).
2. **Fase 2 (`sniper-bot-ecosystem`)**: Coletor em Go, Kafka e persistência em TimescaleDB/PostgreSQL.
3. **Fase 3 (`Projeto_Final_ML`)**: Pipeline simplificado `Go → JSONL → Python` para análise offline reproduzível.
4. **Fase 4**: Engenharia de features normalizadas (`value`, `gas_limit`, `priority_fee`, `input_data_size`).
5. **Fase 5**: Detecção não supervisionada com `StandardScaler + IsolationForest`.
6. **Fase 6**: API REST Flask (`/health`, `/predict`) compartilhando o mesmo schema de treinamento (`ml/schema.py`).
7. **Fase 7 (`alfredo-ml-lab`)**: Dashboard demonstrativo interativo (*Blockchain Night Terminal*) em Streamlit.

## Correção de Compatibilidade de Schema (Treinamento ↔ API)

Anteriormente havia divergência entre o notebook (`value`, `gasLimit`, `priority_fee`, `input_data_size`) e a API (`value`, `gas_limit`, `input_data_size`).  
Agora ambos consomem o mesmo contrato em `ml/schema.py`:

- Features unificadas: `["value", "gas_limit", "priority_fee", "input_data_size"]`
- Aceita `gas_limit` e o alias `gasLimit`;
- Calcula `priority_fee` (em Gwei) a partir de `gasPrice - baseFeePerGas` quando não informado explicitamente;
- Validado por testes automatizados em `tests/test_schema_and_api.py`.

## Como Executar e Testar

```bash
pip install -r requirements.txt

# Treinar modelo a partir da amostra pública de demonstração (data/demo_transactions.jsonl)
python -m ml.train

# Executar testes de compatibilidade de schema e API
pytest -v

# Subir API de inferência local
python -m ml.api_server
```
