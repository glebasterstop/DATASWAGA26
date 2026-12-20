"""ШАГ 2. Индексы, основная модель и все проверки для презентации. Запуск: python 02_analysis.py (после 01_clean_data.py)
Вход: data/clean_panel.csv, data/grant_flags_2021_2024.csv.  Выход: results/*.csv и вывод в консоль.
Модель везде одна: Y = b₀ + b₁·участник + ε, МНК, устойчивые ошибки HC1; Y — изменение индекса вуза
(среднее 2022–2024 минус среднее 2018–2020; наука — до 2023 г., т.к. РИНЦ-2024 занижен)."""
from pathlib import Path
import numpy as np, pandas as pd, statsmodels.formula.api as smf

HERE = Path(__file__).resolve().parent; RES = HERE / "results"
a = pd.read_csv(HERE / "data" / "clean_panel.csv")

# ---------- 1. Индексы: среднее z-оценок частей; z считаем относительно всех 425 вузов в 2018–2020 ----------
y23 = a.year <= 2023
PARTS = {
    "m_students": np.log(a.students),                                    # масштаб: число студентов (лог)
    "m_intl": a.SNGStudentsShare + a.foreignFarStudentsShare,            # доля иностранных студентов, %
    "m_income": np.log(a.uniIncomeAll),                                  # доход вуза (лог)
    "m_faculty": np.log(a.facultyTeaching),                              # численность ППС (лог)
    "d_pubs": np.log(a.RINZPapersPer100Faculty).where(y23),              # наука: публикации РИНЦ на 100 НПР (лог)
    "d_grants": a.grantsPer100Faculty.where(y23),                        # гранты на 100 НПР
    "d_phd": a.PhDFacultyTeachingShare.where(y23),                       # доля ППС со степенью, %
    "d_asp": np.log1p(a.aspStudentsPer100Students).where(y23),           # аспиранты на 100 студентов, ln(1+x)
    "d_tot": np.log(a.totalPublicationsPer100Faculty).where(y23),        # проверка: все публикации вместо РИНЦ
}
ref = a.year <= 2020
for k, s in PARTS.items(): a["z_" + k] = (s - s[ref].mean()) / s[ref].std()
a["scale"] = a[["z_m_students", "z_m_intl", "z_m_income", "z_m_faculty"]].mean(axis=1)
a["act"] = a[["z_d_pubs", "z_d_grants", "z_d_phd", "z_d_asp"]].mean(axis=1)
a["act_tot"] = a[["z_d_tot", "z_d_grants", "z_d_phd", "z_d_asp"]].mean(axis=1)

def chg(v, post, pre=(2018, 2019, 2020)):
    return a[a.year.isin(post)].groupby("ID")[v].mean() - a[a.year.isin(pre)].groupby("ID")[v].mean()
P24, P23 = (2022, 2023, 2024), (2022, 2023)
u = a.groupby("ID").agg(part=("part", "first"), wave=("wave", "first"), fd=("fedDistrict", "first"),
                        cap=("regionDummy", "first"), name=("VUZ_name", "first"))
u["d_scale"], u["p_scale"] = chg("scale", P24), chg("scale", (2020,), (2018,))
for v in ["act", "act_tot", "z_d_pubs", "z_d_grants", "z_d_phd", "z_d_asp"]:
    u["d_" + v], u["p_" + v] = chg(v, P23), chg(v, (2020,), (2018,))
u["lvl_scale"] = a[ref].groupby("ID").scale.mean(); u["lvl_act"] = a[ref].groupby("ID").act.mean()
u["stud20"] = a[a.year == 2020].groupby("ID").students.mean()
# «за вычетом прежнего темпа»: темп 2018→2020 (за 2 года) продлеваем линейно до середины периода «после»
# масштаб: от 2019 до 2023 = 4 года = 2 × темп; наука: от 2019 до 2022,5 = 3,5 года = 1,75 × темп
u["net_scale"] = u.d_scale - 2 * u.p_scale; u["net_act"] = u.d_act - 1.75 * u.p_act

def fit(y, d=u, f="{y} ~ part", x="part"):
    r = smf.ols(f.format(y=y), d.dropna(subset=[y])).fit(cov_type="HC1"); ci = r.conf_int().loc[x]
    return dict(b=r.params[x], lo=ci[0], hi=ci[1], p=r.pvalues[x], n=int(r.nobs), b0=r.params["Intercept"])

# ---------- 2. Основная модель, проверка трендов до программы, чистый эффект ----------
main = pd.DataFrame({k: fit(y) for k, y in [("Масштаб", "d_scale"), ("Научная активность", "d_act"),
        ("Масштаб: до программы 2018→2020", "p_scale"), ("Наука: до программы 2018→2020", "p_act"),
        ("Масштаб за вычетом прежнего темпа", "net_scale"), ("Наука за вычетом прежнего темпа", "net_act")]}).T
main.round(4).to_csv(RES / "main_model.csv")

