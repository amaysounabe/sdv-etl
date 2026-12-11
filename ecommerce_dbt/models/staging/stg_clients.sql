-- Clients : nettoyage (N1, N2). Le calcul de l'âge (T1) est passé dans int_clients.
select
    client_id,
    prenom,
    nom,
    -- N1 : e-mail sans espaces autour et en minuscules
    lower(trim(email))                                          as email,
    -- N2 : date de naissance, deux formats possibles (JJ/MM/AAAA ou AAAA-MM-JJ) -> un seul : AAAA-MM-JJ
    regexp_replace(trim(date_naissance),
                   '^(\d{2})/(\d{2})/(\d{4})$', '\3-\2-\1')     as date_naissance_iso,
    date_maj::timestamp                                         as date_maj
from {{ source('raw', 'clients') }}
