# DATA SWAGA — код финальной презентации («Приоритет 2030»: масштаб или научная активность?)

Исходные данные: `Панель_вузы_Мониторинг_2018-2024.xlsx` (лежит двумя уровнями выше, только читается).
Python 3.10+, пакеты: `pandas numpy statsmodels scipy matplotlib openpyxl`.

## Как запустить
```
python 01_clean_data.py     # чистка → data/clean_panel.csv, results/funnel.csv, results/data_checks.txt
python 02_analysis.py       # индексы, основная модель и все проверки → results/*.csv
bash run_charts.sh          # все графики презентации → ../presentation/defense_pack/charts (PNG) и charts_svg (SVG)
```

## Что где (слайд → код → результат)
| Слайд | Что | Код | Результат |
|---|---|---|---|
| 3–6 | данные, воронка 4 070 → 2 975 строк, критерии отбора | `01_clean_data.py`; `../analysis/experiments/entry_criteria_check.py` | `results/funnel.csv`, `data_checks.txt` |
| 7–9 | индексы, динамика, штат и доля со степенью | `02_analysis.py` (раздел 1); `make_charts.py` | C07, C08 |
| 12 | модель, связь масштаба и науки | `02_analysis.py`; `make_scatter_scale_act.py` | `main_model.csv`, C20 |
| 13 | тренды до программы | `02_analysis.py` (раздел 2); `make_slide13.py` | `main_model.csv` |
| 14 | результат, натуральные единицы | `02_analysis.py`; `make_c14s.py`, `make_cards14.py`, `make_did_net.py`; `../analysis/experiments/natural_units.py` | `main_model.csv`, C14s, C12b |
| 15 | части индекса науки | `02_analysis.py` (раздел 3); `make_slide15.py`, `make_cards15_numbers.py` | `components.csv`, C15s |
| 16 | деньги: группы по грантам | `02_analysis.py` (раздел 5); `../analysis/experiments/grant_flags_build.py`; `make_slide16.py` | `money_groups.csv`, C16s |
| 17 | устойчивость (7 вариантов + без одного округа) | `02_analysis.py` (раздел 4); `make_slide17.py` | `robustness.csv`, `robustness_leave_one_district.csv`, C17s |
| П | «5–100», Дальний Восток, ведущие вузы | `../analysis/experiments/five100_transition.py`, `dfo_check.py`, `leading_check.py` | A1–A6 |

Графические скрипты (`make_*.py`) лежат в `../presentation/defense_pack/`.

## Главные договорённости
- Единица наблюдения — вуз × год; в модели — один вуз (изменение «после» минус «до»).
- Индексы = среднее z-оценок частей; z считаем относительно всех 425 вузов в 2018–2020 гг.
- Наука — до 2023 г. (РИНЦ-2024 занижен примерно на треть).
- Модель: Y = b₀ + b₁·участник + ε, МНК, ошибки HC1 (разность разностей в первых разностях).
