
from pathlib import Path
from itertools import combinations

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from scipy.stats import friedmanchisquare, wilcoxon
from statsmodels.stats.multitest import multipletests


# ==========================================================
# 1. CONFIGURAÇÕES INICIAIS
# ==========================================================

pasta_analises = Path("analises")
pasta_graficos = pasta_analises / "graficos"
pasta_estatisticas = pasta_analises / "estatisticas"
pasta_instancias = Path("instancias")

pasta_graficos.mkdir(parents=True, exist_ok=True)
pasta_estatisticas.mkdir(parents=True, exist_ok=True)

ordem_configuracoes = [
    "AG1",
    "AG2",
    "AG3",
    "AG4",
    "AG5",
    "AG6",
    "GRASP"
]

nomes_configuracoes = {
    "AG_roleta_um_ponto": "AG1",
    "AG_roleta_uniforme": "AG2",
    "AG_roleta_media": "AG3",
    "AG_torneio_um_ponto": "AG4",
    "AG_torneio_uniforme": "AG5",
    "AG_torneio_media": "AG6",
    "GRASP": "GRASP"
}

cores_configuracoes = {
    "AG1": "#4C78A8",
    "AG2": "#72B7B2",
    "AG3": "#54A24B",
    "AG4": "#B279A2",
    "AG5": "#E45756",
    "AG6": "#79706E",
    "GRASP": "#F2A541"
}

sns.set_theme(
    style="whitegrid",
    context="paper",
    font_scale=1.3
)

plt.rcParams["font.family"] = "serif"

# Índice da linha que contém a quantidade de hosts.
# 2 corresponde à terceira linha do arquivo.
# Confira esse valor no formato das suas instâncias.
LINHA_TOTAL_HOSTS = 2


# ==========================================================
# 2. FUNÇÕES AUXILIARES
# ==========================================================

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


def salvar_csv(dados, nome):

    dados.to_csv(
        pasta_estatisticas / f"{nome}.csv",
        index=False
    )


def adicionar_rotulos(eixo, formato="%.2f"):

    for container in eixo.containers:

        if hasattr(container, "datavalues"):

            eixo.bar_label(
                container,
                fmt=formato,
                fontsize=7,
                padding=3
            )


def normalizar_configuracoes(dados):

    dados["configuracao"] = (
        dados["configuracao"]
        .replace(nomes_configuracoes)
    )

    dados["configuracao"] = pd.Categorical(
        dados["configuracao"],
        categories=ordem_configuracoes,
        ordered=True
    )

    if dados["configuracao"].isna().any():

        raise ValueError(
            "Existem configurações desconhecidas."
        )

    return dados


# ==========================================================
# 3. LEITURA E VALIDAÇÃO DOS RESULTADOS
# ==========================================================

medias = pd.read_csv(
    pasta_analises / "medias_por_instancia.csv"
)

medias["instancia"] = medias["instancia"].apply(
    lambda x: Path(x).stem
)

medias = normalizar_configuracoes(medias)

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
        "Não foi possível identificar as "
        "características das instâncias."
    )

medias[caracteristicas.columns] = (
    caracteristicas.astype(int)
)

if len(medias) != 840:

    raise ValueError(
        "Esperados 840 resultados médios."
    )

if medias["instancia"].nunique() != 120:

    raise ValueError(
        "Esperadas 120 instâncias distintas."
    )

if medias.duplicated(
    ["instancia", "configuracao"]
).any():

    raise ValueError(
        "Existem resultados duplicados."
    )

if not np.isfinite(
    medias[["cobertura_media", "tempo_medio"]]
    .to_numpy(dtype=float)
).all():

    raise ValueError(
        "Existem resultados ausentes ou inválidos."
    )

if (
    medias[["cobertura_media", "tempo_medio"]] < 0
).any().any():

    raise ValueError(
        "Existem valores negativos nos resultados."
    )

regioes = sorted(
    medias["tamanho_regiao"].unique()
)

