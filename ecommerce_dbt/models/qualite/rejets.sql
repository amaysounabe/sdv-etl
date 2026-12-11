-- Les lignes écartées par nos règles, avec la raison de l'écart.
-- Objectif : aucune ligne ne doit disparaître en silence.
-- Les règles sont écrites UNE seule fois, dans intermediate : ici, on ne fait que relire leur verdict.
select 'clients' as source, client_id as cle, raison_rejet as raison
from {{ ref('int_clients') }}
where raison_rejet is not null

union all

select 'commandes', numero_commande, raison_rejet
from {{ ref('int_commandes') }}
where raison_rejet is not null
