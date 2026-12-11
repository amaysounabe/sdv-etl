-- Réconciliation : chaque ligne lue est soit gardée, soit rejetée avec une raison.
-- lues = gardées + rejetées, donc l'écart doit valoir 0.
-- « lues » = le staging, qui garde toutes les lignes du fichier (il nettoie, il ne filtre pas).
with comptes as (

    select
        'clients'                                                            as source,
        (select count(*) from {{ ref('stg_clients') }})                      as lues,
        (select count(*) from {{ ref('dim_clients') }})                      as gardees,
        (select count(*) from {{ ref('rejets') }} where source = 'clients')  as rejetees

    union all

    select
        'commandes',
        (select count(*) from {{ ref('stg_commandes') }}),
        (select count(*) from {{ ref('fct_commandes') }}),
        (select count(*) from {{ ref('rejets') }} where source = 'commandes')

)

select
    source,
    lues,
    gardees,
    rejetees,
    lues - gardees - rejetees                     as ecart,
    round(100.0 * rejetees / lues, 1)             as taux_rejet_pct
from comptes
