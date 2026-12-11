-- Fait commandes : uniquement les commandes gardées par les règles de int_commandes
select numero_commande, date_commande, code_barres, quantite, statut, client_id, tranche_age
from {{ ref('int_commandes') }}
where raison_rejet is null
