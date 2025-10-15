# Migration Guide: Old Structure → Clean Architecture

This guide shows how to migrate from the existing `oracle/` structure to the new clean `src/gpu_oracle/` architecture.

## 📋 Overview

**Old Structure** (oracle/):
- Mixed concerns (pollers, aggregators, providers all mixed)
- Nested `oracle/oracle/` confusion
- Separate folders for each GPU (A100_80GB/, A100_40GB/)
- Hardcoded configurations

**New Structure** (src/gpu_oracle/):
- Clean separation of concerns
- Domain-driven design
- Configuration-based multi-GPU support
- Modern Python tooling (Poetry, Pydantic)

---

## 🗺️ Module Mapping

| Old Location | New Location | Notes |
|--------------|--------------|-------|
| `oracle/providers/base.py` | `src/gpu_oracle/providers/base.py` | Refactor to use domain models |
| `oracle/providers/aws.py` | `src/gpu_oracle/providers/aws.py` | Same location, cleaner imports |
| `oracle/workers/generic_poller.py` | `src/gpu_oracle/providers/factory.py` | Extract factory pattern |
| `oracle/oracle/core_aggregator.py` | `src/gpu_oracle/aggregators/exp5.py` | Split by algorithm |
| `oracle/a100_exp1/aggregator.py` | `src/gpu_oracle/aggregators/exp1.py` | Unified location |
| `oracle/a100_exp1/config.py` | `src/gpu_oracle/aggregators/config.py` | All configs together |
| `oracle/publishers/oracle_pusher.py` | `src/gpu_oracle/publishers/hyperliquid.py` | Rename for clarity |
| `oracle/common/redis_client.py` | `src/gpu_oracle/db/redis.py` | Rename to db layer |
| `oracle/common/arctic_client.py` | `src/gpu_oracle/db/arctic.py` | Rename to db layer |
| `oracle/oracle/historical_api.py` | `src/gpu_oracle/api/routes/historical.py` | Split into routes |

---

## 🔄 Step-by-Step Migration

### Phase 1: Core Infrastructure (Week 1)

#### Step 1.1: Copy Base Provider

```bash
# Copy and refactor base provider
cp oracle/providers/base.py src/gpu_oracle/providers/base.py
```

Then refactor to use new imports:

```python
# OLD
from oracle.common.redis_client import RedisClient
from oracle.common.arctic_client import ArcticClient

# NEW
from gpu_oracle.db.redis import RedisClient
from gpu_oracle.db.arctic import ArcticClient
from gpu_oracle.domain.price import Price
from gpu_oracle.core.logging import get_logger
```

#### Step 1.2: Extract Provider Factory

Create `src/gpu_oracle/providers/factory.py`:

```python
from gpu_oracle.providers.base import BaseProvider
from gpu_oracle.domain.provider import ProviderSpec
import importlib

class ProviderFactory:
    def create(self, spec: ProviderSpec) -> BaseProvider:
        module = importlib.import_module(spec.module)
        klass = getattr(module, spec.class_name)
        return klass(**spec.init_kwargs)
```

Extract from `oracle/workers/generic_poller.py` lines 73-79.

#### Step 1.3: Create Provider Registry

Create `src/gpu_oracle/providers/registry.py`:

```python
from gpu_oracle.domain.provider import ProviderSpec

# H100 Providers
H100_PROVIDERS = {
    "aws": ProviderSpec(
        name="aws",
        module="gpu_oracle.providers.aws",
        class_name="AWSProvider",
        gpu_type="H100",
        default_interval=60.0
    ),
    "prime": ProviderSpec(...),
    # ... all 11 providers
}

# A100_80GB Providers
A100_80GB_PROVIDERS = { ... }

# A100_40GB Providers  
A100_40GB_PROVIDERS = { ... }

def get_providers_for_gpu(gpu_type: str):
    registries = {
        "H100": H100_PROVIDERS,
        "A100_80GB": A100_80GB_PROVIDERS,
        "A100_40GB": A100_40GB_PROVIDERS
    }
    return registries.get(gpu_type, {})
```

