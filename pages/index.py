"""Root address '/': shows the same page as /overview-education-offers, so the short address and old links keep
working. Hidden from the navigation bar (nav=False, read by app.navbar()).

home is imported inside layout() on purpose: Dash loads every module of pages/ itself at start-up, and importing
pages.home here at import time could make Dash load it a second time (duplicate callbacks).
"""

import dash

from components.ui import APP_SHORT

dash.register_page(
    __name__,
    path="/",
    name="Overview education offers",
    order=0,
    title=f"Overview education offers · {APP_SHORT}",
    nav=False,
)


def layout(**query):
    from pages import home

    return home.layout(**query)
