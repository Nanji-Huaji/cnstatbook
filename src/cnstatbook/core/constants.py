import pathlib
import enum

# Get the absolute path to the data directory
_CORE_DIR = pathlib.Path(__file__).parent
_DATA_DIR = _CORE_DIR.parent / "data"

class RegionLevel(str, enum.Enum):
    nation = str(_DATA_DIR / "nation.xlsx")
    province = str(_DATA_DIR / "province.xlsx")
    city = str(_DATA_DIR / "city.xlsx")
    county = str(_DATA_DIR / "county.xlsx")


class Prompt:
    SYSTEM_PROMPT = """You are a helpful assistant specialized in Chinese statistical data analysis. 
You are precise, professional, and proficient in Python and data processing."""

    SEARCH_PROMPT = """Given a target indicator "{target}" and a list of available indicators: {available_columns}.
Please determine if there is a direct equivalent or synonym for the target indicator in the available list.
If found, return the exact name from the available list.
If not found, return "None".
Only return the name or "None", do not include any other text."""

    CALCULATION_PROMPT = """Given a target indicator "{target}" and a list of available indicators: {available_columns}.
Determine if the target indicator can be calculated using the available indicators.
If yes, provide a Python function named `calculate_indicator` that takes a pandas DataFrame `df` as input and returns the calculated Series. 
The code should be valid Python code using pandas.
Example format:
```python
def calculate_indicator(df):
    return df['Component A'] + df['Component B']
```
If it is impossible to calculate, return "Impossible".
Return ONLY the code block or "Impossible"."""

