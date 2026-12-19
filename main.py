import heapq
import os

MASK = 8191
INF = 1 << 60
SHIFT = 13


def solve(data):
    p = 0
    t = data[p]
    p += 1
    out = []
    push = heapq.heappush
    pop = heapq.heappop
    heapify = heapq.heapify
    append = out.append
    for _ in range(t):
        n = data[p]
        m = data[p + 1]
        s = data[p + 2]
        p += 3
        adj = [[] for _ in range(n)]
        hubs = data[p:p + s]
        p += s
        if m:
            it = iter(data[p:p + 3 * m])
            for u, v, w in zip(it, it, it):
                adj[u].append((w << SHIFT) | v)
            p += 3 * m
        dist = [INF] * n
        heap = []
        for h in hubs:
            if dist[h]:
                dist[h] = 0
                heap.append(h)
        heapify(heap)
        cnt = 0
        total = 0
        while heap:
            item = pop(heap)
            u = item & MASK
            d = item >> SHIFT
            if d != dist[u]:
                continue
            cnt += 1
            total += d
            for e in adj[u]:
                nd = d + (e >> SHIFT)
                v = e & MASK
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd << SHIFT) | v)
        append(f'{cnt} {total}')
    return '\n'.join(out) + '\n'


def main():
    path = None
    for name in os.listdir('/input'):
        if name.endswith('.in'):
            path = name
            break
    with open('/input/' + path, 'rb') as f:
        data = list(map(int, f.read().split()))
    res = solve(data)
    od = '/output'
    if not os.path.isdir(od):
        os.makedirs(od, exist_ok=True)
    with open(od + '/' + path[:-3] + '.out', 'w') as f:
        f.write(res)


main()
