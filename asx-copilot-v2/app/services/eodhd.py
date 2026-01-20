import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
from app.config import settings

class EODHDClient:
    def __init__(self) -> None:
        self.base = settings.EODHD_BASE_URL.rstrip("/")
        self.key = settings.EODHD_API_KEY

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, min=0.5, max=4))
    async def get_quote(self, symbol: str) -> dict:
        # EODHD endpoints can vary by plan. Common: /real-time/{symbol}
        url = f"{self.base}/real-time/{symbol}"
        params = {"api_token": self.key, "fmt": "json"}
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.get(url, params=params)
            r.raise_for_status()
            return r.json()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.5, min=0.5, max=4))
    async def get_news(self, symbols_csv: str, limit: int = 50) -> list[dict]:
        # Common: /news?s=SYMBOL1,SYMBOL2
        url = f"{self.base}/news"
        params = {"api_token": self.key, "fmt": "json", "s": symbols_csv, "limit": str(limit)}
        async with httpx.AsyncClient(timeout=25) as client:
            r = await client.get(url, params=params)
            r.raise_for_status()
            data = r.json()
            return data if isinstance(data, list) else []
