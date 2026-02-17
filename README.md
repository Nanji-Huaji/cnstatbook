# CNStatBook: 中国统计年鉴 AI 工具箱

CNStatBook 是一个基于 Pandas 和 LLM（大语言模型）的智能数据处理库，专为处理统计年鉴数据而设计。它可以自动解决指标名称不一致的问题，并能够通过 AI 自动生成代码来计算缺失的复杂指标。

## 核心特性

- **语义指标查找**：通过 LLM 理解指标含义。即使您的查询与表格中的列名不完全匹配（例如“人均 GDP” vs “人均地区生产总值”），也能精准找到对应数据。
- **自动指标计算**：如果在现有数据中找不到直接对应的指标，CNStatBook 会尝试利用现有列，通过 LLM 生成 Python 代码来计算目标指标。
- **安全执行沙箱**：所有 AI 生成的计算代码均在 `RestrictedPython` 构建的沙箱中运行，限制了文件系统和网络访问，确保数据和系统安全。
- **智能缓存系统**：
    - **指标别名缓存**：记录常用的指标同义词映射。
    - **代码哈希缓存**：基于数据集内容的哈希值缓存生成的计算代码，避免重复调用 LLM，提高性能。
- **异步并发支持**：核心 `get` 方法基于 `asyncio`，支持高并发数据查询，内置并发锁机制防止缓存击穿。

## 安装

此项目使用 `uv` 进行包管理。

```bash
git clone https://github.com/your-username/cnstatbook.git
cd cnstatbook
uv sync
```

## 配置

CNStatBook 需要访问兼容 OpenAI 接口的大语言模型（如 DeepSeek, Moonshot, OpenAI 等）。请设置以下环境变量：

```bash
export OPENAI_API_KEY="your-api-key"
export OPENAI_API_BASE="https://api.example.com/v1"
export OPENAI_MODEL_NAME="gpt-4o"
```

或者在初始化时直接传入参数。

## 使用指南

### 1. 基础用法：查询指标

```python
import asyncio
from cnstatbook import CNStatbook, RegionLevel
import pandas as pd

async def main():
    # 初始化（如果你已经设置了环境变量）
    sb = CNStatbook()

    # 加载数据
    # 方式 1: 从文件加载（支持 excel, csv 等）
    # sb.load_from("path/to/your/data.xlsx")
    
    # 方式 2: 从 Pandas DataFrame 加载
    df = pd.DataFrame({
        "地区生产总值": [1000, 2000, 3000],
        "年末常住人口": [10, 20, 30]
    })
    sb.load_from_dataframe(df)

    # 获取数据（支持模糊查找）
    # 这里虽然没有 "GDP" 这一列，但 AI 会识别出它对应 "地区生产总值"
    # 注意：get 方法是异步的
    df_gdp = await sb.get("GDP")
    print("Found GDP Data:")
    print(df_gdp)

    # 获取复合指标（自动计算）
    # AI 会自动生成代码：df['人均GDP'] = df['地区生产总值'] / df['年末常住人口']
    # 如果数据集中找不到直接对应的指标，会自动生成代码并执行计算
    df_gdp_per_capita = await sb.get("人均GDP")
    print("\\nCalculated GDP Per Capita:")
    print(df_gdp_per_capita)

if __name__ == "__main__":
    asyncio.run(main())
```

### 2. 缓存机制

CNStatBook 会在当前目录下生成两个缓存文件：
- `indicator_cache.json`: 存储指标名称映射。
- `code_cache.json`: 存储针对特定数据集（基于内容哈希）生成的计算代码。

这两层缓存确保了：
1. **费用更低**：第二次运行相同的查询时，无需再次调用 LLM。
2. **速度更快**：缓存命中后可直接返回结果。
3. **更稳定**：只要数据集内容不变，生成的计算逻辑就会一直有效。

### 3. 安全性说明

为了防止模型生成恶意代码（例如 `import os; os.system('rm -rf /')`），CNStatBook 集成了 `RestrictedPython`。生成的代码只能访问：
- 标准的安全 Python 数据结构（list, dict, set 等）
- 数学运算（sum, min, max 等）
- Pandas 库 (`pd`)
- 传入的 DataFrame 数据

任何尝试访问文件系统、网络或系统命令的操作都会被拦截并抛出异常。

## 项目结构

```
cnstatbook/
├── src/
│   └── cnstatbook/
│       ├── core/
│       │   ├── cnstatbook.py    # 核心逻辑入口
│       │   ├── llm.py           # LLM 交互客户端
│       │   └── sandbox.py       # 安全代码执行环境
│       ├── cache/
│       │   └── cache.py         # 缓存实现
│       ├── data/                # 内置数据集
│       └── loaders/
│           └── loader.py        # 数据加载器
├── pyproject.toml
└── README.md
```

## License

MIT License