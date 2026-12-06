# -*- coding: utf-8 -*-
"""
Демо: автоотчёт из сырых CSV-выгрузок (например, из CRM или 1С).
Считает сводку по менеджерам и месяцам, находит аномалии, строит Excel.
"""
import csv
import random
from datetime import date, timedelta

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill


def generate_demo_csv(path: str, n: int = 400):
    """Сырая выгрузка «продажи» как будто из CRM."""
    managers = ["Иванов", "Петрова", "Сидоров", "Кузнецов"]
    products = ["Наушники", "Клавиатура", "Монитор", "Веб-камера"]
    rows = []
    start = date(2026, 10, 1)
    for _ in range(n):
        d = start + timedelta(days=random.randint(0, 60))
        qty = random.choice([1, 1, 2, 3, 5, 20])  # 20 = аномалия
        price = random.choice([2500, 4900, 12900, 3900])
        rows.append([d.isoformat(), random.choice(managers),
                     random.choice(products), qty, qty * price])
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(
            [["date", "manager", "product", "qty", "amount"]] + rows)
    print(f"  сырые данные: {path} ({n} строк)")


def load(path: str):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_report(rows: list, path: str):
    by_manager, by_month = {}, {}
    for r in rows:
        m = r["manager"]
        amt = int(r["amount"])
        by_manager[m] = by_manager.get(m, 0) + amt
        month = r["date"][:7]
        by_month[month] = by_month.get(month, 0) + amt

    amounts = [int(r["amount"]) for r in rows]
    mean = sum(amounts) / len(amounts)
    anomalies = [r for r in rows if int(r["amount"]) > mean * 5]

    wb = Workbook()
    bold = Font(bold=True)
    fill = PatternFill("solid", fgColor="4472C4")

    ws = wb.active
    ws.title = "Сводка"
    ws.append(["Менеджер", "Выручка, ₽"])
    for m, amt in sorted(by_manager.items(), key=lambda x: -x[1]):
        ws.append([m, amt])
    for c in ws[1]:
        c.font, c.fill = bold, fill
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 14

    chart = BarChart()
    chart.title = "Выручка по менеджерам"
    chart.add_data(Reference(ws, min_col=2, min_row=1,
                             max_row=1 + len(by_manager)), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2,
                                   max_row=1 + len(by_manager)))
    ws.add_chart(chart, "D2")

    ws2 = wb.create_sheet("По месяцам")
    ws2.append(["Месяц", "Выручка, ₽", "Сделок"])
    counts = {}
    for r in rows:
        counts[r["date"][:7]] = counts.get(r["date"][:7], 0) + 1
    for month in sorted(by_month):
        ws2.append([month, by_month[month], counts[month]])
    for c in ws2[1]:
        c.font, c.fill = bold, fill

    ws3 = wb.create_sheet("Аномалии")
    ws3.append(["Дата", "Менеджер", "Товар", "Кол-во", "Сумма, ₽"])
    for r in anomalies:
        ws3.append([r["date"], r["manager"], r["product"],
                    int(r["qty"]), int(r["amount"])])
    for c in ws3[1]:
        c.font, c.fill = bold, fill
    ws3.append([])
    ws3.append([f"Порог аномалии: сумма > {mean*5:,.0f} ₽ "
                f"(средний чек {mean:,.0f} ₽)"])

    wb.save(path)
    print(f"  отчёт: {path} | аномалий: {len(anomalies)}")


if __name__ == "__main__":
    print("Генерируем демо-выгрузку и строим отчёт")
    generate_demo_csv("sales_raw.csv")
    build_report(load("sales_raw.csv"), "sales_report.xlsx")