### Phase 2: Migrate Providers (Week 2)

For each provider, follow this pattern:

```bash
# 1. Copy provider file
cp oracle/providers/aws.py src/gpu_oracle/providers/aws.py

# 2. Update imports in the file
# OLD:
from oracle.providers.base import BaseProvider
from oracle.common.redis_client import RedisClient

# NEW:
from gpu_oracle.providers.base import BaseProvider
from gpu_oracle.db.redis import RedisClient
from gpu_oracle.core.logging import get_logger

# 3. Test the provider
poetry run pytest tests/unit/test_aws_provider.py
```

Providers to migrate:
- ✅ aws.py
- ✅ gcp.py
- ✅ azure.py
- ✅ prime.py
- ✅ vast.py
- ✅ runpod.py
- ✅ sfcompute.py
- ✅ shadeform.py
- ✅ akash.py
- ✅ gpulist.py
- ✅ hyperbolic (folder)

### Phase 3: Migrate Database Layer (Week 2)

#### Step 3.1: Redis Client

```bash
cp oracle/common/redis_client.py src/gpu_oracle/db/redis.py
```

Refactor to use domain models:

```python
# src/gpu_oracle/db/redis.py
from gpu_oracle.domain.price import Price
from gpu_oracle.core.logging import get_logger

class RedisClient:
    def store_price(self, price: Price) -> None:
        """Store price using domain model."""
        key = f"{price.gpu_type}:{price.provider}:price"
        self.redis.set(key, price.value)
        # ... store metadata
```

#### Step 3.2: ArcticDB Client

```bash
cp oracle/common/arctic_client.py src/gpu_oracle/db/arctic.py
```

Similar refactoring with domain models.

### Phase 4: Migrate Aggregators (Week 3)

#### Step 4.1: Create Config Module

```python
# src/gpu_oracle/aggregators/config.py
from typing import Dict, Set

# Merge all configs
WEIGHTS_BY_GPU = {
    "H100": {
        "aws": 0.65,
        "prime": 0.10,
        # ... from oracle/oracle/core_aggregator.py
    },
    "A100_80GB": {
        # ... from oracle/a100_exp1/config.py
    },
    "A100_40GB": {
        # ... from oracle/a100_exp1/config.py
    }
}

CRITICAL_PROVIDERS = {
    "H100": {"aws"},
    "A100_80GB": {"aws"},
    "A100_40GB": {"aws"}
}

def get_weights(gpu_type: str, redis=None) -> Dict[str, float]:
    """Get weights with Redis override support."""
    if redis:
        # Check Redis for overrides
        override = redis.get(f"oracle:config:{gpu_type}:weights")
        if override:
            return json.loads(override)
    
    # Fallback to hardcoded
    return WEIGHTS_BY_GPU.get(gpu_type, {})
```

#### Step 4.2: Extract EXP5 Aggregator

```bash
# Extract from oracle/oracle/core_aggregator.py
```

Create `src/gpu_oracle/aggregators/exp5.py`:

```python
from gpu_oracle.aggregators.base import BaseAggregator
from gpu_oracle.aggregators.config import get_weights
from gpu_oracle.domain.price import AggregatedPrice

class EXP5Aggregator(BaseAggregator):
    def __init__(self, gpu_type: str, redis, arctic):
        self.gpu_type = gpu_type
        self.weights = get_weights(gpu_type, redis)
        # ... rest of logic
    
    def aggregate(self, provider_prices: Dict[str, float]) -> AggregatedPrice:
        # ... copy logic from core_aggregator.py
        pass
```

### Phase 5: Migrate API (Week 4)

#### Step 5.1: Create FastAPI App

