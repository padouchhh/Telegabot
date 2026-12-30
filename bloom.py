# bloom.py — «5 апостол вайбкодит»: маленькая роза + выраженная чашечка
import math

WORD = "█▓▒░"                          # чёткие блоки для контуров
DURATION, DISSOLVE_AT = 15.0, 10.9
SWEEP = 2.3
SPIN_SPEED = 0.36
ROSE_SCALE = 0.66                      # бутон ещё меньше; стебель тот же
STEM_Y_ATTACH = -0.14

ROSE_LAYERS = [                        # k, rBase, rMax, yBase, len, curl, yDrop
    (7, 0.13, 0.78, -0.16, 0.70,  0.16, 0.24),
    (7, 0.10, 0.64, -0.06, 0.70,  0.09, 0.13),
    (6, 0.08, 0.49,  0.04, 0.66,  0.02, 0.04),
    (5, 0.06, 0.34,  0.11, 0.60, -0.06, 0.00),
    (5, 0.04, 0.21,  0.17, 0.52, -0.12, 0.00),
    (3, 0.03, 0.12,  0.21, 0.40, -0.16, 0.00),
]

STEM_RANGE = (-1.02, -0.14)
LEAVES = [
    (-0.52,  0.05,        0.82, 0.26),
    (-0.74, math.pi-0.12, 0.76, 0.24),
]

CALYX_COUNT = 5                        # выраженные листья по контуру розы
CALYX_LEN, CALYX_HW = 0.40, 0.17

T_STEM, D_STEM = 0.25, 1.45
T_LEAF, D_LEAF = 1.05, 1.25
T_ROSE, D_ROSE = 1.85, 2.50
T_CALYX, D_CALYX = 1.50, 1.60

LIGHT = (-0.34, 0.56, 0.75)
TAU = 2 * math.pi


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def stem_x(y):
    return 0.06 * math.sin((y + 0.6) * 2.4)


def rose_color(v):
    """Бордовый -> малиновый -> ярко-розовый -> нежно-розовый блик."""
    if v < 0.22:
        k = v / 0.22
        return (72 + 68 * k, 8 + 16 * k, 34 + 28 * k)
    if v < 0.52:
        k = (v - 0.22) / 0.30
        return (140 + 78 * k, 24 + 36 * k, 62 + 56 * k)
    if v < 0.80:
        k = (v - 0.52) / 0.28
        return (218 + 34 * k, 60 + 68 * k, 118 + 64 * k)
    k = (v - 0.80) / 0.20
    return (252 + 3 * k, 128 + 108 * k, 182 + 66 * k)


def leaf_color(v):
    """Тёмно-изумрудный -> зелёный -> мятный блик."""
    if v < 0.25:
        k = v / 0.25
        return (8 + 12 * k, 34 + 26 * k, 22 + 14 * k)
    if v < 0.55:
        k = (v - 0.25) / 0.30
        return (20 + 24 * k, 60 + 52 * k, 36 + 32 * k)
    if v < 0.82:
        k = (v - 0.55) / 0.27
        return (44 + 60 * k, 112 + 78 * k, 68 + 52 * k)
    k = (v - 0.82) / 0.18
    return (104 + 96 * k, 190 + 62 * k, 120 + 94 * k)


def render(screen, tc):
    # Стебель и его листья без изменений.
    # Чашелистики (5 листьев) появляются перед розой и обрамляют её контур:
    # роза масштабируется на ROSE_SCALE вокруг STEM_Y_ATTACH,
    # а чашелистики остаются в полном размере и выходят за силуэт бутона.
    calyx_g = ease((tc - T_CALYX) / D_CALYX)
    rose_g = ease((tc - T_ROSE) / D_ROSE)
    spin = SPIN_SPEED * tc
    ...


def dissolve(screen, tc, dt):
    # Динамичный вихревой разлёт с искрами.
    for p in screen.particles(start=DISSOLVE_AT, sweep=SWEEP):
        age = tc - p.born
        h1, h2 = p.rnd, (p.rnd * 3.7) % 1.0
        radial = 4 + 16 * min(1.4, p.dist / 38) + 8 * h1
        swirl = (16 + 14 * h2) * (1 if h1 > 0.5 else -1)
        rad_disp = radial * age + 0.5 * 10 * age * age
        tan_disp = swirl * age * (0.65 + 0.35 * math.sin(age * 2.6 + h1 * TAU))
        lift = (6 + 16 * h2) * age + 8 * age * age
        p.x += (p.nx * rad_disp - p.ny * tan_disp) * dt
        p.y += (p.ny * rad_disp + p.nx * tan_disp - lift) * dt
        p.fade(1.0 - smoothstep(0.10, 0.90, p.age / SWEEP))


def main():
    screen = Screen(title="5 апостол вайбкодит", width=480, height=854)
    typing = Typewriter("5 апостол вайбкодит", start=0.35, delay=0.14)
    while screen.open:
        t, dt = screen.time, screen.dt
        screen.title(typing.text(t))        # печатающаяся строка с курсором |
        tc = t % DURATION
        if tc < DISSOLVE_AT:
            render(screen, tc)
        else:
            dissolve(screen, tc, dt)
        screen.flip(fps=60)


if __name__ == "__main__":
    main()
