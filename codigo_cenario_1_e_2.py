
from pulp import (LpProblem, LpMinimize, LpVariable, lpSum,
                  LpStatus, value, PULP_CBC_CMD)
import csv
import os

# ══════════════════════════════════════════════════════════════════════════════
# SEÇÃO 1
# ══════════════════════════════════════════════════════════════════════════════

municipios = [
    "Aral Moreira",
    "Caarapó",
    "Dourados",
    "Maracaju",
    "Naviraí",
    "Ponta Porã",
    "São Gabriel do Oeste",
    "Sidrolândia",
]

# ══════════════════════════════════════════════════════════════════════════════
# SEÇÃO 2
# ══════════════════════════════════════════════════════════════════════════════

oferta = {
    "Aral Moreira":           96393,
    "Caarapó":               108972,
    "Dourados":              188801,
    "Maracaju":              319597,
    "Naviraí":                79348,
    "Ponta Porã":            201497,
    "São Gabriel do Oeste":  117590,
    "Sidrolândia":           198900,
}

# ══════════════════════════════════════════════════════════════════════════════
# SEÇÃO 3
# ══════════════════════════════════════════════════════════════════════════════

volume_exportado_ms_paranagua_2023 = 1311098   # <- preencher (mil t)

demanda_porto = volume_exportado_ms_paranagua_2023

# ══════════════════════════════════════════════════════════════════════════════
# SEÇÃO 4
# ══════════════════════════════════════════════════════════════════════════════

tarifa_portuaria = 3.37   #(R$/t)

# ── ROTA R1 ─────────────────────────
#   Custo: C_i1 = F_i1 + P_j

frete_rod_paranagua = {
    "Aral Moreira":          263.78,
    "Caarapó":               253.46,
    "Dourados":              257.61,
    "Maracaju":              275.94,
    "Naviraí":               227.17,
    "Ponta Porã":            271.13,
    "São Gabriel do Oeste":  279.30,
    "Sidrolândia":           265.95,
}

# ── ROTA R2: Rodoferroviário → Maringá (PR) → Porto de Paranaguá ────────────
#   Custo: C_i2 = CR_i + CM + T + P_j

frete_ferrov_maringa_paranagua = 102.03   # <- CM  (R$/t)
custo_transbordo_maringa       = 22.89   # <- T   (R$/t)

frete_rod_maringa = {
    "Aral Moreira":          126.00,
    "Caarapó":               111.00,
    "Dourados":              120.00,
    "Maracaju":              139.00,
    "Naviraí":               98.00,
    "Ponta Porã":            134.00,
    "São Gabriel do Oeste":  158.00,
    "Sidrolândia":           142.00,
}

# ── Matrizes de custo total ───────────────────────────────────────────────────

custo_R1 = {
    mun: frete_rod_paranagua[mun] + tarifa_portuaria
    for mun in municipios
}

custo_R2 = {
    mun: (frete_rod_maringa[mun]
          + frete_ferrov_maringa_paranagua
          + custo_transbordo_maringa
          + tarifa_portuaria)
    for mun in municipios
}

# ══════════════════════════════════════════════════════════════════════════════
# SEÇÃO 5 — FUNÇÕES AUXILIARES
# ══════════════════════════════════════════════════════════════════════════════

SEP  = "=" * 72
SEP2 = "-" * 72

def _label(mun):
    return mun.replace(" ", "_").replace("/", "_")


def imprimir_cenario_1(prob, X1):
    """Exibe os resultados do Cenário 1 — Rodoviário Exclusivo."""
    print(f"\n{SEP}")
    print("  CENÁRIO 1 — RODOVIÁRIO EXCLUSIVO")
    print(f"  Rota única: R1 (município → Paranaguá — rodoviário direto)")
    print(f"  Status da solução: {LpStatus[prob.status]}")
    print(SEP)

    print(f"\n  {'Município':<26} {'R1 — X_i1 (mil t)':>20} {'Custo R1 (R$/t)':>18}")
    print(f"  {SEP2}")

    tot = 0.0
    for mun in municipios:
        x1  = value(X1[mun]) or 0.0
        tot += x1
        print(f"  {mun:<26} {x1:>20.4f} {custo_R1[mun]:>18.2f}")

    print(f"  {SEP2}")
    print(f"  {'TOTAL':<26} {tot:>20.4f}")

    z1 = value(prob.objective)
    print(f"\n  Função Objetivo  Z1 = R$ {z1:>18,.2f}")
    print(f"  Volume total escoado : {tot:.4f} mil t (100% via R1)")
    print(SEP)
    return z1, tot


