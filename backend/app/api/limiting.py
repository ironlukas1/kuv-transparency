import importlib

Limiter = importlib.import_module("slowapi").Limiter
get_remote_address = importlib.import_module("slowapi.util").get_remote_address


limiter = Limiter(key_func=get_remote_address)