if regioes != [1000, 10000, 100000]:

    raise ValueError(
        "Tamanhos de região inesperados."
    )

validacao_instancias = (
    medias.groupby(
        [
            "tamanho_regiao",
            "quantidade_antenas",
            "configuracao"
        ],
        observed=True
    )["instancia"]
    .nunique()
)

if (
    len(validacao_instancias) != 84
    or not validacao_instancias.eq(10).all()
):

    raise ValueError(
        "Distribuição incorreta das instâncias."
    )


# ==========================================================
# 4. ANÁLISE DAS CONFIGURAÇÕES DO ALGORITMO GENÉTICO
# Subseção 5.2.1
# ==========================================================

ag = medias[
    medias["configuracao"] != "GRASP"
].copy()

ag["configuracao"] = (
    ag["configuracao"]
    .cat.remove_unused_categories()
)

ag["selecao"] = (
    ag["configuracao"]
    .astype(str)
    .map({
        "AG1": "Roleta",
        "AG2": "Roleta",
        "AG3": "Roleta",
        "AG4": "Torneio",
        "AG5": "Torneio",
        "AG6": "Torneio"
    })
)

ag["crossover"] = (
    ag["configuracao"]
    .astype(str)
    .map({
        "AG1": "Um ponto",
        "AG2": "Uniforme",
        "AG3": "Média",
        "AG4": "Um ponto",
        "AG5": "Uniforme",
        "AG6": "Média"
    })
)

resumo_ag = (
    ag.groupby(
        ["tamanho_regiao", "configuracao"],
        observed=True
    )
    .agg(
        cobertura_media=("cobertura_media", "mean"),
        tempo_medio=("tempo_medio", "mean")
    )
    .reset_index()
)

resumo_operadores = (
    ag.groupby(
        ["tamanho_regiao", "selecao", "crossover"]
    )
    .agg(
        cobertura_media=("cobertura_media", "mean")
    )
    .reset_index()
)

salvar_csv(resumo_ag, "resumo_ag")
salvar_csv(resumo_operadores, "resumo_operadores")


# Figura: análise consolidada do AG

fig, eixos = plt.subplots(
    1, 3,
    figsize=(16, 5),
    sharey=False
)

for eixo, regiao in zip(eixos, regioes):

    dados = resumo_operadores[
        resumo_operadores["tamanho_regiao"] == regiao
    ]

    sns.barplot(
        data=dados,
        x="crossover",
        y="cobertura_media",
        hue="selecao",
        order=["Um ponto", "Uniforme", "Média"],
        hue_order=["Roleta", "Torneio"],
        palette={
            "Roleta": "#4C78A8",
            "Torneio": "#F2A541"
        },
        errorbar=None,
        ax=eixo
    )

    eixo.set_title(f"Região {regiao}")
    eixo.set_xlabel("Operador de cruzamento")
    eixo.set_ylabel("Média de hosts cobertos")
    eixo.set_ylim(
        0,
        dados["cobertura_media"].max() * 1.15
    )

    adicionar_rotulos(eixo)

handles, labels = eixos[0].get_legend_handles_labels()

for eixo in eixos:

    if eixo.get_legend() is not None:
        eixo.get_legend().remove()

fig.legend(
    handles,
    labels,
    loc="lower center",
    ncol=2,
    frameon=False
)

fig.tight_layout(rect=[0, 0.10, 1, 1])

salvar_grafico(
    fig,
    "analise_consolidada_ag"
)

print("\nANÁLISE DAS CONFIGURAÇÕES DO AG")

print(
    resumo_ag.pivot(
        index="tamanho_regiao",
        columns="configuracao",
        values="cobertura_media"
    ).round(2)
)


# ==========================================================
# 5. ANÁLISE COMPARATIVA DAS META-HEURÍSTICAS
# Subseção 5.2.2
# ==========================================================

