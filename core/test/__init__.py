from .const import RC
from .module import run_public_functions_in_dir
from .client import ApiClient

def welcome():
    print("\nSTANDARD TESTING MODULE\n.")


async def run():
    welcome()
    await run_public_functions_in_dir("test")

__all__ = ["RC", "run", "ApiClient"]
