import asyncio

from src.conversation.query_router import route_question
from src.conversation.mcp_client import call_analytics_tool
from src.conversation.answer_builder import build_answer


QUESTIONS = [
    "What are the overall retail KPIs?",
    "Show top 5 products",
    "Show top 3 categories",
    "Show top 5 stores",
    "Compare customer segments",
    "Show order status distribution",
    "Show monthly sales trends",
    "What is the weather?",
]


async def main():
    for question in QUESTIONS:
        print("\n" + "=" * 70)
        print(f"QUESTION: {question}")

        route = route_question(question)

        if route is None:
            print("Unsupported question.")
            continue

        print(f"TOOL: {route.tool}")
        print(f"ARGUMENTS: {route.arguments}")

        payload = await call_analytics_tool(
            route.tool,
            route.arguments,
        )

        print("\nANSWER:")
        print(build_answer(route.tool, payload))


if __name__ == "__main__":
    asyncio.run(main())