resumo_comparativo = (
    medias.groupby(
        ["tamanho_regiao", "configuracao"],
        observed=True
    )
    .agg(
        cobertura_media=("cobertura_media", "mean")
    )
    .reset_index()
)

# Maior cobertura média encontrada em cada instância

medias["melhor_cobertura"] = (
    medias.groupby("instancia")["cobertura_media"]
    .transform("max")
)

# Identificação dos melhores resultados,
# incluindo os casos de empate

medias["melhor_resultado"] = np.isclose(
    medias["cobertura_media"],
    medias["melhor_cobertura"],
    rtol=0,
    atol=1e-9
)

frequencia = (
    medias.groupby(
        ["tamanho_regiao", "configuracao"],
        observed=True
    )["melhor_resultado"]
    .sum()
    .reset_index(name="frequencia")
)

# Desvio percentual em relação à melhor cobertura
# média observada em cada instância

medias["desvio_percentual"] = (
    (
        medias["melhor_cobertura"]
        - medias["cobertura_media"]
    )
    / medias["melhor_cobertura"].replace(0, np.nan)
) * 100

resumo_desvio = (
    medias.groupby(
        ["tamanho_regiao", "configuracao"],
        observed=True
    )
    .agg(
        desvio_medio=("desvio_percentual", "mean")
    )
    .reset_index()
)

salvar_csv(
    resumo_comparativo,
    "resumo_comparativo"
)

salvar_csv(
    frequencia,
    "frequencia_melhores"
)

salvar_csv(
    resumo_desvio,
    "desvio_percentual"
)


# Figura: comparação consolidada entre AG e GRASP

fig, eixos = plt.subplots(
    3, 1,
    figsize=(14, 13)
)

graficos_comparativos = [
    (
        resumo_comparativo,
        "cobertura_media",
        "(a) Cobertura média",
        "Média de hosts cobertos",
        "%.2f"
    ),
    (
        frequencia,
        "frequencia",
        "(b) Frequência dos melhores resultados",
        "Quantidade de instâncias",
        "%.0f"
    ),
    (
        resumo_desvio,
        "desvio_medio",
        "(c) Desvio percentual médio",
        "Desvio percentual (%)",
        "%.2f"
    )
]

for eixo, informacoes in zip(
    eixos,
    graficos_comparativos
):

    dados, coluna, titulo, rotulo, formato = (
        informacoes
    )

    sns.barplot(
        data=dados,
        x="tamanho_regiao",
        y=coluna,
        hue="configuracao",
        hue_order=ordem_configuracoes,
        palette=cores_configuracoes,
        errorbar=None,
        ax=eixo
    )

    eixo.set_title(titulo)
    eixo.set_xlabel("Tamanho da região")
    eixo.set_ylabel(rotulo)
    eixo.set_ylim(
        0,
        max(1, dados[coluna].max() * 1.18)
    )

    adicionar_rotulos(eixo, formato)

handles, labels = eixos[0].get_legend_handles_labels()

for eixo in eixos:

    if eixo.get_legend() is not None:
        eixo.get_legend().remove()

fig.legend(
    handles,
    labels,
    loc="lower center",
    ncol=7,
    frameon=False
)

fig.tight_layout(rect=[0, 0.04, 1, 1])

salvar_grafico(
    fig,
    "comparacao_ag_grasp"
)

print("\nCOMPARAÇÃO DAS META-HEURÍSTICAS")

print(
    resumo_comparativo.pivot(
        index="tamanho_regiao",
        columns="configuracao",
        values="cobertura_media"
    ).round(2)
)

print("\nFREQUÊNCIA DOS MELHORES RESULTADOS")

print(
    frequencia.pivot(
        index="tamanho_regiao",
        columns="configuracao",
        values="frequencia"
    )
)

print("\nDESVIO PERCENTUAL MÉDIO")

print(
    resumo_desvio.pivot(
        index="tamanho_regiao",
        columns="configuracao",
        values="desvio_medio"
    ).round(2)
)


