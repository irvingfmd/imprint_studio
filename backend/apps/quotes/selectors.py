"""
Selectores para la app quotes.
"""


from .models import Quote


def get_quote_by_id(quote_id: str) -> Quote | None:
    try:
        return Quote.objects.select_related("order__customer", "snapshot").get(id=quote_id, is_deleted=False)
    except Quote.DoesNotExist:
        return None




