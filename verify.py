import glob, heapq, os, random, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(HERE, 'main.py')
EX = os.path.join(HERE, 'examples')

def prep_main(tmp):
    ind = os.path.join(tmp, 'in'); outd = os.path.join(tmp, 'out')
    os.makedirs(ind, exist_ok=True); os.makedirs(outd, exist_ok=True)
    src = open(MAIN).read().replace('/input', ind).replace('/output', outd)
    mp = os.path.join(tmp, 'main_t.py')
    open(mp, 'w').write(src)
    return mp, ind, outd

def run_case(tmp, ind, outd, inp_bytes, tag='case'):
    for f in glob.glob(ind + '/*'):
        os.remove(f)
    for f in glob.glob(outd + '/*'):
        os.remove(f)
    ip = os.path.join(ind, tag + '.in')
    open(ip, 'wb').write(inp_bytes)
    t = time.perf_counter()
    subprocess.run([sys.executable, mp], check=True, timeout=30)
    dt = time.perf_counter() - t
    op = os.path.join(outd, tag + '.out')
    return open(op, 'rb').read(), dt

def fmt_map(hubs, edges):
    lines = [f'{len(hubs) if False else 0}']  # placeholder replaced by caller
    return lines

def make_input(maps):
    out = [str(len(maps))]
    for n, hubs, edges in maps:
        out.append(f'{n} {len(edges)} {len(hubs)}')
        out.append(' '.join(map(str, hubs)))
        out.extend(f'{u} {v} {w}' for u, v, w in edges)
    return ('\n'.join(out) + '\n').encode()

def bellman(n, hubs, edges):
    INF = 10**30
    d = [INF] * n
    for h in hubs:
        d[h] = 0
    for _ in range(max(0, n - 1)):
        ch = False
        for u, v, w in edges:
            if d[u] < INF and d[u] + w < d[v]:
                d[v] = d[u] + w; ch = True
        if not ch:
            break
    r = [x for x in d if x < INF]
    return f'{len(r)} {sum(r)}'

def ref_dijkstra(n, hubs, edges):
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        adj[u].append((v, w))
    INF = 10**30
    d = [INF] * n; h = []
    for x in hubs:
        d[x] = 0; h.append((0, x))
    heapq.heapify(h)
    while h:
        du, u = heapq.heappop(h)
        if du != d[u]:
            continue
        for v, w in adj[u]:
            nd = du + w
            if nd < d[v]:
                d[v] = nd; heapq.heappush(h, (nd, v))
    r = [x for x in d if x < INF]
    return f'{len(r)} {sum(r)}'

def random_map(rng, maxn=8):
    n = rng.randint(1, maxn)
    if rng.random() < 0.05:
        m = 0
    else:
        m = rng.randint(0, n * 4)
    # S in [1, n] (spec says <=10; cap at 10 for spec, occasionally S=N<=maxn)
    smax = min(n, 10)
    s = n if rng.random() < 0.08 and n <= 10 else rng.randint(1, smax)
    hubs = rng.sample(range(n), s)
    edges = []
    for _ in range(m):
        u = rng.randrange(n); v = rng.randrange(n)
        r = rng.random()
        if r < 0.10:
            w = 0
        elif r < 0.20:
            u = v; w = rng.randint(0, 20)
        else:
            w = rng.randint(0, rng.choice([1, 3, 10, 1000, 10**6]))
        edges.append((u, v, w))
    return n, hubs, edges