# ==========================================================
# 6. INFLUÊNCIA DAS CARACTERÍSTICAS DAS INSTÂNCIAS
# Subseção 5.2.3
# ==========================================================

# Localização dos arquivos das instâncias

arquivos_instancias = {}

for arquivo in pasta_instancias.rglob("*.txt"):

    if arquivo.stem in arquivos_instancias:

        raise ValueError(
            f"Nome de instância duplicado: {arquivo.stem}"
        )

    arquivos_instancias[arquivo.stem] = arquivo


def obter_quantidade_hosts(instancia):

    nome = Path(instancia).stem

    if nome not in arquivos_instancias:

        raise FileNotFoundError(
            f"Instância não encontrada: {nome}"
        )

    arquivo = arquivos_instancias[nome]

    linhas = arquivo.read_text(
        encoding="utf-8"
    ).splitlines()

    try:

        quantidade = int(
            linhas[LINHA_TOTAL_HOSTS].strip()
        )

    except (ValueError, IndexError) as erro:

        raise ValueError(
            f"Não foi possível ler o total de hosts "
            f"da instância {nome}. Confira o formato."
        ) from erro

    if quantidade <= 0:

        raise ValueError(
            f"Quantidade de hosts inválida: {nome}"
        )

    return quantidade


# Leitura de cada instância uma única vez

total_hosts = {
    instancia: obter_quantidade_hosts(instancia)
    for instancia in medias["instancia"].unique()
}

medias["total_hosts"] = (
    medias["instancia"].map(total_hosts)
)

if (
    medias["cobertura_media"] > medias["total_hosts"]
).any():

    raise ValueError(
        "A cobertura é superior ao total de hosts. "
        "Confira a leitura dos arquivos de instância."
    )

# Cálculo do percentual de cobertura

medias["percentual_cobertura"] = (
    medias["cobertura_media"]
    / medias["total_hosts"]
) * 100

resumo_caracteristicas = (
    medias.groupby(
        [
            "tamanho_regiao",
            "quantidade_antenas",
            "configuracao"
        ],
        observed=True
    )
    .agg(
        percentual_medio=(
            "percentual_cobertura", "mean"
        ),
        cobertura_media=(
            "cobertura_media", "mean"
        ),
        quantidade_instancias=(
            "instancia", "nunique"
        ),
        total_hosts_medio=(
            "total_hosts", "mean"
        )
    )
    .reset_index()
)

salvar_csv(
    resumo_caracteristicas,
    "influencia_caracteristicas"
)

# Registro das características reais das instâncias

resumo_instancias = medias[
    [
        "instancia",
        "tamanho_regiao",
        "quantidade_antenas",
        "total_hosts"
    ]
].drop_duplicates()

salvar_csv(
    resumo_instancias,
    "caracteristicas_instancias"
)


# Função para gerar gráficos de linhas consolidados

def gerar_grafico_linhas(
    dados,
    coluna,
    rotulo,
    nome_arquivo,
    limite_y=None
):

    fig, eixos = plt.subplots(
        1, 3,
        figsize=(16, 5),
        sharey=True
    )

    for eixo, regiao in zip(eixos, regioes):

        dados_regiao = dados[
            dados["tamanho_regiao"] == regiao
        ]

        sns.lineplot(
            data=dados_regiao,
            x="quantidade_antenas",
            y=coluna,
            hue="configuracao",
            style="configuracao",
            hue_order=ordem_configuracoes,
            style_order=ordem_configuracoes,
            palette=cores_configuracoes,
            markers=True,
            dashes=False,
            linewidth=1.8,
            markersize=6,
            errorbar=None,
            ax=eixo
        )

        eixo.set_title(f"Região {regiao}")
        eixo.set_xlabel("Quantidade de antenas")
        eixo.set_ylabel(rotulo)
        eixo.set_xticks([2, 4, 6, 8])

        if limite_y is not None:

            eixo.set_ylim(limite_y)

        else:

            eixo.set_ylim(bottom=0)

    handles, labels = (
        eixos[0].get_legend_handles_labels()
    )

    for eixo in eixos:

        if eixo.get_legend() is not None:
            eixo.get_legend().remove()

    fig.legend(
        handles,
        labels,
        loc="lower center",
        ncol=7,
        frameon=False
    )

    fig.tight_layout(rect=[0, 0.12, 1, 1])

    salvar_grafico(fig, nome_arquivo)


