"""
Selectores para la app shipping.
"""


from .models import Shipment






def get_shipment_by_id(shipment_id: str) -> Shipment | None:
    try:
        return Shipment.objects.select_related("order").get(id=shipment_id)
    except Shipment.DoesNotExist:
        return None


