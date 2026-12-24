import importlib


def run_dynamic(module_name: str, function_name: str, value: str):
    module = importlib.import_module(module_name)
    function = getattr(module, function_name)
    return function(value)
