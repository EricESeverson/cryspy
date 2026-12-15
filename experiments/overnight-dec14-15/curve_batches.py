"""Bounded-memory EC search with one inverse per block of affine additions."""

from math import isqrt


def progression(start, step, count, batch=512):
    """Yield coordinates of start + i*step in order, including infinity."""
    size = min(batch, count)
    p = start.p
    points = []
    value = start
    for _ in range(size):
        points.append((value.X,value.Y))
        value += step
    jump = size*step
    u,v = jump.X,jump.Y
    while count:
        yield from points[:count]
        count -= min(count,size)
        if not count:
            return
        if u is None:
            continue
        # Advance all points by the same jump, sharing an inversion.
        product = 1
        prefixes = []
        for x,y in points:
            prefixes.append(product)
            if x is not None and x != u:
                product = product*(x-u) % p
        inverse = pow(product,-1,p)
        for i in range(size-1,-1,-1):
            x,y = points[i]
            if x is None:
                points[i] = u,v
            elif x == u:
                points[i] = (None,None) if y != v or v == 0 else ((2*jump).X,(2*jump).Y)
            else:
                slope = (y-v)*prefixes[i]*inverse % p
                inverse = inverse*(x-u) % p
                xx = (slope*slope-x-u) % p
                points[i] = xx,(slope*(u-xx)-v) % p


def search_batched(base, target, identity, combine, scale, key, bound, memory_limit):
    """Use x(P)=x(-P) to search a signed window on each giant step."""
    width = min(memory_limit,isqrt(bound-1)+1)
    table = {}
    for j,(x,y) in enumerate(progression(identity,base,width)):
        table.setdefault(x,(j,y))
    stride = 2*width-1
    count = (bound+width-2)//stride+1
    for i,(x,y) in enumerate(progression(target,scale(base,-stride),count)):
        hit = table.get(x)
        if hit is None:
            continue
        j,positive_y = hit
        result = i*stride + (j if y == positive_y else -j)
        if 0 <= result < bound and scale(base,result)==target:
            return result,len(table),i+1
    # Small-order points can alias signed offsets at the ends of the interval.
    from run_walk import search
    return search(base,target,identity,combine,scale,key,bound,memory_limit)
