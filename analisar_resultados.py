
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


# =====================================================
# 1. PREPARAÇÃO DOS DADOS
# =====================================================

pasta_graficos = Path("analises/graficos")
pasta_estatisticas = Path("analises/estatisticas")

pasta_graficos.mkdir(parents=True, exist_ok=True)
pasta_estatisticas.mkdir(parents=True, exist_ok=True)

medias = pd.read_csv("analises/medias_por_instancia.csv")

medias["instancia"] = medias["instancia"].apply(
    lambda instancia: Path(instancia).stem
)

caracteristicas = medias["instancia"].str.extract(
    r"^t(\d+)n(\d+)u(\d+)$"
)

caracteristicas.columns = [
    "tamanho_regiao",
    "identificador",
    "quantidade_antenas"
]

if caracteristicas.isna().any().any():
    raise ValueError(
        "Nome de instância fora do padrão esperado."
    )

medias[caracteristicas.columns] = caracteristicas.astype(int)

nomes_configuracoes = {
    "AG_roleta_um_ponto": "AG1",
    "AG_roleta_uniforme": "AG2",
    "AG_roleta_media": "AG3",
    "AG_torneio_um_ponto": "AG4",
    "AG_torneio_uniforme": "AG5",
    "AG_torneio_media": "AG6",
    "GRASP": "GRASP"
}

ordem_configuracoes = [
    "AG1", "AG2", "AG3",
    "AG4", "AG5", "AG6",
    "GRASP"
]

medias["configuracao"] = medias["configuracao"].replace(
    nomes_configuracoes
)

medias["configuracao"] = pd.Categorical(
    medias["configuracao"],
    categories=ordem_configuracoes,
    ordered=True
)

if medias["configuracao"].isna().any():
    raise ValueError(
        "Configuração experimental não reconhecida."
    )

if (
    len(medias) != 840
    or medias["instancia"].nunique() != 120
    or medias.duplicated(
        ["instancia", "configuracao"]
    ).any()
    or medias["cobertura_media"].isna().any()
    or medias["tempo_medio"].isna().any()
):
    raise ValueError(
        "Resultados médios incompletos ou duplicados."
    )

regioes = sorted(medias["tamanho_regiao"].unique())


# =====================================================
# 2. CONFIGURAÇÃO VISUAL
# =====================================================

sns.set_theme(
    style="whitegrid",
    context="paper",
    font_scale=1.3
)

plt.rcParams.update({
    "figure.figsize": (10, 5),
    "savefig.dpi": 300,
    "font.family": "serif"
})

cores_configuracoes = {
    "AG1": "#4C78A8",
    "AG2": "#72B7B2",
    "AG3": "#54A24B",
    "AG4": "#B279A2",
    "AG5": "#E45756",
    "AG6": "#79706E",
    "GRASP": "#F2A541"
}


