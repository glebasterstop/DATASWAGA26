"""ШАГ 1. Чистка данных: из панели Мониторинга 2018–2024 в рабочую выборку 425 вузов × 7 лет.
Исходный файл только читается и никогда не меняется. Запуск: python 01_clean_data.py
Выход: data/clean_panel.csv (2 975 строк), results/funnel.csv, results/data_checks.txt"""
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
XLSX = HERE.parents[1] / "Панель_вузы_Мониторинг_2018-2024.xlsx"
df = pd.read_excel(XLSX, sheet_name="panel")

steps = []
def step(name, what, d):
    steps.append(dict(этап=name, что_сделали=what, строк=len(d), вузов=d.ID.nunique()))
    return d

d = step("Входные данные", "панель организаторов, вуз × год, 2018–2024", df)
d = step("Филиалы", "убрали филиалы (filial = 1): у них пустые общие финансы; оставили головные вузы", d[d.filial == 0])
d = step("Покрытие по годам", "оставили вузы с данными за все 7 лет (balanced = 1)", d[d.balanced == 1])
d = step("Ведущие вузы", "убрали 23 ведущих вуза (leading = 1: 21 участник «5–100», МГУ, СПбГУ) — другая траектория", d[d.leading == 0])
both = d.groupby("ID").filter(lambda g: (g.priority2030_stage1.max() == 1) & (g.priority2030_stage2.max() == 1)).ID.unique()
d = step("Противоречивые флаги", f"убрали вуз с флагами обеих волн (ID {', '.join(map(str, both))}, Российский университет медицины)", d[~d.ID.isin(both)])

f = pd.DataFrame(steps)
f["удалено_строк"] = (-f.строк.diff()).fillna(0).astype(int)
f["удалено_вузов"] = (-f.вузов.diff()).fillna(0).astype(int)
f.to_csv(HERE / "results" / "funnel.csv", index=False, encoding="utf-8-sig")

# группы: участник «Приоритета 2030» (1 или 2 волна) и остальные
d["part"] = (d.priority2030 == 1).astype(int)
d["wave"] = np.select([d.priority2030_stage1 == 1, d.priority2030_stage2 == 1], [1, 2], 0)

# проверки целостности (ничего не удаляют)
IDX = ["students", "SNGStudentsShare", "foreignFarStudentsShare", "uniIncomeAll", "facultyTeaching",
       "RINZPapersPer100Faculty", "grantsPer100Faculty", "PhDFacultyTeachingShare", "aspStudentsPer100Students"]
shares = [c for c in d.columns if c.endswith("Share")]
chk = {
    "дубли вуз × год": int(d.duplicated(["ID", "year"]).sum()),
    "пустые ячейки в показателях индексов": int(d[IDX].isna().sum().sum()),
    "доли вне 0–100%": int(sum(((d[c] < 0) | (d[c] > 100)).sum() for c in shares)),
    "очных студентов больше, чем всего": int((d.offlineStudents > d.students).sum()),
    "средний балл ЕГЭ = 0 (считаем пропуском)": int((d.averageScore == 0).sum()),
    "гранты на 100 НПР = 0": int((d.grantsPer100Faculty == 0).sum()),
    "публикации РИНЦ на 100 НПР = 0": int((d.RINZPapersPer100Faculty == 0).sum()),
}
d.loc[d.averageScore == 0, "averageScore"] = np.nan

# крайние значения показателей «на 100»: обрезаем по 1-му и 99-му процентилю (строки сохраняем)
lines = []
for c in ["RINZPapersPer100Faculty", "grantsPer100Faculty", "aspStudentsPer100Students", "totalPublicationsPer100Faculty"]:
    lo, hi = d[c].quantile([.01, .99])
    lines.append(f"{c}: min {d[c].min():.1f} → {lo:.1f}, max {d[c].max():.1f} → {hi:.1f}; "
                 f"обрезано снизу {(d[c] < lo).sum()}, сверху {(d[c] > hi).sum()} строк")
    d[c] = d[c].clip(lo, hi)

keep = ["ID", "VUZ_name", "year", "region", "fedDistrict", "regionDummy", "part", "wave",
        "priority2030", "priority2030_stage1", "priority2030_stage2"] + IDX + \
       ["offlineStudents", "totalPublicationsPer100Faculty", "averageScore", "averageScorePay", "facultyYoungShare", "uniIncomeOutBudgetShare"]
d[[c for c in keep if c in d.columns]].to_csv(HERE / "data" / "clean_panel.csv", index=False, encoding="utf-8-sig")

with open(HERE / "results" / "data_checks.txt", "w", encoding="utf-8") as fh:
    fh.write(f.to_string(index=False) + "\n\nПроверки:\n" + "\n".join(f"  {k}: {v}" for k, v in chk.items()) +
             "\n\nОбрезка по 1-му и 99-му процентилю:\n" + "\n".join("  " + l for l in lines) +
             f"\n\nИтог: {len(d)} строк, {d.ID.nunique()} вузов; участников {d[d.part == 1].ID.nunique()} "
             f"(1 волна {d[d.wave == 1].ID.nunique()}, 2 волна {d[d.wave == 2].ID.nunique()}), остальных {d[d.part == 0].ID.nunique()}\n")
print(open(HERE / "results" / "data_checks.txt", encoding="utf-8").read())
