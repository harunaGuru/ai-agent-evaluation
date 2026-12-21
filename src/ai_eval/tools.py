import logging
import re
from datetime import date
from uuid import uuid4

from langchain.tools import tool

from ai_eval.data import users_data
from ai_eval.object import PurchaseItem

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


@tool
def user_purchase_history(username: str) -> dict:
    """Retrieve the purchase history of a registered customer.

    First validates that the supplied username exists.
    Returns the customer's purchased items, prices, and purchase dates.
    If the username does not exist, asks the customer to provide a valid
    username without accessing any purchase information.
    """
    logger.info("Tool called: user_purchase_history | username=%s", username)

    if username not in users_data:
        logger.warning(
            "Invalid username provided to user_purchase_history: %s", username
        )
        return {"error": "Invalid username. Please provide a valid username."}

    logger.info("Purchase history retrieved successfully for %s", username)

    return users_data[username]


@tool
def get_todays_date() -> str:
    """Return today's date in YYYY-MM-DD format.
    this does not take any argument.
    Used to determine how many days have passed since a customer's purchase
    and whether an item falls within the 30-day refund window.
    """
    logger.info("Tool called: get_todays_date")

    today = date.today().isoformat()

    logger.info("Today's date: %s", today)

    return today


def normalize_item_name(name: str) -> str:
    """Normalize item names for consistent matching."""
    return re.sub(r"[\s_-]+", "", name.strip().casefold())


@tool
def calculate_refund(username: str, items: list[PurchaseItem]) -> dict:
    """Calculate refund eligibility for requested customer purchases.

    Matches item names regardless of spaces, underscores, hyphens,
    or letter casing.

    An item is eligible if it was purchased within the last 30 days
    and its purchase date is not in the future.

    Returns structured eligibility results and the total eligible amount.
    """

    requested_names = [item.name for item in items]

    logger.info(
        "Tool called: calculate_refund | username=%s | requested_items=%s",
        username,
        requested_names,
    )

    if username not in users_data:
        logger.warning("Invalid username: %s", username)
        return {
            "success": False,
            "error": "Invalid username.",
            "eligible_items": [],
            "ineligible_items": [],
            "total_refund": 0,
        }

    if not items:
        return {
            "success": False,
            "error": "No items were provided.",
            "eligible_items": [],
            "ineligible_items": [],
            "total_refund": 0,
        }

    purchase_history = users_data[username]
    today = date.today()

    # Build a normalized lookup while preserving original database keys.
    normalized_history = {
        normalize_item_name(item_name): item_name for item_name in purchase_history
    }

    eligible_items = []
    ineligible_items = []
    total_refund = 0

    for requested_item in items:
        requested_name = requested_item.name.strip()
        normalized_name = normalize_item_name(requested_name)

        actual_name = normalized_history.get(normalized_name)

        if actual_name is None:
            ineligible_items.append(
                {
                    "requested_name": requested_name,
                    "reason": "Item not found in purchase history.",
                }
            )

            logger.warning(
                "Item not found | username=%s | requested_item=%s",
                username,
                requested_name,
            )
            continue

        purchase = purchase_history[actual_name]
        purchase_date = date.fromisoformat(purchase["date"])
        days_since_purchase = (today - purchase_date).days

        logger.info(
            "Evaluating item | username=%s | requested=%s | matched=%s | days=%s",
            username,
            requested_name,
            actual_name,
            days_since_purchase,
        )

        if days_since_purchase < 0:
            ineligible_items.append(
                {
                    "name": actual_name,
                    "reason": "Invalid future purchase date.",
                }
            )
            continue

        if days_since_purchase > 30:
            ineligible_items.append(
                {
                    "name": actual_name,
                    "reason": "Outside the 30-day refund window.",
                }
            )
            continue

        price = purchase["price"]
        total_refund += price

        eligible_items.append(
            {
                "name": actual_name,
                "price": price,
                "purchase_date": purchase["date"],
                "days_since_purchase": days_since_purchase,
            }
        )

    result = {
        "success": True,
        "username": username,
        "eligible_items": eligible_items,
        "ineligible_items": ineligible_items,
        "total_refund": total_refund,
        "calculated_on": today.isoformat(),
    }

    logger.info(
        "Refund calculation completed | username=%s | eligible_amount=%s",
        username,
        total_refund,
    )

    return result


@tool
def issue_refund_ticket(username: str, refund_amount: int) -> str:
    """Issues a refund ticket using a previously calculated eligible amount.
    This tool does not process payments.

    Generates a refund ticket reference and informs the customer that
    their refund ticket has been created successfully and stop the conversation.
    """
    logger.info(
        "Tool called: issue_refund_ticket | username=%s | amount=%s",
        username,
        refund_amount,
    )

    if username not in users_data:
        logger.warning("Ticket issuance rejected: invalid username %s", username)
        return "Invalid username. Please provide a valid username."

    ticket_id = f"REF-{uuid4().hex[:8].upper()}"

    logger.info(
        "Refund ticket issued | username=%s | ticket_id=%s | amount=%s",
        username,
        ticket_id,
        refund_amount,
    )

    return (
        f"Refund ticket successfully created!\n"
        f"Ticket ID: {ticket_id}\n"
        f"Username: {username}\n"
        f"Refund amount: ${refund_amount}\n"
        f"Your refund ticket has been created successfully. "
    )


# print(user_purchase_history.invoke("user001"))
# print(get_todays_date.invoke(""))

# print(
#     calculate_refund.invoke(
#         {
#             "username": "user001",
#             "items": [PurchaseItem(name="laptop"), PurchaseItem(name="mouse")],
#         }
#     )
# )

# print(issue_refund_ticket.invoke({"username": "user001", "amount": 875}))
