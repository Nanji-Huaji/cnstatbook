import json
import os
from functools import wraps
from typing import Dict, List, Optional, Any, Callable
from loguru import logger

class IndicatorCache:
    def __init__(self, cache_file: str = "indicator_cache.json"):
        self.cache_file = cache_file
        self.cache: Dict[str, str] = {}
        self.load()

    def load(self):
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    self.cache = json.load(f)
                logger.debug(f"Loaded {len(self.cache)} entries from cache {self.cache_file}")
            except Exception as e:
                logger.error(f"Failed to load cache from {self.cache_file}: {e}")
                self.cache = {}
        else:
            logger.debug(f"Cache file {self.cache_file} not found, starting with empty cache")

    def save(self):
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
            logger.debug(f"Saved cache to {self.cache_file}")
        except Exception as e:
            logger.error(f"Failed to save cache to {self.cache_file}: {e}")

    def get(self, target: str) -> Optional[str]:
        return self.cache.get(target)

    def set(self, target: str, equivalent: str):
        self.cache[target] = equivalent
        self.save()

# Global cache instance (can be configured if needed)
_global_cache = IndicatorCache()

def use_indicator_cache(func):
    """
    Decorator for find_equivalent_key methods.
    Checks if the target indicator is in the cache and if the cached equivalent is available.
    If not, calls the function (LLM) and caches the result.
    """
    @wraps(func)
    def wrapper(self, target: str, available_columns: List[str], *args, **kwargs):
        # Check cache first
        cached_equivalent = _global_cache.get(target)
        
        if cached_equivalent:
            if cached_equivalent in available_columns:
                logger.info(f"Cache hit: '{target}' -> '{cached_equivalent}'")
                return cached_equivalent
            else:
                logger.warning(f"Cache hit for '{target}' -> '{cached_equivalent}', but it is not in available columns.")
        
        # If not in cache or not available, call original function
        result = func(self, target, available_columns, *args, **kwargs)
        
        # Cache the result if found
        if result and result in available_columns:
            _global_cache.set(target, result)
            
        return result
    return wrapper

def use_indicator_cache_async(func):
    """
    Async decorator for afind_equivalent_key methods.
    """
    @wraps(func)
    async def wrapper(self, target: str, available_columns: List[str], *args, **kwargs):
        # Check cache first
        cached_equivalent = _global_cache.get(target)
        
        if cached_equivalent:
            if cached_equivalent in available_columns:
                logger.info(f"Cache hit: '{target}' -> '{cached_equivalent}'")
                return cached_equivalent
            else:
                logger.warning(f"Cache hit for '{target}' -> '{cached_equivalent}', but it is not in available columns.")
        
        # If not in cache or not available, call original function
        result = await func(self, target, available_columns, *args, **kwargs)
        
        # Cache the result if found
        if result and result in available_columns:
            _global_cache.set(target, result)
            
        return result
    return wrapper

class CodeCache:
    def __init__(self, cache_file: str = "code_cache.json"):
        self.cache_file = cache_file
        # Strict structure: { dataset_hash: { target_indicator: code_string } }
        self.cache: Dict[str, Dict[str, str]] = {}
        self.load()

    def load(self):
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    self.cache = json.load(f)
                logger.debug(f"Loaded code cache with {len(self.cache)} dataset entries from {self.cache_file}")
            except Exception as e:
                logger.error(f"Failed to load code cache from {self.cache_file}: {e}")
                self.cache = {}
        else:
            logger.debug(f"Code cache file {self.cache_file} not found, starting with empty cache")

    def save(self):
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
            logger.debug(f"Saved code cache to {self.cache_file}")
        except Exception as e:
            logger.error(f"Failed to save code cache to {self.cache_file}: {e}")

    def get(self, dataset_hash: str, target: str) -> Optional[str]:
        return self.cache.get(dataset_hash, {}).get(target)

    def set(self, dataset_hash: str, target: str, code: str):
        if dataset_hash not in self.cache:
            self.cache[dataset_hash] = {}
        self.cache[dataset_hash][target] = code
        self.save()

# Global code cache instance
_global_code_cache = CodeCache()

def use_code_cache(func: Callable):
    """
    Decorator for functions that generate calculation code.
    Expects 'dataset_hash' and 'target' in keyword arguments (kwargs).
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        dataset_hash = kwargs.get('dataset_hash')
        target = kwargs.get('target')
        
        if dataset_hash and target:
            cached_code = _global_code_cache.get(dataset_hash, target)
            if cached_code:
                logger.info(f"Code cache hit for dataset {dataset_hash[:8]}..., target '{target}'")
                return cached_code

        # Call original function
        result = func(*args, **kwargs)

        # Cache result
        if result and dataset_hash and target:
            _global_code_cache.set(dataset_hash, target, result)
            
        return result
    return wrapper

def use_code_cache_async(func: Callable):
    """
    Async decorator for functions that generate calculation code.
    Expects 'dataset_hash' and 'target' in keyword arguments (kwargs).
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        dataset_hash = kwargs.get('dataset_hash')
        target = kwargs.get('target')
        
        if dataset_hash and target:
            cached_code = _global_code_cache.get(dataset_hash, target)
            if cached_code:
                logger.info(f"Code cache hit for dataset {dataset_hash[:8]}..., target '{target}'")
                return cached_code

        result = await func(*args, **kwargs)

        if result and dataset_hash and target:
            _global_code_cache.set(dataset_hash, target, result)
            
        return result
    return wrapper
