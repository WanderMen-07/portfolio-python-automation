# -*- coding: utf-8 -*-
"""
Демо: мониторинг курсов валют ЦБ РФ → Excel-отчёт с графиком динамики.
Источник: открытый API cbr-xml-daily.ru (данные ЦБ РФ).
Запуск: python currency_monitor.py
"""
import json
import time
import urllib.request
from datetime import date, timedelta

import openpyxl
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Font, PatternFill

WATCH = ["USD", "EUR", "CNY"]
DAYS = 30


def fetch(url: str, retries: int = 3):
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "demo-monitor"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            print(f"  попытка {attempt} не удалась: {e}")
            time.sleep(2 * attempt)
    return None


def main():
    end = date.today()
    start = end - timedelta(days=DAYS)
    url = (f"https://www.cbr-xml-daily.ru/archive/"
           f"{start:%Y/%m/%d}/daily_json.js")
    data = fetch(url)
    if not data:
        raise SystemExit("не удалось получить данные ЦБ")

    # Идём по архивным датам от старой к новой
    rows = []
    d = start
    while d <= end:
        ds = f"{d:%Y/%m/%d}"
        js = fetch(f"https://www.cbr-xml-daily.ru/archive/{ds}/daily_json.js")
        if js:
            v = js["Valute"]
            rows.append([d.isoformat()] +
                        [round(v[c]["Value"] / v[c]["Nominal"], 2)
                         if c in v else None for c in WATCH])
        d += timedelta(days=1)
        time.sleep(0.15)  # вежливая пауза

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Курсы"
    ws.append(["Дата"] + WATCH)
    hf, hfill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="4472C4")
    for c in ws[1]:
        c.font, c.fill = hf, hfill
    for r in rows:
        ws.append(r)
    ws.column_dimensions["A"].width = 12

    ch = LineChart()
    ch.title = f"Курсы ЦБ за {DAYS} дней"
    ch.height, ch.width = 10, 20
    ch.add_data(Reference(ws, min_col=2, max_col=1 + len(WATCH),
                          min_row=1, max_row=1 + len(rows)),
                titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=2, max_row=1 + len(rows)))
    ws.add_chart(ch, "F2")

    # Сводка
    ws2 = wb.create_sheet("Сводка")
    ws2.append(["Валюта", "Текущий", "Мин за период", "Макс за период", "Изменение, %"])
    for c in ws2[1]:
        c.font, c.fill = hf, hfill
    vals = {w: [r[i + 1] for r in rows if r[i + 1]] for i, w in enumerate(WATCH)}
    for i, w in enumerate(WATCH):
        v = vals[w]
        if v:
            ws2.append([w, v[-1], min(v), max(v),
                        round((v[-1] / v[0] - 1) * 100, 2)])
    ws2.column_dimensions["A"].width = 10

    out = "курсы_цб.xlsx"
    wb.save(out)
    print(f"Дней: {len(rows)} | последняя дата: {rows[-1][0]}")
    for w in WATCH:
        v = vals[w]
        if v:
            print(f"  {w}: {v[-1]} ₽ (мин {min(v)} / макс {max(v)})")
    print(f"→ {out}")


if __name__ == "__main__":
    main()
