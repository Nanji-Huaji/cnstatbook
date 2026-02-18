from .llm import LLMClient
from ..cache import use_indicator_cache, use_indicator_cache_async, use_code_cache, use_code_cache_async, CodeCache
from ..loaders import Loader
from .constants import RegionLevel
from .sandbox import execute_safe_code
import pathlib
import os
import pandas as pd
from functools import partial
import asyncio
from loguru import logger 

class CNStatbook:
    def __init__(self, base_url: str | None = None, api_key: str | None = None, model: str | None = None):
        base_url = base_url or os.getenv("OPENAI_API_BASE")
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        model = model or os.getenv("OPENAI_MODEL_NAME")
        assert base_url is not None, "API base URL must be provided either via parameter or OPENAI_API_BASE environment variable"
        assert api_key is not None, "API key must be provided either via parameter or OPENAI_API_KEY environment variable"
        assert model is not None, "Model name must be provided either via parameter or OPENAI_MODEL_NAME environment variable"
        self.llm_client = LLMClient(api_key=api_key, base_url=base_url, model=model)
        self._caching_lock = asyncio.Lock()

    def load(self, region_level: RegionLevel):
        self.loader = Loader(region_level=region_level)
        self.data = self.loader.data
    
    def load_from(self, file_path: str | pathlib.Path):
        self.loader = Loader(file_path=file_path)
        self.data = self.loader.data

    def load_from_dataframe(self, data: pd.DataFrame):
        self.loader = Loader(data=data)
        self.data = self.loader.data

    async def get_from(self, data: pd.DataFrame, target_indicator: str, enable_concurrent_caching: bool = True):
        """
        Loads data from a pandas DataFrame and retrieves the target indicator asynchronously.
        Note: This updates the internal state of the CNStatbook instance.
        """
        self.load_from_dataframe(data)
        return await self.get(target_indicator, enable_concurrent_caching=enable_concurrent_caching)

    @use_code_cache_async
    async def _generate_code(self, target: str, available_columns: list[str], dataset_hash: str):
        """
        Wrapper to call LLM and use the cache decorator.
        The decorator uses `dataset_hash` and `target` from kwargs.
        """
        return await self.llm_client.agenerate_calculation_code(target=target, available_columns=available_columns)

    async def get(self, target_indicator: str, enable_concurrent_caching: bool = True):
        assert self.loader is not None and self.data is not None, "Data must be loaded before calling get()"
        
        available_columns = self.data.columns.tolist()
        
        # 1. First, check if the indicator is directly available
        if target_indicator in available_columns:
            return self.data[target_indicator]
            
        # 2. Try to find equivalent key (cached inside LLM client)
        result = await self.llm_client.afind_equivalent_key(target=target_indicator, available_columns=available_columns)
        
        if result:
            logger.info(f"ind equivalent key: {result}")
            return self.data[result]

        # 3. Try to calculate the indicator logic
        # If enable_concurrent_caching is True, multiple tasks can run LLM requests simultaneously.
        # If False, we use a lock to ensure only one LLM request happens at a time (serializing).
        
        # We need a valid dataset hash for caching. If loaded from raw dataframe, use a placeholder or hash columns.
        dataset_hash = self.loader.file_hash
        if not dataset_hash:
            # Fallback: hash the column names as a signature for the dataset structure
            columns_str = ",".join(sorted(available_columns))
            dataset_hash = f"columns_hash_{hash(columns_str)}"

        code = None
        
        # Check cache explicitly first to avoid waiting for lock if we already have it?
        # The decorator does check cache, but we want to avoid the lock if cached.
        # Accessing `_global_code_cache` directly is a bit hacky but efficient.
        # Or we can just trust the flow.
        
        # Let's check cache manually to skip lock if possible
        cached_code = CodeCache().get(dataset_hash, target_indicator)
        
        if cached_code:
            code = cached_code
        else:
            # Cache miss, need to fetch
            if not enable_concurrent_caching:
                async with self._caching_lock:
                    # Double-check cache inside lock in case another thread filled it
                    cached_code_inner = CodeCache().get(dataset_hash, target_indicator)
                    if cached_code_inner:
                        code = cached_code_inner
                    else:
                        code = await self._generate_code(target=target_indicator, available_columns=available_columns, dataset_hash=dataset_hash)
            else:
                code = await self._generate_code(target=target_indicator, available_columns=available_columns, dataset_hash=dataset_hash)

        if not code:
            raise ValueError(f"Indicator '{target_indicator}' cannot be found or calculated.")

        # 4. Execute the code
        # The code is expected to be a function `def calculate_indicator(df): ...`
        try:
            return execute_safe_code(code, self.data)
            
        except Exception as e:
            logger.error(f"Error executing calculated code for {target_indicator}: {e}")
            logger.debug(f"Code was:\n{code}")
            raise e