def imprimir_cenario_2(prob, X1, X2):
    """Exibe os resultados do Cenário 2 — Intermodal (R1 + R2)."""
    print(f"\n{SEP}")
    print("  CENÁRIO 2 — INTERMODAL")
    print(f"  Rotas disponíveis: R1 (rodoviário direto) + R2 (rodoferroviário via Maringá)")
    print(f"  Status da solução: {LpStatus[prob.status]}")
    print(SEP)

    print(f"\n  {'Município':<26} {'R1 X_i1 (mil t)':>16} {'R2 X_i2 (mil t)':>16} {'Total (mil t)':>14}")
    print(f"  {SEP2}")

    tot_r1 = tot_r2 = 0.0
    for mun in municipios:
        x1 = value(X1[mun]) or 0.0
        x2 = value(X2[mun]) or 0.0
        tot_r1 += x1
        tot_r2 += x2
        rota = "← R2" if x2 > x1 else ("← R1" if x1 > 0 else "")
        print(f"  {mun:<26} {x1:>16.4f} {x2:>16.4f} {x1+x2:>14.4f}  {rota}")

    print(f"  {SEP2}")
    tot = tot_r1 + tot_r2
    print(f"  {'TOTAL':<26} {tot_r1:>16.4f} {tot_r2:>16.4f} {tot:>14.4f}")

    z2 = value(prob.objective)
    print(f"\n  Função Objetivo  Z2 = R$ {z2:>18,.2f}")
    if tot > 0:
        print(f"  R1 — Rodoviário      : {tot_r1:>8.4f} mil t  ({tot_r1/tot*100:>5.1f}%)")
        print(f"  R2 — Rodoferroviário : {tot_r2:>8.4f} mil t  ({tot_r2/tot*100:>5.1f}%)")
    print(SEP)
    return z2, tot_r1, tot_r2


def imprimir_comparativo(z1, z2):
    """Exibe a análise comparativa entre os dois cenários."""
    print(f"\n{SEP}")
    print("  ANÁLISE COMPARATIVA — CENÁRIO 1 vs. CENÁRIO 2")
    print(SEP)

    red_abs  = z1 - z2
    red_perc = (red_abs / z1 * 100) if z1 > 0 else 0.0

    print(f"\n  {'Indicador':<42} {'Cenário 1':>14} {'Cenário 2':>14}")
    print(f"  {'-'*70}")
    print(f"  {'Função Objetivo Z (R$)':<42} {z1:>14,.2f} {z2:>14,.2f}")
    print(f"  {'Redução Absoluta (R$)':<42} {'—':>14} {red_abs:>14,.2f}")
    print(f"  {'Redução Percentual (%)':<42} {'—':>14} {red_perc:>13.2f}%")
    print(f"\n  → A intermodalidade reduz o custo logístico total em {red_perc:.2f}%")
    print(f"    em relação ao cenário rodoviário exclusivo.")
    print(SEP)
    return red_abs, red_perc