# ---------- 3. Из чего разрыв в науке: та же модель по каждой части ----------
comp = pd.DataFrame({lab: fit("d_" + v) for lab, v in [("Доля ППС со степенью", "z_d_phd"), ("Аспиранты на 100 студентов", "z_d_asp"),
        ("Гранты на 100 НПР", "z_d_grants"), ("Публикации РИНЦ на 100 НПР", "z_d_pubs")]}).T
comp.round(4).to_csv(RES / "components.csv")

# ---------- 4. Устойчивость: 7 вариантов ----------
big = u.stud20 > u.stud20.median()
VAR = [("Основная модель", "d_scale", "d_act", u, "{y} ~ part", "{y} ~ part"),
       ("+ федеральный округ", "d_scale", "d_act", u, "{y} ~ part + C(fd)", "{y} ~ part + C(fd)"),
       ("Без столиц и их областей", "d_scale", "d_act", u[u.cap == 0], "{y} ~ part", "{y} ~ part"),
       ("Только крупные вузы", "d_scale", "d_act", u[big], "{y} ~ part", "{y} ~ part"),
       ("За вычетом прежнего темпа", "net_scale", "net_act", u, "{y} ~ part", "{y} ~ part"),
       ("+ стартовый уровень", "d_scale", "d_act", u, "{y} ~ part + lvl_scale", "{y} ~ part + lvl_act"),
       ("Все публикации вместо РИНЦ", "d_scale", "d_act_tot", u, "{y} ~ part", "{y} ~ part")]  # индекс масштаба РИНЦ не содержит
rob = pd.DataFrame([{"вариант": lab, "индекс": k, **fit(y, d, f)} for lab, ys, ya, d, fs, fa in VAR
                    for k, y, f in [("масштаб", ys, fs), ("наука", ya, fa)]])
rob.round(4).to_csv(RES / "robustness.csv", index=False)
loo = pd.DataFrame([{"без округа": fd, **fit("d_act", u[u.fd != fd])} for fd in sorted(u.fd.dropna().unique())])
loo.round(4).to_csv(RES / "robustness_leave_one_district.csv", index=False)

# ---------- 5. Деньги: участники по грантам 2021–2024 (официальные списки) ----------
g = pd.read_csv(HERE / "data" / "grant_flags_2021_2024.csv", index_col=0)
funded = g.index[g[["base_2021", "base_2023", "base_2024", "dv_2023"]].sum(axis=1) > 0]; spec = g.index[g.spec_2021 == 1]
u["g_spec"] = (u.part.eq(1) & u.index.isin(spec)).astype(int)
u["g_base"] = (u.part.eq(1) & u.index.isin(funded) & ~u.index.isin(spec)).astype(int)
u["g_none"] = (u.part.eq(1) & ~u.index.isin(funded)).astype(int)
money = []
for k, y in [("масштаб", "d_scale"), ("наука", "d_act")]:
    r = smf.ols(f"{y} ~ g_base + g_spec + g_none", u).fit(cov_type="HC1"); ci = r.conf_int()
    for t, lab in [("g_none", "без денег до 2024"), ("g_base", "только базовая часть"), ("g_spec", "база + спецчасть 2021")]:
        money.append(dict(индекс=k, группа=lab, n=int(u[t].sum()), b=r.params[t], lo=ci.loc[t, 0], hi=ci.loc[t, 1], p=r.pvalues[t]))
    money.append(dict(индекс=k, группа="получившие − не получившие", n=None,
                      b=(r.params.g_base * u.g_base.sum() + r.params.g_spec * u.g_spec.sum()) / (u.g_base.sum() + u.g_spec.sum()) - r.params.g_none,
                      lo=None, hi=None, p=float(r.t_test(f"{u.g_base.sum()}*g_base + {u.g_spec.sum()}*g_spec - {u.g_base.sum() + u.g_spec.sum()}*g_none = 0").pvalue)))
pd.DataFrame(money).round(4).to_csv(RES / "money_groups.csv", index=False)

# ---------- 6. Проверка к слайду чистки: 759 нулей в грантах (ноль может быть пропуском) → индекс науки без грантов ----------
a["act_nogr"] = a[["z_d_pubs", "z_d_phd", "z_d_asp"]].mean(axis=1)
u["d_act_nogr"], u["p_act_nogr"] = chg("act_nogr", P23), chg("act_nogr", (2020,), (2018,))
nogr = pd.DataFrame({"наука без грантов": fit("d_act_nogr"), "наука без грантов: до программы": fit("p_act_nogr")}).T
nogr.round(4).to_csv(RES / "check_without_grants.csv")
print("\nПРОВЕРКА БЕЗ ГРАНТОВ\n", nogr.round(3))

pd.set_option("display.width", 200)
for name, t in [("ОСНОВНАЯ МОДЕЛЬ", main), ("ЧАСТИ ИНДЕКСА НАУКИ", comp)]: print(f"\n{name}\n", t.round(3))
print("\nУСТОЙЧИВОСТЬ\n", rob.round(3).to_string(index=False))
print("\nБЕЗ ОДНОГО ОКРУГА (наука)\n", loo.round(3).to_string(index=False))
print("\nДЕНЬГИ\n", pd.DataFrame(money).round(3).to_string(index=False))
