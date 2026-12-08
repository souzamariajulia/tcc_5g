
import pandas as pd
from pathlib import Path

# 1. Leitura dos resultados do AG
ag = pd.read_csv(
    "resultados/resultado_AG.csv",
    sep=";",
    header=None,
    names=[
        "semente",
        "selecao",
        "crossover",
        "instancia",
        "pontos_cobertos",
        "tempo_execucao"
    ]
)

# 2. Leitura dos resultados do GRASP
grasp = pd.read_csv(
    "resultados/resultadosGrasp_150.csv",
    sep=";",
    header=None,
    names=[
        "semente",
        "instancia",
        "pontos_cobertos",
        "tempo_execucao"
    ]
)

# 3. Identificação das configurações experimentais
ag["configuracao"] = (
    "AG_"
    + ag["selecao"]
    + "_"
    + ag["crossover"]
)

grasp["configuracao"] = "GRASP"

# 4. Consolidação dos resultados
resultados = pd.concat(
    [ag, grasp],
    ignore_index=True
)

# 5. Configurações experimentais
configuracoes = [
    "AG_roleta_um_ponto",
    "AG_roleta_uniforme",
    "AG_roleta_media",
    "AG_torneio_um_ponto",
    "AG_torneio_uniforme",
    "AG_torneio_media",
    "GRASP"
]

# 6. Validação dos dados
colunas_obrigatorias = [
    "instancia",
    "configuracao",
    "semente",
    "pontos_cobertos",
    "tempo_execucao"
]

if resultados[colunas_obrigatorias].isna().any().any():
    raise ValueError("Existem valores ausentes nos resultados.")

validacao = resultados.groupby(
    ["instancia", "configuracao"]
).agg(
    quantidade_execucoes=("semente", "size"),
    sementes_distintas=("semente", "nunique")
)

inconsistencias = validacao[
    (validacao["quantidade_execucoes"] != 30)
    | (validacao["sementes_distintas"] != 30)
]

if not inconsistencias.empty:
    print(inconsistencias)
    raise ValueError("Existem grupos inconsistentes.")

if (
    len(ag) != 21600
    or len(grasp) != 3600
    or len(validacao) != 840
    or resultados["instancia"].nunique() != 120
    or set(resultados["configuracao"]) != set(configuracoes)
):
    raise ValueError("Experimentos incompletos ou inconsistentes.")

conjuntos_sementes = resultados.groupby(
    ["instancia", "configuracao"]
)["semente"].agg(frozenset)

if conjuntos_sementes.nunique() != 1:
    raise ValueError("Os grupos possuem sementes diferentes.")

# 7. Cálculo das médias
medias = resultados.groupby(
    ["instancia", "configuracao"]
).agg(
    cobertura_media=("pontos_cobertos", "mean"),
    tempo_medio =("tempo_execucao", "mean")
).reset_index()

# 8. Construção da tabela comparativa
tabela = medias.pivot(
    index="instancia",
    columns="configuracao",
    values=["cobertura_media", "tempo_medio"]
)

tabela = tabela.swaplevel(0, 1, axis=1)

colunas = pd.MultiIndex.from_product([
    configuracoes,
    ["cobertura_media", "tempo_medio"]
])

tabela = tabela.reindex(columns=colunas)

# 9. Criação do diretório de análises
Path("analises").mkdir(exist_ok=True)

# 10. Exportação dos resultados
medias.to_csv(
    "analises/medias_por_instancia.csv",
    index=False
)

tabela.to_excel(
    "analises/tabela_comparativa.xlsx"
)

# Preparação da tabela para o LaTeX
tabela_latex = tabela.copy()

nomes_configuracoes = {
    "AG_roleta_um_ponto": "AG1",
    "AG_roleta_uniforme": "AG2",
    "AG_roleta_media": "AG3",
    "AG_torneio_um_ponto": "AG4",
    "AG_torneio_uniforme": "AG5",
    "AG_torneio_media": "AG6",
    "GRASP": "GRASP"
}

# Abreviação dos cabeçalhos
tabela_latex = tabela_latex.rename(
    columns=nomes_configuracoes,
    level=0
)

tabela_latex = tabela_latex.rename(
    columns={
        "cobertura_media": "C",
        "tempo_medio": "T"
    },
    level=1
)

# Remoção do caminho e da extensão das instâncias
tabela_latex.index = [
    Path(instancia).stem
    for instancia in tabela_latex.index
]

tabela_latex.index.name = "Instância"
# Formatação do tempo em minutos e segundos
def formatar_tempo(tempo):
    centesimos = round(tempo * 100)

    minutos, restante = divmod(centesimos, 6000)
    segundos, fracao = divmod(restante, 100)

    return f"{minutos:02d}:{segundos:02d}.{fracao:02d}"


for configuracao in nomes_configuracoes.values():
    tabela_latex[(configuracao, "T")] = (
        tabela_latex[(configuracao, "T")].map(formatar_tempo)
    )

# Geração da tabela com múltiplas páginas
codigo_latex = tabela_latex.to_latex(
    longtable=True,
    float_format="%.2f",
    multicolumn=True,
    multicolumn_format="c",
    column_format="l" + "rr" * 7,
    caption="Resultados médios dos experimentos computacionais.",
    label="tab:resultados_experimentais",
    escape=True
)

# Configuração visual e orientação da página

codigo_latex = (
    r"\begin{landscape}" + "\n"
    + r"\footnotesize" + "\n"
    + r"\setlength{\tabcolsep}{4pt}" + "\n"
    + r"\renewcommand{\arraystretch}{1.05}" + "\n"
    + r"\rowcolors{2}{gray!10}{white}" + "\n"
    + codigo_latex
    + r"\noindent\textbf{Fonte:} Elaborada pela autora." + "\n"
    + r"\par C: cobertura média." + "\n"
    + r"\par T: tempo médio de execução (MM:SS.ss)." + "\n"
    + r"\end{landscape}" + "\n"
)

Path("analises/tabela_comparativa.tex").write_text(
    codigo_latex,
    encoding="utf-8"

)

resultados.to_csv(
    "analises/resultados_consolidados.csv",
    index=False
)

# 11. Resumo do processamento
print(f"Execuções do AG: {len(ag)}")
print(f"Execuções do GRASP: {len(grasp)}")
print(f"Total de execuções: {len(resultados)}")
print(f"Instâncias: {resultados['instancia'].nunique()}")
print(f"Grupos consolidados: {len(medias)}")
print("Análise concluída com sucesso!")
