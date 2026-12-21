from pydantic import BaseModel, Field


class Answer(BaseModel):
    """Represents the agent's response and conversation state."""

    answer: str = Field(description="The agent's response to the user's message.")

    conversation: bool = Field(
        default=True,
        description=(
            "Whether the conversation is still active. "
            "True means the conversation should continue. "
            "False means the conversation has reached its conclusion. "
            "Set False after successful ticket issuance, when the user "
            "ends the conversation, or when the agent cannot assist further."
        ),
    )


class PurchaseItem(BaseModel):
    """Represents an item a customer wants to request a refund for."""

    name: str = Field(
        description="The name of the purchased item. It should be a concise and accurate representation of the product or service that the user has acquired."
    )
