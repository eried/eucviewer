"""Turn the Barcelona routes into EUC Planet style CSV trips with simulated telemetry, bundled as demo.dbb."""
import json, math, os, random, zipfile, datetime as dt
HERE = os.path.dirname(__file__)
ROUTES = json.load(open(os.path.join(HERE, 'routes.json')))
OUT = os.path.join(HERE, 'trips')
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT): os.remove(os.path.join(OUT, f))
rnd = random.Random(42)

WHEELS = {
    'A': dict(brand='Begode', model='Master', name='Master-DEMO01', mac='02:00:00:DE:00:01', wh=2400, cells=32, vmax=75, odo=3120.0),
    'B': dict(brand='Leaperkim', model='Sherman S', name='ShermanS-DEMO02', mac='02:00:00:DE:00:02', wh=3600, cells=24, vmax=60, odo=1480.0),
}
CRUISE = {'seafront': 21, 'montjuic': 26, 'gaudi': 25, 'tibidabo': 30, 'commute': 27}
STOPS = {'seafront': 2200, 'montjuic': 1800, 'gaudi': 1100, 'tibidabo': 2000, 'commute': 1000}

def hav(a, b):
    R = 6371000.0
    la1, la2 = math.radians(a[1]), math.radians(b[1])
    dl, dp = math.radians(b[0] - a[0]), la2 - la1
    h = math.sin(dp / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))
def bearing(a, b):
    y = math.sin(math.radians(b[0] - a[0])) * math.cos(math.radians(b[1]))
    x = math.cos(math.radians(a[1])) * math.sin(math.radians(b[1])) - math.sin(math.radians(a[1])) * math.cos(math.radians(b[1])) * math.cos(math.radians(b[0] - a[0]))
    return math.degrees(math.atan2(y, x))

def prep(pts):
    s = [0.0]
    for a, b in zip(pts, pts[1:]): s.append(s[-1] + hav(a, b))
    # smooth altitude
    z = [p[2] for p in pts]
    zs = [sum(z[max(0, i - 4):i + 5]) / len(z[max(0, i - 4):i + 5]) for i in range(len(z))]
    # speed cap from turn sharpness over ~4 points (~30 m)
    cap = []
    for i in range(len(pts)):
        a, b = pts[max(0, i - 4)], pts[min(len(pts) - 1, i + 4)]
        m = pts[i]
        if a == m or m == b: cap.append(99); continue
        d = abs((bearing(m, b) - bearing(a, m) + 180) % 360 - 180)
        cap.append(99 if d < 40 else max(15, 52 - d * 0.28))
    return s, zs, cap

def at(s_arr, vals, s):
    lo, hi = 0, len(s_arr) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if s_arr[mid] <= s: lo = mid
        else: hi = mid
    t = 0 if s_arr[hi] == s_arr[lo] else (s - s_arr[lo]) / (s_arr[hi] - s_arr[lo])
    return lo, t