def exportar_csv(X1_c1, X1_c2, X2_c2, z1, z2, filename="resultados_OD_milho_MS.csv"):
    """Exporta os resultados dos dois cenários em um arquivo CSV."""
    # O bloco abaixo AGORA está identado corretamente
    try:
        base_path = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        base_path = os.getcwd()

    path = os.path.join(base_path, filename)

    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")

        # ── Cabeçalho geral ──────────────────────────────────────────────────
        w.writerow(["MODELO OD — EXPORTAÇÃO DE MILHO | MS → PARANAGUÁ (2023)"])
        w.writerow(["Baseado em: Oliveira et al. (2015)"])
        w.writerow([])

        # ── Custos por rota ───────────────────────────────────────────────────
        w.writerow(["MATRIZ DE CUSTOS (R$/t)"])
        w.writerow(["Município", "C_i1 — Rota R1 (R$/t)", "C_i2 — Rota R2 (R$/t)",
                    "Menor Custo"])
        for mun in municipios:
            menor = "R1" if custo_R1[mun] <= custo_R2[mun] else "R2"
            w.writerow([mun,
                        round(custo_R1[mun], 2),
                        round(custo_R2[mun], 2),
                        menor])
        w.writerow([])

        # ── Cenário 1 ─────────────────────────────────────────────────────────
        w.writerow(["CENÁRIO 1 — RODOVIÁRIO EXCLUSIVO"])
        w.writerow(["Município", "Oferta O_i (mil t)", "Fluxo R1 X_i1 (mil t)",
                    "Custo R1 C_i1 (R$/t)", "Custo Total Z_i1 (R$)"])
        for mun in municipios:
            x1 = round(value(X1_c1[mun]) or 0.0, 4)
            w.writerow([mun,
                        oferta[mun],
                        x1,
                        round(custo_R1[mun], 2),
                        round(x1 * custo_R1[mun] , 2)])
        w.writerow(["FUNÇÃO OBJETIVO Z1 (R$)", "", "", "", round(z1, 2)])
        w.writerow([])

        # ── Cenário 2 ─────────────────────────────────────────────────────────
        w.writerow(["CENÁRIO 2 — INTERMODAL (R1 + R2)"])
        w.writerow(["Município", "Oferta O_i (mil t)",
                    "Fluxo R1 X_i1 (mil t)", "Fluxo R2 X_i2 (mil t)",
                    "Total (mil t)", "Rota Ótima",
                    "Custo R1 (R$/t)", "Custo R2 (R$/t)",
                    "Custo Total Z_i2 (R$)"])
        for mun in municipios:
            x1 = round(value(X1_c2[mun]) or 0.0, 4)
            x2 = round(value(X2_c2[mun]) or 0.0, 4)
            rota = "R2" if x2 > x1 else "R1"
            z_i  = round(x1 * custo_R1[mun]  + x2 * custo_R2[mun] , 2)
            w.writerow([mun, oferta[mun], x1, x2, round(x1+x2, 4), rota,
                        round(custo_R1[mun], 2), round(custo_R2[mun], 2), z_i])
        w.writerow(["FUNÇÃO OBJETIVO Z2 (R$)", "", "", "", "", "", "", "",
                    round(z2, 2)])
        w.writerow([])

        # ── Comparativo ───────────────────────────────────────────────────────
        w.writerow(["ANÁLISE COMPARATIVA"])
        w.writerow(["Indicador", "Cenário 1 — Rodoviário", "Cenário 2 — Intermodal"])
        w.writerow(["Função Objetivo Z (R$)", round(z1, 2), round(z2, 2)])
        red_abs  = round(z1 - z2, 2)
        red_perc = round((z1 - z2) / z1 * 100, 2) if z1 > 0 else 0.0
        w.writerow(["Redução Absoluta (R$)", "—", red_abs])
        w.writerow(["Redução Percentual (%)", "—", red_perc])

    print(f"\n  ✔ CSV exportado → {path}")


# ══════════════════════════════════════════════════════════════════════════════
# SEÇÃO 6 — CENÁRIO 1: RODOVIÁRIO EXCLUSIVO
#
#   Formulação:
#     Min Z1 = Σᵢ C_i1 · X_i1
#     s.a.
#       X_i1 >= O_i   , para todo i   (restrição de oferta)
#       Σᵢ X_i1 <= D_j               (restrição de demanda)
#       X_i1 >= 0
#
#   Apenas a rota rodoviária direta R1 está disponível.
#   X_i2 = 0 para todos os municípios.
# ══════════════════════════════════════════════════════════════════════════════

def rodar_cenario_1():
    prob = LpProblem("Cenario_1_Rodoviario_Exclusivo", LpMinimize)

    # Variáveis de decisão
    X1 = {mun: LpVariable(f"X1_{_label(mun)}", lowBound=0)
          for mun in municipios}

    # Função objetivo: Min Z1 = Σ C_i1 · X_i1
    prob += lpSum(custo_R1[m] * X1[m] for m in municipios), "Min_Z1"

    # Restrição de oferta: X_i1 >= O_i  (para todo i)
    for mun in municipios:
        prob += (X1[mun] >= oferta[mun], f"Oferta_C1_{_label(mun)}")

    # Restrição de demanda: Σ X_i1 <= D_j
    prob += (lpSum(X1[m] for m in municipios) <= demanda_porto,
             "Demanda_Porto_C1")

    prob.solve(PULP_CBC_CMD(msg=0))
    return prob, X1