def salvar_grafico(figura, nome):

    figura.savefig(
        pasta_graficos / f"{nome}.pdf",
        bbox_inches="tight"
    )

    figura.savefig(
        pasta_graficos / f"{nome}.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(figura)


# =====================================================
# 3. ANÁLISE DO ALGORITMO GENÉTICO
# =====================================================

ag = medias[
    medias["configuracao"] != "GRASP"
].copy()

ag["configuracao"] = (
    ag["configuracao"].cat.remove_unused_categories()
)

operadores_selecao = {
    "AG1": "Roleta",
    "AG2": "Roleta",
    "AG3": "Roleta",
    "AG4": "Torneio",
    "AG5": "Torneio",
    "AG6": "Torneio"
}

operadores_cruzamento = {
    "AG1": "Um ponto",
    "AG2": "Uniforme",
    "AG3": "Média",
    "AG4": "Um ponto",
    "AG5": "Uniforme",
    "AG6": "Média"
}

ag["selecao"] = ag["configuracao"].map(
    operadores_selecao
)

ag["cruzamento"] = ag["configuracao"].map(
    operadores_cruzamento
)

resumo_ag = ag.groupby(
    ["tamanho_regiao", "configuracao"],
    observed=True
).agg(
    cobertura_media=("cobertura_media", "mean"),
    tempo_medio=("tempo_medio", "mean")
).reset_index()

resumo_ag.to_csv(
    pasta_estatisticas / "resumo_ag.csv",
    index=False
)

resumo_operadores = ag.groupby(
    ["tamanho_regiao", "selecao", "cruzamento"],
    observed=True
)["cobertura_media"].mean().reset_index()

resumo_operadores.to_csv(
    pasta_estatisticas / "resumo_operadores.csv",
    index=False
)


# -----------------------------------------------------
# FIGURA 1 - ANÁLISE CONSOLIDADA DO AG
# -----------------------------------------------------

fig, eixos = plt.subplots(
    nrows=1,
    ncols=len(regioes),
    figsize=(15, 5),
    sharey=False
)

for eixo, regiao in zip(eixos, regioes):

    dados = resumo_operadores[
        resumo_operadores["tamanho_regiao"] == regiao
    ]

    sns.barplot(
        data=dados,
        x="cruzamento",
        y="cobertura_media",
        hue="selecao",
        order=["Um ponto", "Uniforme", "Média"],
        hue_order=["Roleta", "Torneio"],
        palette=["#507FAE", "#D59A52"],
        errorbar=None,
        ax=eixo
    )

    eixo.set_title(
        f"Região {regiao:,}".replace(",", ".")
    )

    eixo.set_xlabel("Operador de cruzamento")
    eixo.set_ylabel("Hosts cobertos (média)")

    eixo.set_ylim(
        0,
        max(1, dados["cobertura_media"].max() * 1.20)
    )

    for barras in eixo.containers:
        eixo.bar_label(
            barras,
            fmt="%.2f",
            padding=3,
            fontsize=8
        )

    eixo.get_legend().remove()

handles, labels = eixos[0].get_legend_handles_labels()

fig.legend(
    handles,
    labels,
    loc="upper center",
    ncol=2,
    title="Operador de seleção",
    frameon=False
)

fig.tight_layout(rect=[0, 0, 1, 0.86])

salvar_grafico(fig, "analise_consolidada_ag")


# =====================================================
# 4. ANÁLISE COMPARATIVA ENTRE AG E GRASP
# =====================================================

# 4.1 Cobertura média por região

resumo_comparativo = medias.groupby(
    ["tamanho_regiao", "configuracao"],
    observed=True
).agg(
    cobertura_media=("cobertura_media", "mean")
).reset_index()

resumo_comparativo.to_csv(
    pasta_estatisticas / "resumo_comparativo.csv",
    index=False
)


# 4.2 Frequência de melhores resultados

medias["melhor_cobertura"] = medias.groupby(
    "instancia"
)["cobertura_media"].transform("max")

medias["melhor_resultado"] = (
    medias["cobertura_media"]
    == medias["melhor_cobertura"]
)

frequencia = medias.groupby(
    ["tamanho_regiao", "configuracao"],
    observed=True
).agg(
    quantidade_melhores=("melhor_resultado", "sum")
).reset_index()

frequencia.to_csv(
    pasta_estatisticas / "frequencia_melhores.csv",
    index=False
)


# 4.3 Desvio percentual em relação ao melhor resultado

medias["desvio_percentual"] = (
    (
        medias["melhor_cobertura"]
        - medias["cobertura_media"]
    )
    / medias["melhor_cobertura"].replace(0, float("nan"))
) * 100

resumo_desvio = medias.groupby(
    ["tamanho_regiao", "configuracao"],
    observed=True
)["desvio_percentual"].mean().reset_index()

resumo_desvio.to_csv(
    pasta_estatisticas / "desvio_percentual.csv",
    index=False
)


# -----------------------------------------------------
# FIGURA 2 - COMPARAÇÃO CONSOLIDADA ENTRE AG E GRASP
# -----------------------------------------------------

fig, eixos = plt.subplots(
    nrows=3,
    ncols=1,
    figsize=(12, 13)
)

graficos = [
    (
        resumo_comparativo,
        "cobertura_media",
        "Hosts cobertos (média)",
        "(a) Cobertura média"
    ),
    (
        frequencia,
        "quantidade_melhores",
        "Quantidade de instâncias",
        "(b) Frequência de melhores resultados"
    ),
    (
        resumo_desvio,
        "desvio_percentual",
        "Desvio percentual médio (%)",
        "(c) Desvio em relação ao melhor resultado"
    )
]

for eixo, (dados, coluna, rotulo, titulo) in zip(
    eixos, graficos
):

    sns.barplot(
        data=dados,
        x="tamanho_regiao",
        y=coluna,
        hue="configuracao",
        order=regioes,
        hue_order=ordem_configuracoes,
        palette=cores_configuracoes,
        errorbar=None,
        ax=eixo
    )

    eixo.set_title(titulo)
    eixo.set_xlabel("Tamanho da região")
    eixo.set_ylabel(rotulo)

    eixo.set_xticks(range(len(regioes)))
    eixo.set_xticklabels([
        f"{regiao:,}".replace(",", ".")
        for regiao in regioes
    ])

    eixo.set_ylim(
        0,
        max(1, dados[coluna].max() * 1.20)
    )

    formato = (
        "%.0f"
        if coluna == "quantidade_melhores"
        else "%.2f"
    )

    for barras in eixo.containers:

        eixo.bar_label(
            barras,
            fmt=formato,
            padding=3,
            fontsize=7
        )

    eixo.get_legend().remove()

handles, labels = eixos[0].get_legend_handles_labels()

fig.legend(
    handles,
    labels,
    loc="upper center",
    ncol=7,
    frameon=False
)

fig.tight_layout(rect=[0, 0, 1, 0.96])

salvar_grafico(fig, "comparacao_ag_grasp")


# =====================================================
# 5. APRESENTAÇÃO DOS RESULTADOS NO TERMINAL
# =====================================================

print("\nCOBERTURA MÉDIA - AG E GRASP\n")

print(
    resumo_comparativo.pivot(
        index="configuracao",
        columns="tamanho_regiao",
        values="cobertura_media"
    ).round(2)
)

print("\nFREQUÊNCIA DE MELHORES RESULTADOS\n")

print(
    frequencia.pivot(
        index="configuracao",
        columns="tamanho_regiao",
        values="quantidade_melhores"
    )
)

print("\nDESVIO PERCENTUAL MÉDIO\n")

print(
    resumo_desvio.pivot(
        index="configuracao",
        columns="tamanho_regiao",
        values="desvio_percentual"
    ).round(2)
)

print("\nAnálises e gráficos gerados com sucesso!")
