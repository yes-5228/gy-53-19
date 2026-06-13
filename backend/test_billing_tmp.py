import sys
sys.path.insert(0, '.')
from app.services.billing import calculate_fee

tests = [
    ('白天2.5小时', '2025-01-15T10:00', '2025-01-15T12:30'),
    ('纯夜间6小时', '2025-01-15T23:00', '2025-01-16T05:00'),
    ('晚间跨昼夜', '2025-01-15T20:00', '2025-01-16T02:00'),
    ('24小时日封顶', '2025-01-15T10:00', '2025-01-16T10:00'),
    ('超短时免费', '2025-01-15T10:00', '2025-01-15T10:10'),
    ('刚超免费', '2025-01-15T10:00', '2025-01-15T10:20'),
]

all_ok = True
for name, entry, exit_t in tests:
    r = calculate_fee(entry, exit_t)
    sum_detail = r['day_amount'] + r['night_amount']
    match = abs(sum_detail - r['amount']) < 0.01
    if not match:
        all_ok = False
    status = '✅' if match else '❌'
    print(f'{name}:')
    print(f'  总额={r["amount"]}, 时长={r["duration_hours"]}h')
    print(f'  白天 {r["day_hours"]}h × {r["day_rate"]} = ¥{r["day_amount"]}')
    print(f'  夜间 {r["night_hours"]}h × {r["night_rate"]} = ¥{r["night_amount"]}')
    print(f'  明细合计 = ¥{sum_detail} {status}')
    print()

print('全部通过!' if all_ok else '存在不一致!')
