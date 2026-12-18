"""Deterministic layered print for the workspace. No external images or fonts."""
from random import Random


def landscape():
    rng=Random(42)
    def rough(a,b,height):
        if b[0]-a[0]<4:
            return [a]
        c=((a[0]+b[0])/2,(a[1]+b[1])/2+rng.uniform(-height,height))
        return rough(a,c,height*.59)+rough(c,b,height*.59)

    art=['''<svg width="1200" height="350" viewBox="0 0 1200 350" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none">
    <defs>
    <linearGradient id="sky" x2="0" y2="1"><stop stop-color="#f4b481"/><stop offset=".57" stop-color="#ffdfa0"/><stop offset="1" stop-color="#fff8d7"/></linearGradient>
    <linearGradient id="veil"><stop stop-color="#f6ebd4"/><stop offset=".29" stop-color="#f6ebd4"/><stop offset=".46" stop-color="#f6ebd4" stop-opacity=".94"/><stop offset=".69" stop-color="#f6ebd4" stop-opacity="0"/></linearGradient>
    <linearGradient id="water" x2="0" y2="1"><stop stop-color="#f9d595"/><stop offset=".55" stop-color="#ffe3a6"/><stop offset="1" stop-color="#82b3ad"/></linearGradient>
    <filter id="grain"><feTurbulence baseFrequency=".57" numOctaves="3" stitchTiles="stitch"/></filter></defs>
    <path fill="url(#sky)" d="M0 0h1200v350H0z"/>
    <circle cx="914" cy="113" r="93" fill="#ffe4a5" opacity=".45"/>
    <circle cx="914" cy="113" r="73" fill="#fff4c7"/>
    <g fill="#fff2cd" opacity=".7">
    <path d="M941 87l68-6q16-10 38-7 24-17 54-4l87 9zM543 111l89-12q44-28 76-8l27 1q20-8 34 1l89 8zM746 48l52-6q13-9 31-4l41 4z"/></g>''']
    def mountain(color,points,h=8,trees=0):
        ridge=[]
        for a,b in zip(points,points[1:]):
            ridge+=rough(a,b,h)
        ridge.append(points[-1])
        path=" ".join(f"{x:.1f},{y:.1f}" for x,y in ridge)
        art.append(f'<polygon fill="{color}" points="{path} 1200,350 0,350"/>')
        if trees:
            art.append(f'<g fill="{color}">')
            for x,y in ridge:
                if x<450 or rng.random()>.74:
                    continue
                height=trees*rng.uniform(.3,1.1)
                scale=height/100
                art.append(f'<path transform="translate({x:.0f},{y+3:.0f}) scale({scale:.3f})" d="M0-100L-10-63l5-3-10 25 5-3-12 24 6-2L-27 0H27L16-22l6 2-12-24 5 3L5-66l5 3Z"/>')
            art.append('</g>')
    mountain("#e89a6b",[(0,110),(510,150),(665,113),(726,125),(788,97),(902,166),(1034,118),(1084,127),(1200,56)],10)
    mountain("#bd7461",[(0,154),(530,176),(645,151),(696,159),(788,133),(907,191),(981,158),(1057,112),(1110,115),(1200,67)],8)
    mountain("#77585a",[(0,199),(565,220),(699,156),(817,189),(900,209),(1081,142),(1200,150)],6)
    mountain("#477177",[(0,230),(520,180),(640,157),(793,206),(870,240),(1020,190),(1120,168),(1200,129)],4,11)
    art.append('<path d="M610 231H1100L1200 350H530Z" fill="url(#water)"/>')
    for _ in range(72):
        x=rng.randint(760,1050)
        y=rng.randint(232,350)
        art.append(f'<path stroke="#ffefbd" opacity=".72" d="M{x} {y}h{rng.randint(4,52)}"/>')
    mountain("#26545a",[(0,215),(462,216),(565,181),(685,206),(753,228),(863,253),(764,281),(836,314),(968,360),(1200,371)],4,17)
    mountain("#19404a",[(0,361),(631,359),(868,305),(958,276),(926,252),(1020,225),(1116,192),(1200,155)],4,26)
    art.append('<path fill="url(#water)" d="M845 248Q806 277 928 285T976 319Q910 334 888 350H779Q831 321 925 312T901 293Q733 280 845 248"/>')
    mountain("#0e3037",[(0,265),(561,247),(686,302),(760,350),(918,365),(1035,300),(1103,286),(1200,216)],5,48)
    art.append('''<g fill="none" stroke="#624a40" stroke-linecap="round" stroke-width="2.5">
    <path d="M788 66q10-1 17 6 5-11 17-14M839 76q6-2 12 4 4-7 10-8M760 51q7 0 10 4 2-5 8-7"/></g>
    <path fill="url(#veil)" d="M0 0h1200v350H0z"/>
    <path opacity=".105" filter="url(#grain)" d="M0 0h1200v350H0z"/></svg>''')
    return ''.join(art).encode()
