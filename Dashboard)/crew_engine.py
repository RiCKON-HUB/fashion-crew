import os
from typing import List
from pathlib import Path
from pydantic import BaseModel, Field
from crewai import Agent, Task, Crew, Process, LLM
from rules.tools.ecommerce_search import FashionPlatformSearchTool
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / "senior_fashion_assistant" / ".env")

# 1. Structured Output Schema for the Dashboard
class PlatformOption(BaseModel):
    platform: str = Field(..., description="Amazon, Flipkart, Myntra, or Ajio")
    product_name: str = Field(..., description="Clear, simple name of the item")
    price_inr: float = Field(..., description="Numeric price in INR (e.g., 1299.0)")
    rating: str = Field(..., description="Customer rating out of 5, e.g., '4.3/5'")
    delivery_and_return: str = Field(..., description="Return window and delivery ease, e.g., '14-day easy doorstep return'")
    comfort_score: int = Field(..., description="Score 1-10 based on fabric breathability and ease of wear for seniors")
    direct_url: str = Field(..., description="Direct product link")

class ShoppingRecommendationReport(BaseModel):
    best_overall_platform: str
    best_product_title: str
    best_price_inr: float
    why_this_is_best: str = Field(..., description="Simple, jargon-free explanation in 2 short sentences for a 60+ user")
    all_options: List[PlatformOption]
    payment_safety_steps: List[str] = Field(..., description="3 simple step-by-step instructions to complete payment safely (e.g. Cash on Delivery or UPI)")

# 2. Initialize LLM (Gemini 2.5 Flash is fast and great at structured extraction)
gemini_llm = LLM(
    model="gemini/gemini-2.5-flash",
    api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.2
)

def run_fashion_crew(user_request: str, size: str, budget: int, payment_pref: str):
    search_tool = FashionPlatformSearchTool()

    # Agent 1: Product Scout
    scout_agent = Agent(
        role="Senior-Friendly Fashion Scout",
        goal="Find authentic, comfortable, and well-rated clothing options across Amazon, Flipkart, Myntra, and Ajio.",
        backstory=(
            "You specialize in helping older adults shop online without stress. You prioritize "
            "breathable fabrics, easy-to-wear fits, clear sizing, and hassle-free return policies."
        ),
        tools=[search_tool],
        llm=gemini_llm,
        verbose=True
    )

    # Agent 2: Comparative Value & Return Analyst
    analyst_agent = Agent(
        role="Comparative Value & Return Policy Analyst",
        goal="Compare prices, ratings, and return policies across all 4 platforms to pick the safest, best-value winner.",
        backstory=(
            "You protect buyers from hidden shipping fees, non-returnable items, and low-rated sellers. "
            "You summarize findings into clean numbers and simple plain English."
        ),
        llm=gemini_llm,
        verbose=True
    )

    # Agent 3: Checkout & Payment Concierge
    concierge_agent = Agent(
        role="Patient Checkout & Payment Assistant",
        goal="Prepare a stress-free, step-by-step checkout and payment guide tailored to the user's preferred payment mode.",
        backstory=(
            "You guide users aged 60+ through completing their order safely—whether via Cash on Delivery (COD) "
            "or UPI—ensuring they never feel rushed or confused by complex checkout screens."
        ),
        llm=gemini_llm,
        verbose=True
    )

    # Tasks
    search_task = Task(
        description=(
            f"Search Amazon, Flipkart, Myntra, and Ajio for: '{user_request}'. "
            f"Target Size: {size}. Maximum Budget: ₹{budget}. "
            "Extract at least one strong option from each of the 4 platforms with exact INR prices, ratings, and links."
        ),
        expected_output="A structured list of candidate items from Amazon, Flipkart, Myntra, and Ajio.",
        agent=scout_agent
    )

    analysis_task = Task(
        description=(
            "Compare the gathered options across price, rating, comfort, and ease of return. "
            "Select the single best overall option for a senior citizen. Ensure all prices are clean numbers."
        ),
        expected_output="A ranked comparative analysis selecting the best option.",
        agent=analyst_agent,
        context=[search_task]
    )

    final_report_task = Task(
        description=(
            f"Compile the final comparison dashboard data and generate 3 clear, reassuring steps to pay using '{payment_pref}'. "
            "Keep language warm, large-print friendly, and completely free of technical jargon."
        ),
        expected_output="Structured JSON matching ShoppingRecommendationReport.",
        agent=concierge_agent,
        context=[analysis_task],
        output_pydantic=ShoppingRecommendationReport
    )

    crew = Crew(
        agents=[scout_agent, analyst_agent, concierge_agent],
        tasks=[search_task, analysis_task, final_report_task],
        process=Process.sequential
    )

    result = crew.kickoff()
    return result.pydantic