```python
# src/gpu_oracle/api/main.py
from fastapi import FastAPI
from gpu_oracle.api.routes import price, breakdown, historical
from gpu_oracle.core.config import get_settings
from gpu_oracle.core.logging import setup_logging

setup_logging()
settings = get_settings()

app = FastAPI(title="GPU Oracle API")
app.include_router(price.router, prefix="/v1")
app.include_router(breakdown.router, prefix="/v1")
app.include_router(historical.router, prefix="/v1")
```

#### Step 5.2: Migrate Endpoints

Extract from `oracle/oracle/core_aggregator.py` and `oracle/oracle/historical_api.py`:

```python
# src/gpu_oracle/api/routes/price.py
from fastapi import APIRouter
from gpu_oracle.api.schemas.price import PriceResponse

router = APIRouter()

@router.get("/price", response_model=PriceResponse)
async def get_price(gpu: str = "H100"):
    # ... extract logic from core_aggregator.py handle_price()
    pass
```

### Phase 6: Migrate Workers (Week 5)

#### Step 6.1: Create SQS Consumer

```python
# src/gpu_oracle/workers/consumer.py
from gpu_oracle.providers.factory import ProviderFactory
from gpu_oracle.domain.provider import ProviderSpec

class SQSConsumer:
    def __init__(self):
        self.factory = ProviderFactory()
    
    async def process_job(self, job_data):
        spec = ProviderSpec(**job_data)
        provider = self.factory.create(spec)
        # ... rest of logic
```

#### Step 6.2: Create Scheduler

```python
# src/gpu_oracle/workers/scheduler.py
from gpu_oracle.providers.registry import get_providers_for_gpu

class Scheduler:
    def schedule_jobs(self, gpu_type: str):
        providers = get_providers_for_gpu(gpu_type)
        for name, spec in providers.items():
            # ... create SQS message
            pass
```

### Phase 7: Testing (Week 6)

For each migrated module, create tests:

```python
# tests/unit/test_providers.py
from gpu_oracle.providers.factory import ProviderFactory
from gpu_oracle.domain.provider import ProviderSpec

def test_provider_factory():
    factory = ProviderFactory()
    spec = ProviderSpec(
        name="aws",
        module="gpu_oracle.providers.aws",
        class_name="AWSProvider",
        gpu_type="H100"
    )
    provider = factory.create(spec)
    assert provider is not None
```

---

## ✅ Migration Checklist

### Week 1: Core Infrastructure
- [x] Create new directory structure
- [x] Set up pyproject.toml
- [x] Create core modules (config, logging, secrets, etc.)
- [x] Create domain models
- [ ] Extract provider factory from generic_poller.py
- [ ] Create provider registry
- [ ] Test core modules

### Week 2: Providers & DB
- [ ] Migrate BaseProvider
- [ ] Migrate all 11 providers
- [ ] Migrate Redis client
- [ ] Migrate ArcticDB client
- [ ] Create repository layer
- [ ] Test all providers

### Week 3: Aggregators
- [ ] Create aggregator config module
- [ ] Extract EXP5 aggregator
- [ ] Extract EXP1 aggregator
- [ ] Add runtime weight override
- [ ] Test aggregation logic

### Week 4: API Layer
- [ ] Create FastAPI app
- [ ] Migrate price endpoint
- [ ] Migrate breakdown endpoint
- [ ] Migrate historical endpoints
- [ ] Add admin endpoints
- [ ] Add middleware (auth, rate limit)
- [ ] Test API endpoints

### Week 5: Workers
- [ ] Create SQS scheduler
- [ ] Create SQS consumer
- [ ] Migrate precompute workers
- [ ] Test worker logic

### Week 6: Publishers
- [ ] Migrate Hyperliquid pusher
- [ ] Add distributed locking
- [ ] Add anomaly detection
- [ ] Migrate SEDA publisher
- [ ] Test publishers

