import io
import json
from core.domain import Transaction, Account
from core.transforms import add_transaction, account_balance


def test_add_transaction_creates_new_tuple():
    """Добавление транзакции не изменяет старый кортеж (иммутабельность)"""
    t1 = Transaction("t1", "food", "acc1", -1000, "2025-10-01")
    transactions = (t1,)
    t2 = Transaction("t2", "salary", "acc1", 5000, "2025-10-02")

    new_trans = add_transaction(transactions, t2)

    assert len(transactions) == 1      # старый остался прежним
    assert len(new_trans) == 2         # новый с добавленным элементом
    assert new_trans[-1].id == "t2"    # последний — новая транзакция


def test_account_balance_after_new_transaction():
    """Проверка корректного пересчёта баланса"""
    acc = Account("acc1", "Kaspi", 0, "₸")

    t1 = Transaction("t1", "salary", "acc1", 10000, "2025-10-01")
    t2 = Transaction("t2", "food", "acc1", -3000, "2025-10-02")
    transactions = (t1, t2)

    balance = account_balance(transactions, acc.id)
    assert balance == 7000              # 10000 - 3000 = 7000


def test_save_and_load_transaction(tmp_path):
    """Проверка сохранения новой транзакции в JSON"""
    file_path = tmp_path / "seed.json"
    initial_data = {
        "accounts": [],
        "categories": [],
        "transactions": [],
        "budgets": []
    }
    file_path.write_text(json.dumps(initial_data, ensure_ascii=False, indent=4), encoding="utf-8")

    # Добавляем транзакцию
    new_tr = Transaction("t3", "food", "acc1", -500, "2025-10-05")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    data["transactions"].append({
        "id": new_tr.id,
        "cat_id": new_tr.cat_id,
        "account_id": new_tr.account_id,
        "amount": new_tr.amount,
        "date": new_tr.date
    })

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

    # Проверяем, что запись добавилась
    saved = json.loads(file_path.read_text(encoding="utf-8"))
    assert len(saved["transactions"]) == 1
    assert saved["transactions"][0]["amount"] == -500