# ══════════════════════════════════════════════════════════════════════════════
# SEÇÃO 7 — CENÁRIO 2: INTERMODAL (R1 + R2)
#
#   Formulação:
#     Min Z2 = Σᵢ Σᵣ C_ir · X_ir
#     s.a.
#       X_i1 + X_i2 >= O_i   , para todo i   (restrição de oferta)
#       Σᵢ (X_i1 + X_i2) <= D_j              (restrição de demanda)
#       X_i1, X_i2 >= 0
#
#   Custos:
#     C_i1 = F_i1 + P_j
#     C_i2 = CR_i + CM + T + P_j
#
#   O modelo escolhe, para cada município, a rota de menor custo.
# ══════════════════════════════════════════════════════════════════════════════

def rodar_cenario_2():
    prob = LpProblem("Cenario_2_Intermodal", LpMinimize)

    # Variáveis de decisão
    X1 = {mun: LpVariable(f"X1_{_label(mun)}", lowBound=0)
          for mun in municipios}
    X2 = {mun: LpVariable(f"X2_{_label(mun)}", lowBound=0)
          for mun in municipios}

    # Função objetivo: Min Z2 = Σ (C_i1·X_i1 + C_i2·X_i2)
    prob += lpSum(
        custo_R1[m] * X1[m] + custo_R2[m] * X2[m]
        for m in municipios
    ), "Min_Z2"

    # Restrição de oferta: X_i1 + X_i2 >= O_i  (para todo i)
    for mun in municipios:
        prob += (X1[mun] + X2[mun] >= oferta[mun],
                 f"Oferta_C2_{_label(mun)}")

    # Restrição de demanda: Σ (X_i1 + X_i2) <= D_j
    prob += (lpSum(X1[m] + X2[m] for m in municipios) <= demanda_porto,
             "Demanda_Porto_C2")

    prob.solve(PULP_CBC_CMD(msg=0))
    return prob, X1, X2


# ══════════════════════════════════════════════════════════════════════════════
# SEÇÃO 8 — EXECUÇÃO PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════════

def main():
    print("\n" + SEP)
    print("  MODELO OD — EXPORTAÇÃO DE MILHO | MS → PARANAGUÁ (2023)")
    print("  Baseado em: Oliveira et al. (2015)")
    print(SEP)

    # ── Verificação básica ────────────────────────────────────────────────────
    if sum(oferta.values()) == 0 or demanda_porto == 0:
        print("\n  ⚠  DADOS NÃO PREENCHIDOS")
        print("  Preencha as Seções 2 a 4 deste script com os valores reais")
        print("  coletados nas fontes indicadas e execute novamente.\n")
        return

    print(f"\n  Demanda ajustada do Porto de Paranaguá : {demanda_porto:.4f} mil t")

    print(f"  Oferta total dos municípios             : {sum(oferta.values()):.4f} mil t")

    print("\n" + "=" * 60)
    print("VERIFICAÇÃO DE EQUILÍBRIO") # <-- Certifique-se que esta linha está igual à de cima
    print("=" * 60)
    soma_oferta = sum(oferta.values())
    print(f"Σ Oferta Oᵢ (Municípios) = {soma_oferta:,.2f} mil t")
    print(f"Demanda Dⱼ (Porto)       = {demanda_porto:,.2f} mil t")
    dif = soma_oferta - demanda_porto
    print("-" * 60)
    if dif >= 0:
        print(f"Folga de Oferta         = {dif:,.2f} mil t  ✓ OK")
    else:
        print(f"Déficit de Oferta        = {abs(dif):,.2f} mil t  ✗ REVISAR")
    print("=" * 60 + "\n")
    # ── CENÁRIO 1 — Rodoviário Exclusivo ─────────────────────────────────────
    prob_c1, X1_c1 = rodar_cenario_1()
    z1, _ = imprimir_cenario_1(prob_c1, X1_c1)

    # ── CENÁRIO 2 — Intermodal ────────────────────────────────────────────────
    prob_c2, X1_c2, X2_c2 = rodar_cenario_2()
    z2, _, _ = imprimir_cenario_2(prob_c2, X1_c2, X2_c2)

    # ── Análise comparativa ───────────────────────────────────────────────────
    imprimir_comparativo(z1, z2)

    # ── Exportar CSV ──────────────────────────────────────────────────────────
    exportar_csv(X1_c1, X1_c2, X2_c2, z1, z2)


if __name__ == "__main__":
    main()
