"""The `@compute` decorator."""

import logging
from functools import wraps
from typing import Any, Callable, Dict, Optional

from eqty_sdk._rust import Context

from . import Compute

logger = logging.getLogger("eqty.sdk.decorator")


def compute(
    metadata: Optional[Dict[str, Any]] = None,
    ctx: Optional[Context] = None,
    _store: Optional[bool] = None,
    **compute_kwargs: Any,
):
    """Records each call of the decorated function as a computation.

    A call registers the function's arguments as input assets and its return value as output
    assets, links them with a computation statement, and attaches `metadata` to that statement.
    The function's source code is registered as a code asset. The function must return a value.
    Async functions work too, and so do async generators, whose chunks are recorded as a stream.

    Args:
        metadata: The computation's metadata, such as `name` and `description`. An
            `output_type` of `"dataset"` or `"model"` registers the return value as that type
            of asset; otherwise it is a custom asset.
        ctx: The context to record into, in place of the active one.
        _store: Whether to save the hashed values to the blob store.
        **compute_kwargs: Passed to `Compute`. `_skip_proof=True` skips the signed proofs.

    """

    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            compute_asset = Compute(func, metadata, _store, ctx, **compute_kwargs)
            result = compute_asset.__call__(*args, **kwargs)

            return result

        return wrapper

    return decorator
