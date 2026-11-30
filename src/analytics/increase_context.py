"""Manually researched context, matched by month AND fuel; no inferred fallback."""
import pandas as pd

REMIT = 'https://www.insee.fr/fr/statistiques/6801734'
UKRAINE = 'https://www.insee.fr/fr/statistiques/6439031'
HORMUZ = 'https://www.insee.fr/fr/statistiques/8983512'
REDUCTION = 'https://www.info.gouv.fr/actualite/toutes-les-reponses-a-vos-questions-sur-la-remise-carburant'
ETHANOL = 'https://www.bioethanolcarburant.com/actualite/avec-une-hausse-de-83-de-sa-consommation-en-2022-le-carburant-superethanol-e85-reste-lallie-du-quotidien-des-francais-et-se-positionne-pour-lavenir/'

# Sources reviewed on 2026-11-22. Context is not a quantified causal attribution.
CONTEXT = {
    ('2023-01', 'E85'): ('End of fuel rebates; agricultural and energy costs passed into 2023 contracts according to the bioethanol industry.', REMIT, ETHANOL),
    ('2022-03', 'Gazole'): ('Oil shock and higher refined-product prices amid the war in Ukraine.', UKRAINE, ''),
    ('2022-03', 'E85'): ('Commodity pressures linked to the war in Ukraine; the specific contribution to E85 is not quantified.', UKRAINE, ''),
    ('2022-11', 'E85'): ('Public fuel rebate reduced on 16 November from 30 to 10 c€/L in mainland France; its contribution to the peak is not quantified.', REDUCTION, ''),
}
for fuel in ['E10', 'SP98', 'SP95', 'Gazole', 'GPLc']:
    CONTEXT[('2023-01', fuel)] = ('End of pump-price rebates, cited by INSEE among the factors behind the rebound in petroleum-product prices.', REMIT, '')
for fuel in ['Gazole', 'SP95', 'E10']:
    CONTEXT[('2026-03', fuel)] = ('Surging oil prices amid war in the Middle East and closure of the Strait of Hormuz.', HORMUZ, '')


def context_table(ranking):
    rows = []
    for row in ranking.itertuples():
        explanation, source, additional = CONTEXT.get((row.month.strftime('%Y-%m'), row.fuel), ('', '', ''))
        rows.append({'Month': row.month.date(), 'Fuel': row.fuel,
                     'Increase (%)': row.increase_pct, 'Difference (c€/L)': row.increase_cents,
                     'Documented factors': explanation, 'Source': source, 'Additional source': additional})
    return pd.DataFrame(rows)


def render(ranking):
    import streamlit as st
    st.subheader('Understanding price increases')
    st.caption('Top 10 increases for the selection · Click a column to sort.')
    from src.analytics.overview_charts import COLORS
    table = context_table(ranking).drop(columns=['Additional source'])
    styled = table.style.map(lambda fuel: f'color: {COLORS[fuel]}; font-weight: bold', subset=['Fuel']).map(lambda value: 'color: #96391f; font-weight: bold', subset=['Increase (%)'])
    st.dataframe(styled, key='increase_context_table', hide_index=True, width='stretch',
        row_height=96, height=min(760, 96 * len(table) + 40), alt='Monthly increases and documented economic or political context',
        column_config={
            'Month': st.column_config.DateColumn(format='MM/YYYY', width=100),
            'Fuel': st.column_config.TextColumn(width=95),
            'Increase (%)': st.column_config.NumberColumn(format='+%.2f %%', width=110),
            'Difference (c€/L)': st.column_config.NumberColumn(format='+%.2f', width=110),
            'Documented factors': st.column_config.TextColumn('Documented context', width='medium'),
            'Source': st.column_config.LinkColumn(display_text='View ↗', width=105),
        })
    st.caption('Empty cell: explanation not verified. These factors provide context without assigning an exact share of the increase to each cause. External sources require Internet; the table remains available offline.')