# Figura: influência das características das instâncias

gerar_grafico_linhas(
    resumo_caracteristicas,
    "percentual_medio",
    "Cobertura média (%)",
    "influencia_caracteristicas",
    limite_y=(0, 105)
)

print("\nINFLUÊNCIA DAS CARACTERÍSTICAS DAS INSTÂNCIAS")

print(
    resumo_caracteristicas.pivot(
        index=[
            "tamanho_regiao",
            "quantidade_antenas"
        ],
        columns="configuracao",
        values="percentual_medio"
    ).round(2)
)

print("\nQUANTIDADE DE HOSTS POR CENÁRIO")

print(
    resumo_instancias.groupby(
        ["tamanho_regiao", "quantidade_antenas"]
    )["total_hosts"].agg(["min", "max", "mean"])
)


# ==========================================================
# 7. DESEMPENHO COMPUTACIONAL
# Subseção 5.2.4
# ==========================================================

resumo_tempo = (
    medias.groupby(
        [
            "tamanho_regiao",
            "quantidade_antenas",
            "configuracao"
        ],
        observed=True
    )
    .agg(
        tempo_medio=("tempo_medio", "mean")
    )
    .reset_index()
)

tempo_por_regiao = (
    medias.groupby(
        ["tamanho_regiao", "configuracao"],
        observed=True
    )
    .agg(
        tempo_medio=("tempo_medio", "mean")
    )
    .reset_index()
)

tempo_geral = (
    medias.groupby(
        "configuracao",
        observed=True
    )
    .agg(
        tempo_medio=("tempo_medio", "mean")
    )
    .reset_index()
)

# Identificação do menor tempo em cada instância

medias["menor_tempo"] = (
    medias.groupby("instancia")["tempo_medio"]
    .transform("min")
)

medias["melhor_tempo"] = np.isclose(
    medias["tempo_medio"],
    medias["menor_tempo"],
    rtol=0,
    atol=1e-9
)

frequencia_melhor_tempo = (
    medias.groupby(
        "configuracao",
        observed=True
    )["melhor_tempo"]
    .sum()
    .reset_index(name="quantidade_instancias")
)

frequencia_melhor_tempo["percentual"] = (
    frequencia_melhor_tempo["quantidade_instancias"]
    / medias["instancia"].nunique()
) * 100

salvar_csv(
    resumo_tempo,
    "desempenho_computacional"
)

salvar_csv(
    tempo_por_regiao,
    "tempo_por_regiao"
)

salvar_csv(
    tempo_geral,
    "tempo_geral"
)

salvar_csv(
    frequencia_melhor_tempo,
    "frequencia_melhor_tempo"
)

# Figura: desempenho computacional

gerar_grafico_linhas(
    resumo_tempo,
    "tempo_medio",
    "Tempo médio de execução (s)",
    "desempenho_computacional"
)

print("\nDESEMPENHO COMPUTACIONAL")

print(
    resumo_tempo.pivot(
        index=[
            "tamanho_regiao",
            "quantidade_antenas"
        ],
        columns="configuracao",
        values="tempo_medio"
    ).round(4)
)

print("\nTEMPO MÉDIO GERAL")

print(tempo_geral.round(4).to_string(index=False))

print("\nFREQUÊNCIA DOS MENORES TEMPOS")

print(
    frequencia_melhor_tempo
    .round(2)
    .to_string(index=False)
)


# ==========================================================
# 8. VARIABILIDADE DOS RESULTADOS
# Subseção 5.2.5
# ==========================================================

# Leitura dos resultados individuais

