-- Dimension clients : uniquement les clients gardés par les règles de int_clients
select client_id, prenom, nom, email, date_naissance, age, tranche_age, date_maj
from {{ ref('int_clients') }}
where raison_rejet is null
