
import factory
from factory.fuzzy import FuzzyInteger

from app.models import Order


class OrderFactory(factory.Factory):
    class Meta:
        model = Order

    item_name = factory.Faker("word")
    quantity = FuzzyInteger(1, 10)
