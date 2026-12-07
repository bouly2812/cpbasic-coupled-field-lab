import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK_DIR = HERE / "_work"


def find_cpbasic_root() -> Path:
    candidates = [
        HERE.parent / "CPBasic",
        HERE / "CPBasic",
        HERE.parent,
    ]
    for cand in candidates:
        if (cand / "src" / "interpreter.py").exists() and (cand / "limen_hysteresis_window.json").exists():
            return cand
    raise FileNotFoundError(
        "Konnte weder 'src/interpreter.py' noch 'limen_hysteresis_window.json' im erwarteten CPBasic-Pfad finden."
    )


CPBASIC_ROOT = find_cpbasic_root()
INTERPRETER = CPBASIC_ROOT / "src" / "interpreter.py"
HYSTERESIS_FILE = CPBASIC_ROOT / "limen_hysteresis_window.json"


def build_single_step_cpb(
    tag: str,
    off_diag: float,
    hub_val: float,
    siphon_rate: float,
    weich: float,
    rueck: float,
    init_kern: list[float],
    init_reso: list[float],
    init_speicher: list[float],
    schock_hub: float = 0.0,
) -> str:
    kern_inits = " : ".join(f"LET KERN({i}) = {init_kern[i]:.8f}" for i in range(16))
    reso_inits = " : ".join(f"LET RESO({i}) = {init_reso[i]:.8f}" for i in range(16))
    speicher_inits = " : ".join(f"LET SPEICHER({i}) = {init_speicher[i]:.8f}" for i in range(16))
    schock_line = f"115 LET KERN(0) = KERN(0) + {schock_hub}\n" if schock_hub != 0.0 else ""
    import_path = HYSTERESIS_FILE.as_posix()

    return f"""10 REM CPBasic v3.2 - Einzeltakt {tag}
20 DIM KERN(16), RESO(16), SPEICHER(16), AUSBREITUNG(16), KOPPEL(16, 16)
30 LET KAPPA = 0.44 : LET DAMP = 0.11 : LET DT = 0.06 : LET FEED_AMP = 0.055 : LET FEED_FREQ = 0.40 : LET SIPHON_RATE = {siphon_rate} : LET UNTEN_SCHWELLE = 0.28 : LET OBEN_SCHWELLE = 0.48 : LET C0 = 299792458 : LET ALPHA = 1.0
40 FOR I = 0 TO 15 : FOR J = 0 TO 15 : IF I = J THEN LET KOPPEL(I, J) = -0.10 ELSE LET KOPPEL(I, J) = {off_diag} : NEXT J : NEXT I
50 FOR K = 0 TO 15
60   IF K <> 0 THEN LET KOPPEL(0, K) = {hub_val}
70   IF K <> 0 THEN LET KOPPEL(K, 0) = {hub_val}
80 NEXT K
90 IMPORT "{import_path}"
100 {kern_inits} : {reso_inits} : {speicher_inits}
110 FEED KERN, FEED_AMP, "COS", FEED_FREQ
{schock_line}120 EVOLVE RESO, KERN, KOPPEL, DT
130 COHERE RESO, RESO, KAPPA, DAMP
140 SIPHON SPEICHER, RESO, SIPHON_RATE
150 FOR I = 0 TO 15 : LET AUSBREITUNG(I) = RESO(I) - KERN(I) : LET KERN(I) = (RESO(I) + {rueck} * SPEICHER(I)) / (1.0 + {weich} * SPEICHER(I)) : NEXT I
160 FOR I = 0 TO 15 : PRINT "K", I, KERN(I), "R", RESO(I), "S", SPEICHER(I) : NEXT I
170 END
"""


def parse_state(stdout: str) -> tuple[list[float], list[float], list[float]]:
    kern, reso, speicher = [0.0] * 16, [0.0] * 16, [0.0] * 16
    for line in stdout.splitlines():
        m = re.search(
            r"\bK\s+(\d+)\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+R\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+S\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)",
            line,
        )
        if m:
            idx = int(m.group(1))
            kern[idx] = float(m.group(2))
            reso[idx] = float(m.group(3))
            speicher[idx] = float(m.group(4))
    return kern, reso, speicher


def run_cpb(name: str, text: str) -> str:
    WORK_DIR.mkdir(exist_ok=True)
    path = WORK_DIR / f"_{name}.cpb"
    path.write_text(text, encoding="utf-8")
    res = subprocess.run(
        ["python", str(INTERPRETER), str(path)],
        cwd=str(CPBASIC_ROOT),
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip())
    return res.stdout


def simuliere_netz(
    n: int,
    takte: int,
    schock_t: int,
    schock_val: float,
    kanten: list[tuple[int, int, float]],
) -> list[tuple[float, float, float]]:
    k_list = [[0.0] * 16 for _ in range(n)]
    r_list = [[0.0] * 16 for _ in range(n)]
    s_list = [[0.0] * 16 for _ in range(n)]

    for t in range(1, takte + 1):
        for i in range(n):
            schock = schock_val if (i == 0 and t == schock_t) else 0.0
            k_list[i], r_list[i], s_list[i] = parse_state(
                run_cpb(
                    f"demo_cell_{i}",
                    build_single_step_cpb(
                        f"C{i}", 0.055, 0.10, 0.15, 0.010, 0.01, k_list[i], r_list[i], s_list[i], schock_hub=schock
                    ),
                )
            )

        deltas = [0.0] * n
        for a, b, w in kanten:
            d = w * (k_list[b][0] - k_list[a][0])
            deltas[a] += d
            deltas[b] -= d

        for i in range(n):
            k_list[i][0] += deltas[i]

    return [(sum(k_list[i]) / 16.0, k_list[i][0], sum(s_list[i]) / 16.0) for i in range(n)]


def zeige_ergebnis(titel: str, namen: list[str], werte: list[tuple[float, float, float]]) -> None:
    print(f"\n=== {titel} ===")
    for name, (k_mean, hub0, s_mean) in zip(namen, werte):
        print(f"  {name:<8} -> KERN_MEAN={k_mean:.6f} | HUB(0)={hub0:.6f} | SPEICHER_MEAN={s_mean:.4f}")


if __name__ == "__main__":
    print(f"Nutze Interpreter: {INTERPRETER}")

    res_2 = simuliere_netz(n=2, takte=24, schock_t=12, schock_val=3.0, kanten=[(0, 1, 0.05)])
    zeige_ergebnis("1. Zwei Zellen (Brücke 0.05, Schock A @ 12)", ["Zelle A", "Zelle B"], res_2)

    res_3 = simuliere_netz(n=3, takte=20, schock_t=10, schock_val=3.0, kanten=[(0, 1, 0.08), (0, 2, 0.02)])
    zeige_ergebnis("2. Drei Zellen ungleich (A-B=0.08, A-C=0.02)", ["Zelle A", "Zelle B", "Zelle C"], res_3)

    kanten_5 = [(0, 1, 0.12), (1, 2, 0.12), (2, 3, 0.12), (3, 4, 0.12), (0, 2, 0.04), (1, 3, 0.04)]
    res_5 = simuliere_netz(n=5, takte=20, schock_t=8, schock_val=4.0, kanten=kanten_5)
    zeige_ergebnis("3. Fünf-Zellen-Nachklang (Kette + Querbrücken)", [f"Zelle {i}" for i in range(5)], res_5)