### Week 7: Integration & Polish
- [ ] End-to-end testing
- [ ] Load testing
- [ ] Documentation
- [ ] Deployment configuration
- [ ] Team training

### Week 8: Cutover
- [ ] Deploy new system
- [ ] Monitor for issues
- [ ] Decommission old system
- [ ] Celebrate! 🎉

---

## 🔍 Code Transformation Examples

### Example 1: Provider Import Changes

```python
# OLD (oracle/providers/aws.py)
from oracle.providers.base import BaseProvider
from oracle.common.redis_client import RedisClient
from oracle.common.arctic_client import ArcticClient
import logging

logger = logging.getLogger(__name__)

class AWSProvider(BaseProvider):
    def __init__(self):
        super().__init__('aws', 300)
```

```python
# NEW (src/gpu_oracle/providers/aws.py)
from gpu_oracle.providers.base import BaseProvider
from gpu_oracle.db.redis import RedisClient
from gpu_oracle.db.arctic import ArcticClient
from gpu_oracle.core.logging import get_logger
from gpu_oracle.domain.price import Price

logger = get_logger(__name__)

class AWSProvider(BaseProvider):
    def __init__(self, gpu_type: str = "H100"):
        super().__init__(name='aws', update_interval=300, gpu_type=gpu_type)
```

### Example 2: Aggregator Refactoring

```python
# OLD (oracle/oracle/core_aggregator.py)
class EXP5Aggregator:
    WEIGHTS = {
        "aws": 0.65,
        "prime": 0.10,
        # ... hardcoded
    }
```

```python
# NEW (src/gpu_oracle/aggregators/exp5.py)
from gpu_oracle.aggregators.config import get_weights

class EXP5Aggregator:
    def __init__(self, gpu_type: str, redis, arctic):
        self.weights = get_weights(gpu_type, redis)  # Runtime override support!
```

### Example 3: API Endpoint Migration

```python
# OLD (oracle/oracle/core_aggregator.py - mixed with aggregator logic)
async def handle_price(self, request):
    data = {
        "price": self.latest_price,
        "timestamp": self.latest_timestamp,
        # ...
    }
    return web.json_response(data)
```

```python
# NEW (src/gpu_oracle/api/routes/price.py - dedicated route)
from fastapi import APIRouter
from gpu_oracle.api.schemas.price import PriceResponse

router = APIRouter()

@router.get("/price", response_model=PriceResponse)
async def get_price(gpu: str = "H100"):
    # Clean separation of concerns
    repo = PriceRepository()
    price_data = await repo.get_latest(gpu)
    return PriceResponse(**price_data)
```

---

## 🚨 Common Pitfalls

1. **Import Errors**: Circular imports if not careful with module structure
   - Solution: Use absolute imports, inject dependencies

2. **Config Mismatch**: Old hardcoded configs vs. new Pydantic settings
   - Solution: Dual support during migration, then remove old

3. **Data Format Changes**: Domain models expect different formats
   - Solution: Create adapter/transformer layer temporarily

4. **Missing Dependencies**: Old code assumes certain modules exist
   - Solution: Run tests frequently, fix imports as you go

---

## 📊 Progress Tracking

Use this checklist to track migration progress:

```bash
# Generate module dependency graph
poetry run pydeps src/gpu_oracle --max-bacon=2

# Check test coverage
poetry run pytest --cov=gpu_oracle --cov-report=term-missing

# Lint new code
poetry run ruff check src/
```

---

## 🎯 Success Criteria

Migration is complete when:

- ✅ All tests pass
- ✅ Test coverage > 80%
- ✅ No linter errors
- ✅ API endpoints work
- ✅ Workers process jobs
- ✅ Publishers push to blockchain
- ✅ Old `oracle/` folder can be deleted

---

## 📞 Need Help?

If you get stuck:
1. Check this guide
2. Look at `src/README.md`
3. Review existing tests for examples
4. Ask the team!

**Happy migrating!** 🚀

