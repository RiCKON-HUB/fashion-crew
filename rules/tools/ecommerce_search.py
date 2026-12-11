import os
import requests
import json
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

class SearchInput(BaseModel):
    item_query: str = Field(..., description="The fashion item to search for, e.g., 'men cotton casual shirt blue'")

class FashionPlatformSearchTool(BaseTool):
    name: str = "Fashion Platform Comparator Search"
    description: str = (
        "Searches Amazon India, Flipkart, Myntra, and Ajio for a given fashion item "
        "to gather product names, prices, discounts, return policies, and direct URLs."
    )
    args_schema: type[BaseModel] = SearchInput

    def _run(self, item_query: str) -> str:
        api_key = os.getenv("SERPER_API_KEY")
        platforms = {
            "Amazon": f"site:amazon.in {item_query}",
            "Flipkart": f"site:flipkart.com {item_query}",
            "Myntra": f"site:myntra.com {item_query}",
            "Ajio": f"site:ajio.com {item_query}"
        }
        
        aggregated_results = {}
        headers = {
            'X-API-KEY': api_key,
            'Content-Type': 'application/json'
        }

        for platform, query in platforms.items():
            payload = json.dumps({"q": query, "gl": "in", "num": 3})
            response = requests.post("https://google.serper.dev/search", headers=headers, data=payload)
            if response.status_code == 200:
                data = response.json()
                organic = data.get("organic", [])
                aggregated_results[platform] = [
                    {
                        "title": item.get("title"),
                        "link": item.get("link"),
                        "snippet": item.get("snippet")
                    }
                    for item in organic
                ]
            else:
                aggregated_results[platform] = [{"error": "Could not fetch results"}]

        return json.dumps(aggregated_results, indent=2)