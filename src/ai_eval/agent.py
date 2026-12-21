from uuid import uuid4

from langchain.agents import create_agent
from langchain.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.errors import GraphRecursionError

from ai_eval.model import chat_model
from ai_eval.object import Answer
from ai_eval.prompt import system_prompt
from ai_eval.tools import (
    calculate_refund,
    get_todays_date,
    issue_refund_ticket,
    user_purchase_history,
)

agent = create_agent(
    model=chat_model,
    tools=[
        user_purchase_history,
        get_todays_date,
        calculate_refund,
        issue_refund_ticket,
    ],
    system_prompt=system_prompt,
    response_format=Answer,
    checkpointer=InMemorySaver(),
)


def get_agent_response(user_message: str = "I need a refund for my recent purchase."):
    """Get the agent's response to a user's message."""

    print(f"User: {user_message}")

    config = {"configurable": {"thread_id": str(uuid4())}, "recursion_limit": 12}

    question = HumanMessage(content=user_message)

    conversation = True
    max_turns = 10
    turn = 0

    while conversation and turn < max_turns:
        turn += 1

        try:
            response = agent.invoke({"messages": [question]}, config=config)

        except GraphRecursionError:
            print("\nAgent stopped: Too many internal execution steps.")
            break

        structured_response = response.get("structured_response")

        if structured_response is None:
            print("\nAgent did not return a structured response.")
            break

        print("\nAgent:", structured_response.answer)

        conversation = structured_response.conversation

        if not conversation:
            break

        while True:
            user_input = input("\nReply (or type 'exit'): ").strip()

            if user_input.lower() == "exit":
                conversation = False
                break

            if user_input:
                question = HumanMessage(content=user_input)
                break

            print("Please enter a message.")

    if turn >= max_turns and conversation:
        print("\nMaximum conversation turns reached.")

    print("\nConversation ended!")


# get_agent_response()
