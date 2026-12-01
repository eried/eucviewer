"""Fetch road geometry (OSRM demo) and elevation (Open-Meteo) for demo rides in Barcelona."""
import json, urllib.request, os, math, time
OUT = os.path.join(os.path.dirname(__file__), 'routes.json')
UA = {'User-Agent': 'trip-viewer-demo/1.0'}
P = {
    'barceloneta': (2.1896, 41.3780), 'portolimpic': (2.1990, 41.3866), 'forum': (2.2215, 41.4105),
    'espanya': (2.1494, 41.3751), 'mnac': (2.1527, 41.3685), 'castell': (2.1660, 41.3636),
    'colom': (2.1777, 41.3758), 'ciutadella': (2.1873, 41.3881), 'sagrada': (2.1744, 41.4036),
    'guell': (2.1527, 41.4145), 'gracia': (2.1567, 41.4022), 'tibidabo': (2.1189, 41.4225),
    'diagonal': (2.1340, 41.3880), 'glories': (2.1872, 41.4036),
}
ROUTES = {
    'seafront': ['barceloneta', 'portolimpic', 'forum', 'portolimpic', 'barceloneta'],
    'montjuic': ['colom', 'espanya', 'mnac', 'castell', 'colom'],
    'gaudi': ['ciutadella', 'sagrada', 'guell', 'gracia', 'glories', 'ciutadella'],
    'tibidabo': ['glories', 'diagonal', 'tibidabo', 'gracia', 'glories'],
    'commute': ['gracia', 'sagrada', 'glories', 'forum'],
}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.loads(r.read().decode())
def hav(a, b):
    R = 6371000.0
    la1, la2 = math.radians(a[1]), math.radians(b[1])
    dl, dp = math.radians(b[0] - a[0]), la2 - la1
    h = math.sin(dp / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))
def densify(coords, step=8.0):
    out = [coords[0]]
    for a, b in zip(coords, coords[1:]):
        d = hav(a, b)
        n = max(1, int(d // step))
        for i in range(1, n + 1):
            t = i / n
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out
res = {}
for name, stops in ROUTES.items():
    pts = ';'.join('%.5f,%.5f' % P[s] for s in stops)
    j = get('https://routing.openstreetmap.de/routed-bike/route/v1/driving/%s?overview=full&geometries=geojson' % pts)
    coords = densify([tuple(c) for c in j['routes'][0]['geometry']['coordinates']])
    idx = list(range(0, len(coords), 10)) + [len(coords) - 1]
    samp = [coords[i] for i in idx]
    ez = []
    for i in range(0, len(samp), 100):
        chunk = samp[i:i + 100]
        url = 'https://api.open-meteo.com/v1/elevation?latitude=%s&longitude=%s' % (
            ','.join('%.5f' % c[1] for c in chunk), ','.join('%.5f' % c[0] for c in chunk))
        for attempt in range(6):
            try:
                ez += get(url)['elevation']; break
            except Exception as ex:
                print('retry', ex); time.sleep(10 * (attempt + 1))
        time.sleep(2)
    elev = []
    for k in range(len(idx) - 1):
        a, b = idx[k], idx[k + 1]
        for i in range(a, b):
            t = (i - a) / max(1, b - a)
            elev.append(ez[k] + (ez[k + 1] - ez[k]) * t)
    elev.append(ez[-1])
    res[name] = [[c[0], c[1], z] for c, z in zip(coords, elev)]
    print(name, len(coords), 'pts', round(sum(hav(a, b) for a, b in zip(coords, coords[1:])) / 1000, 1), 'km',
          'alt', min(elev), max(elev))
json.dump(res, open(OUT, 'w'))