execucoes = pd.read_csv(
    pasta_analises / "resultados_consolidados.csv"
)

execucoes["instancia"] = (
    execucoes["instancia"]
    .apply(lambda x: Path(x).stem)
)

execucoes = normalizar_configuracoes(execucoes)

if len(execucoes) != 25200:

    raise ValueError(
        "Esperadas 25.200 execuções individuais."
    )

if execucoes[
    ["instancia", "configuracao", "semente"]
].isna().any().any():

    raise ValueError(
        "Existem identificadores ausentes."
    )

if not np.isfinite(
    execucoes[["pontos_cobertos", "tempo_execucao"]]
    .to_numpy(dtype=float)
).all():

    raise ValueError(
        "Existem resultados individuais inválidos."
    )

if (
    execucoes[["pontos_cobertos", "tempo_execucao"]] < 0
).any().any():

    raise ValueError(
        "Existem resultados individuais negativos."
    )

if execucoes.duplicated(
    ["instancia", "configuracao", "semente"]
).any():

    raise ValueError(
        "Existem execuções duplicadas."
    )

# Inclusão das características das instâncias

execucoes = execucoes.merge(
    resumo_instancias,
    on="instancia",
    how="left",
    validate="many_to_one"
)

if execucoes["total_hosts"].isna().any():

    raise ValueError(
        "Existem instâncias não identificadas."
    )

if (
    execucoes["pontos_cobertos"]
    > execucoes["total_hosts"]
).any():

    raise ValueError(
        "Cobertura superior ao total de hosts."
    )

execucoes["percentual_cobertura"] = (
    execucoes["pontos_cobertos"]
    / execucoes["total_hosts"]
) * 100

# Cálculo das medidas estatísticas por instância

variabilidade = (
    execucoes.groupby(
        [
            "instancia",
            "tamanho_regiao",
            "quantidade_antenas",
            "configuracao"
        ],
        observed=True
    )
    .agg(
        cobertura_media=(
            "percentual_cobertura", "mean"
        ),
        cobertura_mediana=(
            "percentual_cobertura", "median"
        ),
        cobertura_desvio=(
            "percentual_cobertura", "std"
        ),
        cobertura_minima=(
            "percentual_cobertura", "min"
        ),
        cobertura_maxima=(
            "percentual_cobertura", "max"
        ),
        tempo_medio=(
            "tempo_execucao", "mean"
        ),
        tempo_mediano=(
            "tempo_execucao", "median"
        ),
        tempo_desvio=(
            "tempo_execucao", "std"
        ),
        tempo_minimo=(
            "tempo_execucao", "min"
        ),
        tempo_maximo=(
            "tempo_execucao", "max"
        ),
        quantidade_execucoes=(
            "semente", "size"
        ),
        sementes_distintas=(
            "semente", "nunique"
        )
    )
    .reset_index()
)

if len(variabilidade) != 840:

    raise ValueError(
        "Esperados 840 grupos experimentais."
    )

if (
    (variabilidade["quantidade_execucoes"] != 30)
    | (variabilidade["sementes_distintas"] != 30)
).any():

    raise ValueError(
        "Grupos com quantidade incorreta de execuções."
    )

conjuntos_sementes = (
    execucoes.groupby(
        ["instancia", "configuracao"],
        observed=True
    )["semente"].agg(frozenset)
)

if conjuntos_sementes.nunique() != 1:

    raise ValueError(
        "Os grupos possuem sementes diferentes."
    )

# Verificação de consistência entre os dois arquivos

conferencia = medias[
    [
        "instancia",
        "configuracao",
        "percentual_cobertura",
        "tempo_medio"
    ]
].merge(
    variabilidade[
        [
            "instancia",
            "configuracao",
            "cobertura_media",
            "tempo_medio"
        ]
    ],
    on=["instancia", "configuracao"],
    how="outer",
    suffixes=("_original", "_recalculado"),
    validate="one_to_one"
)