def main():
    global mp
    errors = []
    report = []
    tmp = tempfile.mkdtemp(prefix='roadverify_')
    try:
        mp, ind, outd = prep_main(tmp)

        # 1) examples byte compare
        ins = sorted(glob.glob(os.path.join(EX, 'input', '*.in')) + glob.glob(os.path.join(EX, '*.in')))
        examples = []
        for ip in ins:
            stem = os.path.basename(ip)[:-3]
            ref = None
            for cand in (
                os.path.join(EX, 'reference', stem + '.out'),
                os.path.join(EX, 'reference', stem + '.ans'),
                os.path.join(EX, stem + '.out'),
                os.path.join(EX, stem + '.ans'),
            ):
                if os.path.exists(cand):
                    ref = cand; break
            examples.append((ip, ref))
        if not examples:
            errors.append('no example .in files found under examples/')
        for ip, ref in examples:
            data = open(ip, 'rb').read()
            got, dt = run_case(tmp, ind, outd, data, 'ex')
            if ref and os.path.exists(ref):
                exp = open(ref, 'rb').read()
                if got != exp:
                    errors.append(f'example mismatch {os.path.basename(ip)}')
                    report.append(f'example {os.path.basename(ip)}: MISMATCH ({dt:.3f}s)')
                else:
                    report.append(f'example {os.path.basename(ip)}: OK ({dt:.3f}s, {len(data)} bytes)')
            else:
                report.append(f'example {os.path.basename(ip)}: no reference found, ran ({dt:.3f}s)')

        # 2) random cross-check vs Bellman-Ford (>=500 maps)
        rng = random.Random(12345)
        maps = [random_map(rng) for _ in range(600)]
        inp = make_input(maps)
        got, dt = run_case(tmp, ind, outd, inp, 'rand')
        got_lines = got.decode().strip().split('\n') if got.strip() else []
        exp_lines = [bellman(*m) for m in maps]
        if got_lines != exp_lines:
            for i, (a, b) in enumerate(zip(got_lines, exp_lines)):
                if a != b:
                    errors.append(f'random map {i} mismatch: got {a!r} exp {b!r}')
                    break
            if len(got_lines) != len(exp_lines):
                errors.append(f'random output line count {len(got_lines)} != {len(exp_lines)}')
            report.append('random 600 maps: MISMATCH')
        else:
            report.append(f'random 600 maps vs Bellman-Ford: OK ({dt:.3f}s)')
        # extra targeted edge maps
        edge_maps = [
            (1, [0], []),
            (1, [0], [(0, 0, 0)]),
            (3, [0, 1, 2], [(0, 1, 0), (1, 2, 0)]),
            (4, [0], [(0, 1, 5), (0, 1, 2), (1, 2, 0), (2, 2, 1), (3, 0, 1)]),
            (5, [4], [(0, 1, 7)]),
            (2, [0, 1], [(0, 1, 10**6), (1, 0, 10**6)]),
        ]
        inp = make_input(edge_maps)
        got, dt = run_case(tmp, ind, outd, inp, 'edge')
        gl = got.decode().strip().split('\n') if got.strip() else []
        el = [bellman(*m) for m in edge_maps]
        if gl != el:
            errors.append(f'edge maps mismatch: {gl} vs {el}')
            report.append('targeted edge maps: MISMATCH')
        else:
            report.append('targeted edge maps: OK')

        # 3) stress ~80k roads across maps, one max-size
        def gen_stress(seed):
            r = random.Random(seed)
            maps = []
            # max-size map: N=5000, M=25000, S=10
            n = 5000; m = 25000; s = 10
            hubs = r.sample(range(n), s)
            edges = [(r.randrange(n), r.randrange(n), r.randint(0, 10**6)) for _ in range(m)]
            maps.append((n, hubs, edges))
            # remaining ~55k roads across 3 maps
            for nm, mm, sm in [(4000, 20000, 8), (3500, 18000, 6), (3000, 17000, 10)]:
                hubs = r.sample(range(nm), sm)
                edges = [(r.randrange(nm), r.randrange(nm), r.randint(0, 10**6)) for _ in range(mm)]
                maps.append((nm, hubs, edges))
            return maps
        smaps = gen_stress(999)
        total_roads = sum(len(m[2]) for m in smaps)
        sinp = make_input(smaps)
        got, _ = run_case(tmp, ind, outd, sinp, 'stress')
        exp = [ref_dijkstra(*m) for m in smaps]
        gl = got.decode().strip().split('\n') if got.strip() else []
        if gl != exp:
            errors.append('stress output mismatch vs reference dijkstra')
            report.append('stress: MISMATCH')
        else:
            # best of 5 timing using a dedicated single-map run loop with subprocess wall
            times = []
            for _ in range(5):
                _, dt = run_case(tmp, ind, outd, sinp, 'stress')
                times.append(dt)
            report.append(f'stress ({len(smaps)} maps, {total_roads} roads): OK, best {min(times):.4f}s, all {[round(x,3) for x in times]}')

        # 4) time all examples / practice file best of 5
        for ip, ref in examples:
            data = open(ip, 'rb').read()
            times = []
            for _ in range(5):
                _, dt = run_case(tmp, ind, outd, data, 'ex')
                times.append(dt)
            report.append(f'time {os.path.basename(ip)}: best {min(times):.4f}s')

        print('\n'.join(report))
        if errors:
            print('ERRORS:')
            for e in errors:
                print('  -', e)
            sys.exit(1)
        print('ALL CHECKS PASSED')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if __name__ == '__main__':
    main()
