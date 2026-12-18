"""Static facing and paving for the existing Valdris collision plan. Metres."""
from math import pi


def hall(m):
    # Front faces -Y. After -90 degrees of UE yaw the local X axis is west.
    b = m.block
    b("basalt", (0, 2.97, 2.10), (11.30, 5.90, 4.20))
    for row in range(14):
        count = 13 + row % 2
        w = 11.30 / count
        for j in range(count):
            x = (j - (count-1)/2)*w
            b("ashlar" if row > 1 else "shale", (x, .015, row*.30+.15),
              (w-.016,.105,.288), wear=.003)
    for x in (-5.45,-2.00,1.03,4.07,5.45):
        b("shale", (x,-.087,2.08),(.31,.25,4.16))
        for h in (.18,3.96):
            b("limestone",(x,-.105,h),(.47,.32,.32))
    for x,half,h in ((2.55,.97,2.37),(-3.45,.64,2.08)):
        b("basalt",(x,-.059,h/2),(2*half+.1,.04,h))
        m.arch(x,-.09,h,half,.235,.27,count=17)
        for sign in (-1,1):
            for i in range(7):
                b("limestone",(x+sign*(half+.117),-.10,(i+.5)*h/7),(.226,.264,h/7-.012))
            for i in range(4):
                b("oak",(x+sign*(.5+i)*half/4,-.085,h/2),(half/4-.012,.043,h-.04))
            for z in (.31,h-.35):
                b("iron",(x+sign*half*.55,-.137,z),(half*.9,.068,.107))
            b("bronze",(x+sign*.14,-.157,1.04),(.083,.116,.26))
        for j in range(-3,4):
            b("bronze",(x+j*half*.224,-.108,h),(.032,.06,half*max(.35,1-.08*j*j)))
    # Emblem above a divided transom, two long brass-edged crimson standards.
    for x in (.47,4.62):
        b("iron",(x,-.244,3.48),(.95,.082,.083))
        b("wood crimson",(x,-.23,2.34),(.79,.048,2.19))
        for side in (-1,1):
            b("bronze",(x+side*.355,-.267,2.34),(.035,.025,2.16))
            b("wood honey",(x+side*.105,-.28,2.5),(.072,.03,.58),side*.44)
        b("bronze",(x,-.274,2.21),(.44,.044,.066))
    for x in (-4.97,-1.17,-.38):
        b("basalt",(x,-.082,2.26),(.57,.08,1.25))
        b("wood honey",(x,-.129,2.26),(.46,.03,1.12))
        for k in (-1,0,1):
            b("iron",(x+.14*k,-.16,2.26),(.036,.037,1.11))
        b("oak",(x,-.14,1.62),(.71,.21,.093))
    for z,depth,mat in ((4.15,6.38,"limestone"),(4.36,6.58,"slate"),(4.51,6.26,"iron")):
        b(mat,(0,2.89,z),(11.62,depth,.17))
    # Tall, stepped skyline from the approach on the west.
    for i in range(6):
        b("ashlar",(2.55,.40,4.72+.22*i),(4.87-i*.76,1.02,.21))
    b("bronze",(2.55,-.147,5.09),(.74,.133,.74),pi/4)
    b("iron",(2.55,-.231,5.09),(.45,.052,.45),pi/4)


def descent(m):
    b = m.block
    b("basalt",(0,1.02,2.18),(4.7,2,4.36))
    for sign in (-1,1):
        for k in range(12):
            b("shale",(sign*1.76,-.094,.185+k*.37),(1.14,.31,.356),wear=.005)
        for k in range(6):
            b("ashlar",(sign*1.305,-.245,.20+k*.4),(.34,.208,.385),wear=.004)
        b("iron",(sign*1.83,-.279,1.90),(.20,.15,1.4))
        b("bronze",(sign*1.83,-.325,2.56),(.40,.19,.26))
    m.arch(0,-.19,2.40,1.13,.35,.315,19)
    m.arch(0,-.098,2.40,1.49,.23,.19,21)
    for k in range(-4,5):
        b("iron",(k*.239,-.022,1.21+(4-abs(k))*.101),(.064,.072,2.42+(4-abs(k))*.202))
    for z in (.28,1.72,2.25):
        b("bronze",(0,-.074,z),(2.31,.07,.087))
    for k in range(7):
        b("ashlar",((k-3)*.677,0,4.42),(.661,.73,.33))
        if k % 2 == 0:
            b("shale",((k-3)*.677,0,4.83),(.64,.61,.47))


def courtyard(m):
    # UE +X runs along Blender -Y. Flagstones stop just above the collision plane.
    b = m.block
    for row in range(36):
        y = row - 17.5
        n = 19 + row%2
        w = 26/n
        for j in range(n):
            x = (j-(n-1)/2)*w
            stone = m.rng.choice(("shale","shale","ashlar","shale"))
            b(stone,(x,y,-.044),(w-.016,.986,.094),wear=.003)
    # Narrow stone seams lead from the square to both destinations.
    for side in (-1,1):
        for j in range(27):
            b("limestone",(side*.89,j-13,-.032),(.144,.988,.094))
    for side in (-1,1):
        for k in range(30):
            y = (k-14.5)*1.2
            b("shale",(side*13,y,3.78),(.44,1.193,7.56))
            b("ashlar",(side*13,y,7.67),(.56,1.193,.22))
            if k%2 == 0:
                b("ashlar",(side*13,y,8.22),(.46,1.15,.87))
        for k in range(22):
            x = (k-10.5)*26/22
            b("shale",(x,side*18,3.78),(1.174,.44,7.56))
            b("ashlar",(x,side*18,7.67),(1.174,.56,.22))
            if k%2 == 0:
                b("ashlar",(x,side*18,8.22),(1.145,.46,.87))
