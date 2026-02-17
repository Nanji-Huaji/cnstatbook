from RestrictedPython import compile_restricted, safe_builtins, utility_builtins
from RestrictedPython.Guards import full_write_guard
from RestrictedPython.Eval import default_guarded_getiter, default_guarded_getitem
import pandas as pd

def _safe_getattr(obj, name):
    """
    Allow attribute access on pandas objects, but restrict access to dangerous attributes
    like __class__, __bases__, etc. on other objects if needed.
    For simplicity in this context (data analysis with LLM generated code), 
    we primarily want to prevent os/sys access, which is handled by restricted globals.
    Accessing attributes on DataFrame/Series should be allowed.
    """
    if name.startswith('__') and name.endswith('__'):
        raise AttributeError(f'Access to "{name}" is denied.')
    return getattr(obj, name)

def get_allowed_builtins():
    return {
        'abs': abs,
        'all': all,
        'any': any,
        'bin': bin,
        'bool': bool,
        'bytearray': bytearray,
        'bytes': bytes,
        'callable': callable,
        'chr': chr,
        'complex': complex,
        'dict': dict,
        'divmod': divmod,
        'enumerate': enumerate,
        'filter': filter,
        'float': float,
        'frozenset': frozenset,
        'getattr': getattr,
        'hasattr': hasattr,
        'hash': hash,
        'hex': hex,
        'id': id,
        'int': int,
        'isinstance': isinstance,
        'issubclass': issubclass,
        'iter': iter,
        'len': len,
        'list': list,
        'map': map,
        'max': max,
        'min': min,
        'next': next,
        'object': object,
        'oct': oct,
        'ord': ord,
        'pow': pow,
        'property': property,
        'range': range,
        'repr': repr,
        'reversed': reversed,
        'round': round,
        'set': set,
        'slice': slice,
        'sorted': sorted,
        'str': str,
        'sum': sum,
        'super': super,
        'tuple': tuple,
        'type': type,
        'zip': zip,
    }

def get_safe_globals():
    """
    Constructs a dictionary of global variables that are safe to use in RestrictedPython.
    """
    safe_globals = safe_builtins.copy()
    safe_globals.update(utility_builtins)
    safe_globals.update(get_allowed_builtins())
    
    # Custom guards for RestrictedPython
    safe_globals['__builtins__'] = safe_globals
    safe_globals['_getattr_'] = _safe_getattr
    safe_globals['_getitem_'] = default_guarded_getitem
    safe_globals['_getiter_'] = default_guarded_getiter
    safe_globals['_write_'] = full_write_guard
    
    # Disable print or redirect
    safe_globals['_print_'] = lambda *args, **kwargs: None
    safe_globals['print'] = safe_globals['_print_']
    
    # Allow pandas
    safe_globals['pd'] = pd
    
    return safe_globals

def execute_safe_code(code_str: str, data: pd.DataFrame):
    """
    Compiles and executes the code string using RestrictedPython.
    Expects a function `calculate_indicator(df)` to be defined in the code.
    Returns the result of `calculate_indicator(data)`.
    """
    try:
        # Compile the code
        byte_code = compile_restricted(code_str, filename='<llm_generated_code>', mode='exec')
        
        # Prepare execution environment
        locs = {}
        globs = get_safe_globals()
        
        # Execute the code
        exec(byte_code, globs, locs)
        
        # Extract the function
        if 'calculate_indicator' not in locs:
             raise ValueError("Generated code does not contain 'calculate_indicator' function.")
             
        calculate_func = locs['calculate_indicator']
        
        # Execute the function with data
        return calculate_func(data)
        
    except SyntaxError as e:
        raise ValueError(f"Syntax error in generated code: {e}")
    except Exception as e:
        raise RuntimeError(f"Error executing safe code: {e}")
