from datetime import date
from . import db


def split_profit(profit, business=50, personal=40):
    """Split profit into whole-peso shares. Reserve gets the remainder.
    A loss is not split: it is taken fully from the business wallet."""
    if profit <= 0:
        return {"business": profit, "personal": 0, "reserve": 0}
    b = profit * business // 100
    p = profit * personal // 100
    return {"business": b, "personal": p, "reserve": profit - b - p}


class Watch(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    reference = db.Column(db.String(60), default="")
    buy_price = db.Column(db.Integer, nullable=False)
    buy_shipping = db.Column(db.Integer, nullable=False, default=0)
    repair_cost = db.Column(db.Integer, nullable=False, default=0)
    bought_on = db.Column(db.Date, nullable=False, default=date.today)
    sell_price = db.Column(db.Integer)
    sell_shipping = db.Column(db.Integer, nullable=False, default=0)
    sold_on = db.Column(db.Date)
    notes = db.Column(db.Text, default="")

    @property
    def landed_cost(self):
        return self.buy_price + self.buy_shipping + self.repair_cost

    @property
    def sold(self):
        return self.sell_price is not None

    @property
    def profit(self):
        if not self.sold:
            return None
        return self.sell_price - self.sell_shipping - self.landed_cost

    @property
    def days(self):
        end = self.sold_on or date.today()
        return (end - self.bought_on).days