def ride(route, wheel, start, soc, ambient):
    pts = ROUTES[route]
    s_arr, zs, cap = prep(pts)
    total = s_arr[-1]
    W = WHEELS[wheel]
    cruise = CRUISE[route] * rnd.uniform(0.9, 1.12)
    stops = sorted(rnd.uniform(200, total - 200) for _ in range(int(total / STOPS[route])))
    rows, s, v, t, temp = [], 0.0, 0.0, 0, ambient + 4
    wait = 0
    m, g, crr, cda, rho, r = 105.0, 9.81, 0.016, 0.55, 1.2, 0.27
    odo0 = W['odo']
    burst = 0
    while s < total - 1:
        i, f = at(s_arr, zs, s)
        alt = zs[i] + (zs[min(i + 1, len(zs) - 1)] - zs[i]) * f
        j, _ = at(s_arr, zs, min(total, s + 25))
        grade = (zs[j] - alt) / max(1.0, s_arr[j] - s)
        grade = max(-0.2, min(0.2, grade))
        # target speed: cruise, slower uphill, capped in turns, the odd burst on long straights
        if burst <= 0 and rnd.random() < 0.004: burst = rnd.randint(8, 20)
        target = cruise * (1 - max(0, grade) * 1.8) + (14 if burst > 0 else 0)
        burst -= 1
        ahead = min(cap[k] for k in range(i, min(len(cap), i + 4)))
        target = min(target, ahead, W['vmax'] - 8)
        if stops and 0 < stops[0] - s < 25: target = min(target, max(0, (stops[0] - s) * 0.8))
        if stops and s >= stops[0] - 2 and wait == 0 and v < 2: wait = rnd.randint(8, 45); stops.pop(0)
        if wait > 0: target = 0; wait -= 1
        if s > total - 40: target = min(target, max(3, (total - s) * 0.6))
        vt = target / 3.6
        a = max(-2.0, min(1.1, (vt - v) * 0.35)) + rnd.gauss(0, 0.04)
        if wait > 0: a, v = 0, 0.0
        v = max(0.0, v + a)
        s += v
        lon = pts[i][0] + (pts[min(i + 1, len(pts) - 1)][0] - pts[i][0]) * f
        lat = pts[i][1] + (pts[min(i + 1, len(pts) - 1)][1] - pts[i][1]) * f
        force = m * g * (crr + grade) + 0.5 * rho * cda * v * v + m * a
        if v < 0.3: force = 0
        mech = force * v
        pbat = mech / 0.86 if mech > 0 else mech * 0.62
        pbat += 35  # controller, lights
        soc -= pbat / 3600 / W['wh']
        ocv = W['cells'] * (3.35 + 0.82 * soc + 0.03 * math.sin(soc * 6))
        cur = pbat / ocv
        volt = ocv - cur * 0.09
        temp += (cur * cur * 0.0009 - (temp - ambient) * 0.004)
        torque = force * r
        phase = torque * 1.35 + (2 if v > 0.3 else 0)
        kmh = v * 3.6
        pwm = 0 if kmh < 0.5 else min(95, kmh / (volt * 0.66) * 100 + abs(torque) * 0.12)
        when = start + dt.timedelta(seconds=t)
        rows.append([when.strftime('%Y-%m-%d %H:%M:%S.000'), round(kmh, 1), round(volt, 2), round(pwm, 1),
                     round(cur, 2), round(volt * cur, 1), round(max(0, soc) * 100), round(odo0 + s / 1000, 3),
                     round(temp, 1), round(lat + rnd.gauss(0, 0.000003), 6), round(lon + rnd.gauss(0, 0.000004), 6),
                     round(alt + rnd.gauss(0, 0.6), 1), round(max(0, kmh + rnd.gauss(0, 0.6)), 1), '', '', '',
                     round(torque, 1), round(phase, 1)])
        t += 1
    W['odo'] = odo0 + s / 1000 + rnd.uniform(0.2, 3)
    extra = ['wheel.name=' + W['name'], 'wheel.mac=' + W['mac'], 'wheel.brand=' + W['brand'], 'wheel.model=' + W['model']]
    head = 'Date,Speed,Voltage,PWM,Current,Power,Battery level,Total mileage,Temperature,Latitude,Longitude,Altitude,GPS speed,G-Force,G-Force X,G-Force Y,Torque,Phase current,Extra'
    lines = [head] + [','.join(str(x) for x in r) + ',' + (extra[k] if k < len(extra) else '') for k, r in enumerate(rows)]
    name = start.strftime('%Y-%m-%d_%H-%M-%S') + '.csv'
    open(os.path.join(OUT, name), 'w', newline='\n').write('\n'.join(lines) + '\n')
    return name, total / 1000, soc

# about 32 rides, August to late November, mostly evenings and weekends
day = dt.datetime(2026, 8, 2)
soc = {'A': 0.95, 'B': 0.98}
plan = []
while day < dt.datetime(2026, 11, 24):
    day += dt.timedelta(days=rnd.choice([2, 3, 3, 4, 5]))
    weekend = day.weekday() >= 5
    route = rnd.choice(['tibidabo', 'gaudi', 'montjuic']) if weekend else rnd.choice(['seafront', 'commute', 'montjuic', 'commute', 'seafront'])
    wheel = 'B' if route in ('tibidabo', 'gaudi') and rnd.random() < 0.6 else 'A'
    hour = rnd.choice([9, 10, 11, 16]) if weekend else rnd.choice([7, 18, 19, 20])
    start = day.replace(hour=hour, minute=rnd.randint(0, 59), second=rnd.randint(0, 59))
    doy = start.timetuple().tm_yday
    ambient = 17 + 9 * math.cos((doy - 213) / 365 * 2 * math.pi) + rnd.uniform(-2, 2)
    if soc[wheel] < 0.45 or rnd.random() < 0.5: soc[wheel] = rnd.uniform(0.88, 1.0)
    name, km, soc[wheel] = ride(route, wheel, start, soc[wheel], ambient)
    plan.append((name, route, wheel, round(km, 1), round(soc[wheel] * 100)))
last = dt.datetime(2026, 11, 29, 10, 12, 31)
soc['A'] = 0.97
name, km, soc['A'] = ride('tibidabo', 'A', last, soc['A'], 13.5)
plan.append((name, 'tibidabo', 'A', round(km, 1), round(soc['A'] * 100)))
for p in plan: print(*p)
with zipfile.ZipFile(os.path.join(HERE, '..', '..', 'static', 'demo', 'demo.dbb'), 'w', zipfile.ZIP_DEFLATED) as z:
    for name, *_ in plan: z.write(os.path.join(OUT, name), name)
print(len(plan), 'trips')