if not np.allclose(
    conferencia["percentual_cobertura"],
    conferencia["cobertura_media"]
):

    raise ValueError(
        "As médias de cobertura não correspondem "
        "aos resultados individuais."
    )

if not np.allclose(
    conferencia["tempo_medio_original"],
    conferencia["tempo_medio_recalculado"]
):

    raise ValueError(
        "As médias de tempo não correspondem "
        "aos resultados individuais."
    )

salvar_csv(
    variabilidade,
    "variabilidade_resultados"
)

resumo_variabilidade = (
    variabilidade.groupby(
        ["tamanho_regiao", "configuracao"],
        observed=True
    )
    .agg(
        desvio_medio_cobertura=(
            "cobertura_desvio", "mean"
        ),
        mediana_desvio_cobertura=(
            "cobertura_desvio", "median"
        ),
        desvio_medio_tempo=(
            "tempo_desvio", "mean"
        ),
        mediana_desvio_tempo=(
            "tempo_desvio", "median"
        )
    )
    .reset_index()
)

salvar_csv(
    resumo_variabilidade,
    "resumo_variabilidade"
)


# Função para gerar boxplots consolidados

def gerar_boxplot(
    dados,
    coluna,
    rotulo,
    nome_arquivo
):

    fig, eixos = plt.subplots(
        1, 3,
        figsize=(16, 5),
        sharey=True
    )

    for eixo, regiao in zip(eixos, regioes):

        dados_regiao = dados[
            dados["tamanho_regiao"] == regiao
        ]

        sns.boxplot(
            data=dados_regiao,
            x="configuracao",
            y=coluna,
            hue="configuracao",
            order=ordem_configuracoes,
            hue_order=ordem_configuracoes,
            palette=cores_configuracoes,
            legend=False,
            dodge=False,
            width=0.65,
            ax=eixo
        )

        eixo.set_title(f"Região {regiao}")
        eixo.set_xlabel("Configuração")
        eixo.set_ylabel(rotulo)
        eixo.tick_params(
            axis="x",
            labelrotation=30
        )

        eixo.set_ylim(bottom=0)

    fig.tight_layout()

    salvar_grafico(fig, nome_arquivo)


# Figura: variabilidade da cobertura

gerar_boxplot(
    variabilidade,
    "cobertura_desvio",
    "Desvio padrão da cobertura (p.p.)",
    "variabilidade_cobertura"
)

# Figura: variabilidade do tempo

gerar_boxplot(
    variabilidade,
    "tempo_desvio",
    "Desvio padrão do tempo (s)",
    "variabilidade_tempo"
)

print("\nVARIABILIDADE DOS RESULTADOS")

print(
    resumo_variabilidade
    .round(4)
    .to_string(index=False)
)


# ==========================================================
# 9. ANÁLISE ESTATÍSTICA
# Subseção 5.2.6
# ==========================================================

nivel_significancia = 0.05

metricas = {
    "Cobertura": "percentual_cobertura",
    "Tempo": "tempo_medio"
}

resultados_friedman = []
resultados_wilcoxon = []

