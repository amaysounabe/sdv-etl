-- Commandes : transformation (T2)
select
    numero_commande,
    -- le numéro vaut prenom_nom_email_timestamp : la 3e partie est l'e-mail du client
    lower(split_part(numero_commande, '_', 3))      as email,
    code_barres,
    quantite,
    statut,
    -- T2 : timestamp Unix (secondes depuis 1970) -> date et heure lisibles
    to_timestamp(timestamp::bigint)                 as date_commande
from {{ source('raw', 'commandes') }}
