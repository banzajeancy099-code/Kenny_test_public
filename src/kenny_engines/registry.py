"""Single registry; sub-engines remain independently callable and versioned."""
from .kpe import SPEC as KPE
from .kte import SPEC as KTE
from .kae import SPEC as KAE
from .kme import SPEC as KME
from .kve import SPEC as KVE

ENGINE_REGISTRY = {spec.engine_id: spec for spec in (KPE, KTE, KAE, KME, KVE)}

def get_engine(engine_id: str):
    key = str(engine_id).strip().upper()
    if key not in ENGINE_REGISTRY:
        raise KeyError(f"Unknown Kenny engine: {engine_id}")
    return ENGINE_REGISTRY[key]

def list_engines():
    return [ENGINE_REGISTRY[key].to_dict() for key in sorted(ENGINE_REGISTRY)]
