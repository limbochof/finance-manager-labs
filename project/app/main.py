import sys
import os
import streamlit as st
import pandas as pd
from datetime import datetime

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.transforms import load_seed, account_balance
from core.filters import by_category, by_date_range, by_amount_range, sum_expenses_recursive
from core.memo import forecast_expenses, measure_time
from core.domain import Account, Transaction

data_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../data/seed.json"))
accounts, categories, transactions, budgets = load_seed(data_path)

st.sidebar.title("Меню")
menu = st.sidebar.radio(
    "Выберите раздел:",
    ["Overview", "Functional Core", "Reports", "Finance Control"]
)

def compute_account_balances(accounts: tuple[Account, ...], transactions: tuple[Transaction, ...]) -> pd.DataFrame:
    """Возвращает таблицу с текущими балансами аккаунтов"""
    acc_df = pd.DataFrame([{
        "ID": a.id,
        "Название": a.name,
        "Валюта": a.currency,
        "Начальный баланс": a.balance
    } for a in accounts])

    if transactions:
        tx_df = pd.DataFrame([{
            "account_id": t.account_id,
            "amount": t.amount
        } for t in transactions])
        tx_sums = tx_df.groupby("account_id", as_index=False)["amount"].sum()
        tx_sums.rename(columns={"account_id": "ID", "amount": "Сумма транзакций"}, inplace=True)
        acc_df = acc_df.merge(tx_sums, on="ID", how="left")
    else:
        acc_df["Сумма транзакций"] = 0.0

    acc_df["Сумма транзакций"] = acc_df["Сумма транзакций"].fillna(0)
    acc_df["Текущий баланс"] = acc_df["Начальный баланс"] + acc_df["Сумма транзакций"]
    return acc_df

if menu == "Overview":
    st.title("💰 Финансовый менеджер ")
    st.write(f"Счета: {len(accounts)}")
    st.write(f"Категории: {len(categories)}")
    st.write(f"Транзакции: {len(transactions)}")

    total_balance = sum(account_balance(transactions, acc.id) for acc in accounts)
    st.metric("Суммарный баланс", f"{total_balance:.2f} ₸")

    st.subheader("Балансы аккаунтов")
    balances_df = compute_account_balances(accounts, transactions)
    st.dataframe(balances_df.style.format({
        "Начальный баланс": "{:,.2f}",
        "Сумма транзакций": "{:,.2f}",
        "Текущий баланс": "{:,.2f}"
    }), use_container_width=True)

elif menu == "Functional Core":
    st.title("🧠 Фильтры и рекурсия")

    cat_id = st.selectbox("Категория", [f"{c.id} — {c.name}" for c in categories])
    start = st.date_input("Дата начала", value=None)
    end = st.date_input("Дата конца", value=None)
    min_amt = st.number_input("Минимальная сумма", value=0)
    max_amt = st.number_input("Максимальная сумма", value=100000)


    cat_filter = by_category(cat_id.split(" — ")[0])
    date_filter = by_date_range(start.isoformat() if start else "2000-01-01",
                                end.isoformat() if end else "2100-01-01")
    amt_filter = by_amount_range(min_amt, max_amt)

    filtered = tuple(filter(lambda t: cat_filter(t) and date_filter(t) and amt_filter(t), transactions))
    st.write(f"Найдено транзакций: {len(filtered)}")

    st.dataframe(pd.DataFrame([{
        "ID": t.id,
        "Категория": t.cat_id,
        "Счёт": t.account_id,
        "Сумма": t.amount,
        "Дата": t.date
    } for t in filtered]))

    if st.button("Посчитать расходы по подкатегориям"):
        total = sum_expenses_recursive(categories, transactions, cat_id.split(" — ")[0])
        st.success(f"Общие расходы (с подкатегориями): {total:.2f} ₸")

elif menu == "Reports":
    st.title("📊 Прогноз расходов (мемоизация)")

    cat_id = st.selectbox(
        "Выберите категорию для прогноза",
        [f"{c.id} — {c.name}" for c in categories]
    )
    cat_id = cat_id.split(" — ")[0]
    period = st.slider("Периодов для усреднения", 1, 10, 5)

    if st.button("🔮 Рассчитать прогноз"):
        forecast_expenses.cache_clear()

        result_uncached, t1 = measure_time(forecast_expenses, cat_id, tuple(transactions), period)
        result_cached, t2 = measure_time(forecast_expenses, cat_id, tuple(transactions), period)

        trans_in_cat = [t for t in transactions if t.cat_id == cat_id and t.amount < 0]
        count_trans = len(trans_in_cat)
        total_expenses = sum(t.amount for t in trans_in_cat)
        avg_expense = total_expenses / count_trans if count_trans > 0 else 0

        st.subheader("📊 Отчёт по категории")
        st.write(f"📦 Количество транзакций: **{count_trans}**")
        st.write(f"💸 Общие расходы: **{total_expenses:.2f} ₸**")
        st.write(f"📉 Средний расход: **{avg_expense:.2f} ₸**")
        st.write("---")

        st.write(f"⏱️ Без кэша: {t1:.2f} ms")
        st.write(f"⚡ С кэшем: {t2:.2f} ms")
        st.success(f"📈 Прогноз расходов для категории '{cat_id}': **{result_cached:.2f} ₸**")
# -------------------- ЛАБА 4 --------------------
# -------------------- ЛАБА 4 --------------------
elif menu == "Finance Control":
    st.title("💵 Управление финансами — Лаба 4")

    st.subheader("Добавить новую транзакцию")

    acc_id = st.selectbox("Счёт", [a.id + " — " + a.name for a in accounts])
    cat_id = st.selectbox("Категория", [c.id + " — " + c.name for c in categories])
    amount = st.number_input("Сумма (₸)", step=100.0)
    date = st.date_input("Дата")

    if st.button("💾 Добавить транзакцию"):
        from core.domain import Transaction
        from core.transforms import add_transaction
        import json

        new_id = f"t{len(transactions) + 1}"
        acc_id = acc_id.split(" — ")[0]
        cat_id = cat_id.split(" — ")[0]

        new_tr = Transaction(id=new_id, cat_id=cat_id, account_id=acc_id, amount=amount, date=str(date))
        transactions = add_transaction(transactions, new_tr)

        # ✅ сохраняем в seed.json
        try:
            with open(data_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            data["transactions"].append({
                "id": new_tr.id,
                "cat_id": new_tr.cat_id,
                "account_id": new_tr.account_id,
                "amount": new_tr.amount,
                "date": new_tr.date
            })

            with open(data_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)

            st.success(f"✅ Транзакция {new_tr.id} добавлена и сохранена!")

            # 🔁 обновляем страницу
            st.rerun()

        except Exception as e:
            st.error(f"Ошибка при сохранении: {e}")

    st.subheader("📋 Список всех транзакций")
    st.dataframe([t.__dict__ for t in transactions])

    total_balance = sum(account_balance(transactions, acc.id) for acc in accounts)
    st.metric("💰 Текущий суммарный баланс", f"{total_balance} ₸")