for regiao in regioes:

    dados_regiao = medias[
        medias["tamanho_regiao"] == regiao
    ]

    for nome_metrica, coluna in metricas.items():

        tabela_teste = dados_regiao.pivot(
            index="instancia",
            columns="configuracao",
            values=coluna
        ).reindex(
            columns=ordem_configuracoes
        )

        if tabela_teste.isna().any().any():

            raise ValueError(
                "Dados incompletos para o teste."
            )

        if len(tabela_teste) != 40:

            raise ValueError(
                "Esperadas 40 instâncias por região."
            )

        grupos = [
            tabela_teste[config].to_numpy()
            for config in ordem_configuracoes
        ]

        # Teste de Friedman

        if (
            tabela_teste.nunique(axis=1) == 1
        ).all():

            estatistica = 0.0
            p_valor = 1.0

        else:

            estatistica, p_valor = (
                friedmanchisquare(*grupos)
            )

        n = len(tabela_teste)
        k = len(ordem_configuracoes)

        kendall_w = (
            estatistica / (n * (k - 1))
        )

        resultados_friedman.append({
            "regiao": regiao,
            "metrica": nome_metrica,
            "estatistica": estatistica,
            "p_valor": p_valor,
            "kendall_w": kendall_w
        })

        # Teste de Wilcoxon para cada par

        for config_a, config_b in combinations(
            ordem_configuracoes, 2
        ):

            diferencas = (
                tabela_teste[config_a]
                - tabela_teste[config_b]
            ).round(12)

            if (diferencas == 0).all():

                estatistica_w = 0.0
                p_w = 1.0

            else:

                estatistica_w, p_w = wilcoxon(
                    diferencas,
                    alternative="two-sided"
                )

            resultados_wilcoxon.append({
                "regiao": regiao,
                "metrica": nome_metrica,
                "configuracao_a": config_a,
                "configuracao_b": config_b,
                "estatistica": estatistica_w,
                "p_valor": p_w,
                "diferenca_mediana": (
                    diferencas.median()
                )
            })


# Organização dos resultados estatísticos

friedman_df = pd.DataFrame(
    resultados_friedman
)

wilcoxon_df = pd.DataFrame(
    resultados_wilcoxon
)

# Correção de Holm

friedman_df["p_ajustado"] = multipletests(
    friedman_df["p_valor"],
    method="holm"
)[1]

friedman_df["significativo"] = (
    friedman_df["p_ajustado"]
    <= nivel_significancia
)

wilcoxon_df["p_ajustado"] = multipletests(
    wilcoxon_df["p_valor"],
    method="holm"
)[1]

wilcoxon_df["significativo"] = (
    wilcoxon_df["p_ajustado"]
    <= nivel_significancia
)

wilcoxon_df = wilcoxon_df.merge(
    friedman_df[
        ["regiao", "metrica", "significativo"]
    ].rename(columns={
        "significativo": "friedman_significativo"
    }),
    on=["regiao", "metrica"],
    validate="many_to_one"
)

wilcoxon_df["diferenca_confirmada"] = (
    wilcoxon_df["significativo"]
    & wilcoxon_df["friedman_significativo"]
)

salvar_csv(
    friedman_df,
    "teste_friedman"
)

salvar_csv(
    wilcoxon_df,
    "teste_wilcoxon"
)

# Comparações pareadas significativas

comparacoes_significativas = wilcoxon_df[
    wilcoxon_df["diferenca_confirmada"]
].copy()

salvar_csv(
    comparacoes_significativas,
    "comparacoes_significativas"
)


# Exportação da tabela de Friedman para LaTeX

tabela_friedman = friedman_df[
    [
        "regiao",
        "metrica",
        "estatistica",
        "p_ajustado",
        "kendall_w"
    ]
].copy()

tabela_friedman.columns = [
    "Região",
    "Métrica",
    "Friedman",
    "p ajustado",
    "W de Kendall"
]

tabela_friedman["p ajustado"] = (
    tabela_friedman["p ajustado"]
    .apply(lambda p: f"{p:.3e}")
)

tabela_friedman.to_latex(
    pasta_estatisticas / "tabela_friedman.tex",
    index=False,
    float_format="%.4f",
    escape=True
)

print("\nRESULTADOS DO TESTE DE FRIEDMAN")

print(
    friedman_df.to_string(index=False)
)

print("\nCOMPARAÇÕES PAREADAS SIGNIFICATIVAS")

print(
    comparacoes_significativas.to_string(index=False)
)


# ==========================================================
# 10. FINALIZAÇÃO
# ==========================================================

salvar_csv(
    medias,
    "medias_com_metricas"
)

print("\n" + "=" * 60)

print("ANÁLISES FINALIZADAS COM SUCESSO")

print(f"Gráficos: {pasta_graficos}")
print(f"Estatísticas: {pasta_estatisticas}")

print("=" * 60)
