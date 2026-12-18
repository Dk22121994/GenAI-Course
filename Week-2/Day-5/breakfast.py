import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


def main() -> None:
    # Ensure the API key comes from the environment (never hard-coded).
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Export it in your shell or add it to .env."
        )

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=1)

    prompt = (
        "Give me exactly 5 healthy breakfast ideas (high fiber, lean protein, "
        "minimal added sugar). Format strictly as a numbered list from 1 to 5, "
        "one line per item, with no intro or outro text."
    )

    reply = llm.invoke(prompt)

    # Optional debug step for "Think it through":
    # Uncomment the line below once to inspect the full AIMessage object, then re-comment.
    # print(repr(reply))

    # Print only the text of the reply, not the full message object.
    print(reply.content.strip())


if __name__ == "__main__":
    main()