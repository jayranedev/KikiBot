import asyncio
import sys
import os

# Add project root to Python path so all modules resolve correctly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from interfaces.cli import run_cli

if __name__ == "__main__":
    asyncio.run(run_cli())