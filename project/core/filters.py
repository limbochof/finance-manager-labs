from datetime import datetime

def date_filter(start_dt, end_dt):
    return lambda t: start_dt <= datetime.fromisoformat(t.date) <= end_dt


from core.domain import Category, Transaction

# --- Фильтры (замыкания) ---

def by_category(cat_id: str):

    return lambda t: t.cat_id == cat_id

def by_date_range(start: str, end: str):

    start_dt = datetime.fromisoformat(start)
    end_dt = datetime.fromisoformat(end)
    return lambda t: start_dt <= datetime.fromisoformat(t.date) <= end_dt

def by_amount_range(min_val: int, max_val: int):

    return lambda t: min_val <= t.amount <= max_val




def flatten_categories(cats: tuple[Category, ...], root: str) -> tuple[Category, ...]:

    result = tuple(c for c in cats if c.parent_id == root)
    for c in result:
        result += flatten_categories(cats, c.id)
    return result

def sum_expenses_recursive(cats: tuple[Category, ...], trans: tuple[Transaction, ...], root_id: str) -> int:

    subcats = flatten_categories(cats, root_id)
    cat_ids = {root_id, *[c.id for c in subcats]}
    return sum(t.amount for t in trans if t.cat_id in cat_ids and t.amount < 0)
