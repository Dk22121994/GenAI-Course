import time
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

pe_diligence_prompts = [
    # Prompt 1: Short, focused factual lookup (typically lower tokens & faster)
    (
        "In one sentence, define Quality of Earnings (QoE) in Private Equity "
        "buyout due diligence."
    ),
    # Prompt 2: Medium-scope contract & risk check (moderate tokens & latency)
    (
        "List 3 key risks a PE deal team checks in a SaaS target's customer "
        "contracts prior to signing a Letter of Intent (LOI). Keep each bullet "
        "under 15 words."
    ),
    # Prompt 3: Deep, multi-part IC memo synthesis (typically highest tokens & latency)
    (
        "You are assisting a Private Equity deal team evaluating a $120M buyout "
        "of a B2B SaaS company. Provide a structured IC Memo brief covering: "
        "(1) Adjusted EBITDA vs. QoE bridge considerations, "
        "(2) Net Dollar Retention and logo churn red flags, "
        "(3) Change-of-Control clauses in top customer contracts, and "
        "(4) Top 3 post-close value-creation levers in the first 100 days."
    ),
]


def main() -> None:
    for idx, prompt in enumerate(pe_diligence_prompts, start=1):
        start_time = time.perf_counter()
        response = llm.invoke(prompt)
        elapsed = time.perf_counter() - start_time

        print(f"=== Run {idx} ({elapsed:.2f}s) ===")
        print(response.content)
        print()


if __name__ == "__main__":
    main()