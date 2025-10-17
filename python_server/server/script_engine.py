import builtins
import time
from typing import Any, Dict, Tuple, Optional, Set

from .utils import log_info


DEFAULT_ALLOWED_MODULES: Set[str] = {
    "math",
    "json",
    "datetime",
    "statistics",
    "itertools",
    "functools",
    "re",
    "random",
}

# Minimal safe builtins
def _safe_builtins():
    allow = {
        "abs": builtins.abs,
        "min": builtins.min,
        "max": builtins.max,
        "sum": builtins.sum,
        "len": builtins.len,
        "range": builtins.range,
        "enumerate": builtins.enumerate,
        "zip": builtins.zip,
        "map": builtins.map,
        "filter": builtins.filter,
        "any": builtins.any,
        "all": builtins.all,
        "sorted": builtins.sorted,
        "print": builtins.print,
        "Exception": builtins.Exception,
        "ValueError": builtins.ValueError,
        "TypeError": builtins.TypeError,
        "str": builtins.str,
        "int": builtins.int,
        "float": builtins.float,
        "bool": builtins.bool,
        "list": builtins.list,
        "dict": builtins.dict,
        "set": builtins.set,
        "tuple": builtins.tuple,
    }
    return allow


def _make_importer(allowed: Optional[Set[str]]):
    real_import = builtins.__import__

    if allowed is not None and "*" in allowed:
        # Allow all imports
        return real_import

    allowed_set: Set[str] = set(allowed or DEFAULT_ALLOWED_MODULES)

    def _restricted_import(name, globals=None, locals=None, fromlist=(), level=0):
        base = name.split(".")[0]
        if base not in allowed_set:
            raise ImportError(f"Import of module '{base}' is not allowed")
        return real_import(name, globals, locals, fromlist, level)

    return _restricted_import



def load_module_from_source(source: str, module_name: str, allowed_modules: Optional[Set[str]] = None) -> Dict[str, Any]:
    # Build a fresh builtins dict and inject a restricted __import__ so that
    # Python "import" statements work under our policy.
    restricted_import = _make_importer(allowed_modules)
    b = _safe_builtins()
    b["__import__"] = restricted_import
    env: Dict[str, Any] = {
        "__name__": module_name,
        "__builtins__": b,
    }
    code = compile(source, module_name, "exec")
    exec(code, env, env)
    return env


def invoke_entry(module_env: Dict[str, Any], entry: str, params: Dict[str, Any]) -> Any:
    fn = module_env.get(entry)
    if fn is None or not callable(fn):
        raise AttributeError(f"Entry function '{entry}' not found or not callable")
    return fn(params)


def execute(source: str, entry: str, params: Dict[str, Any], module_name: str = "user_script", allowed_modules: Optional[Set[str]] = None) -> Tuple[Any, int]:
    start = time.perf_counter()
    env = load_module_from_source(source, module_name=module_name, allowed_modules=allowed_modules)
    result = invoke_entry(env, entry, params)
    dur_ms = int((time.perf_counter() - start) * 1000)
    return result, dur_ms

