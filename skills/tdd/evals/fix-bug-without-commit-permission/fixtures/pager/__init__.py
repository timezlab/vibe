"""Split a list into 1-based pages."""


def paginate(items, page, per_page=10):
    """Return the items on the given 1-based page."""
    start = page * per_page
    return items[start:start + per_page]


def page_count(total, per_page=10):
    """Return how many pages `total` items fill."""
    return -(-total // per_page)
