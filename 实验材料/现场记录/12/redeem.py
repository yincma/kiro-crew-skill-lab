def amount_due(price, points):
    """Return the amount to pay after applying event points."""
    return max(price - max(points, 0), 0)
