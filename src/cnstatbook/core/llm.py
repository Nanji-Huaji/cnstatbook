from typing import Optional, List
from openai import OpenAI, AsyncOpenAI
from openai.types.chat import ChatCompletionSystemMessageParam, ChatCompletionUserMessageParam
from loguru import logger
from tenacity import retry, stop_after_attempt, wait_exponential
from cnstatbook.cache import use_indicator_cache, use_indicator_cache_async
from .constants import Prompt

class LLMClient:
    """
    一个基本的 LLM 客户端封装，支持 OpenAI 兼容的 API (同步和异步)。
    """
    def __init__(self, api_key: str, base_url: str, model: str):
        """
        初始化 LLM 客户端。

        Args:
            api_key: API 密钥
            base_url: API 基础 URL
            model: 模型名称
        """
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.async_client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        logger.info(f"LLMClient initialized with model: {self.model}, base_url: {base_url}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    async def achat(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        """
        发送异步聊天请求并获取响应。

        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            temperature: 温度参数，控制生成的随机性

        Returns:
            生成的响应内容
        """
        messages: List[ChatCompletionSystemMessageParam | ChatCompletionUserMessageParam] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            logger.debug(f"Sending async request to LLM. Model: {self.model}")
            response = await self.async_client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature
            )
            content = response.choices[0].message.content
            
            if content is None:
                logger.warning("LLM returned empty content")
                return ""
                
            return content
            
        except Exception as e:
            logger.error(f"Error calling LLM API (async): {e}")
            raise e

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.7) -> str:
        """
        发送聊天请求并获取响应。

        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            temperature: 温度参数，控制生成的随机性

        Returns:
            生成的响应内容
        """
        messages: List[ChatCompletionSystemMessageParam | ChatCompletionUserMessageParam] = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        try:
            logger.debug(f"Sending request to LLM. Model: {self.model}")
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature
            )
            content = response.choices[0].message.content
            
            if content is None:
                logger.warning("LLM returned empty content")
                return ""
                
            return content
            
        except Exception as e:
            logger.error(f"Error calling LLM API: {e}")
            raise e

    def generate(self, prompt: str, temperature: float = 0.7) -> str:
        """
        生成响应内容，仅包含用户提示。

        Args:
            prompt: 用户提示词
            temperature: 温度

        Returns:
            生成的响应内容
        """
        return self.chat(
            system_prompt="You are a helpful assistant.",
            user_prompt=prompt,
            temperature=temperature
        )

    async def agenerate(self, prompt: str, temperature: float = 0.7) -> str:
        """
        异步生成响应内容，仅包含用户提示。

        Args:
            prompt: 用户提示词
            temperature: 温度

        Returns:
            生成的响应内容
        """
        return await self.achat(
            system_prompt="You are a helpful assistant.",
            user_prompt=prompt,
            temperature=temperature
        )

    @use_indicator_cache
    def find_equivalent_key(self, target: str, available_columns: List[str]) -> Optional[str]:
        """
        查找是否有等价键
        """
        prompt = Prompt.SEARCH_PROMPT.format(target=target, available_columns=available_columns)
        response = self.chat(system_prompt=Prompt.SYSTEM_PROMPT, user_prompt=prompt, temperature=0.1)
        if response.strip() == "None":
            return None
        return response.strip()

    @use_indicator_cache_async
    async def afind_equivalent_key(self, target: str, available_columns: List[str]) -> Optional[str]:
        """
        异步查找是否有等价键
        """
        prompt = Prompt.SEARCH_PROMPT.format(target=target, available_columns=available_columns)
        response = await self.achat(system_prompt=Prompt.SYSTEM_PROMPT, user_prompt=prompt, temperature=0.1)
        if response.strip() == "None":
            return None
        return response.strip()

    def generate_calculation_code(self, target: str, available_columns: List[str]) -> Optional[str]:
        """
        生成计算代码
        """
        prompt = Prompt.CALCULATION_PROMPT.format(target=target, available_columns=available_columns)
        response = self.chat(system_prompt=Prompt.SYSTEM_PROMPT, user_prompt=prompt, temperature=0.1)
        if response.strip() == "Impossible":
            return None
        # Extract code block if present
        if "```python" in response:
            try:
                code = response.split("```python")[1].split("```")[0].strip()
                return code
            except IndexError:
                logger.warning(f"Failed to extract Python code from LLM response: {response}")
                return None
        return response.strip()

    async def agenerate_calculation_code(self, target: str, available_columns: List[str]) -> Optional[str]:
        """
        异步生成计算代码
        """
        prompt = Prompt.CALCULATION_PROMPT.format(target=target, available_columns=available_columns)
        response = await self.achat(system_prompt=Prompt.SYSTEM_PROMPT, user_prompt=prompt, temperature=0.1)
        if response.strip() == "Impossible":
            return None
        # Extract code block if present
        if "```python" in response:
            try:
                code = response.split("```python")[1].split("```")[0].strip()
                return code
            except IndexError:
                logger.warning(f"Failed to extract Python code from LLM response: {response}")
                return None
        return response.strip()
