-- Clients : transformation (T1) et règle métier M1.
-- Au lieu de SUPPRIMER les lignes écartées, on les MARQUE : raison_rejet vide (NULL) = ligne gardée.
with avec_age as (

    select
        *,
        -- une date impossible (ex. 31/02) ne doit pas faire planter : elle devient NULL
        case when pg_input_is_valid(date_naissance_iso, 'date')
             then date_naissance_iso::date end                      as date_naissance,
        -- T1 (1re partie) : âge au jour de référence
        case when pg_input_is_valid(date_naissance_iso, 'date')
             then date_part('year', age(date '{{ var("date_reference") }}',
                                        date_naissance_iso::date))::int end as age
    from {{ ref('stg_clients') }}

),

numerotes as (

    select
        *,
        -- M1 : un e-mail = un client -> on numérote les versions, de la plus récente (1) à la plus ancienne
        row_number() over (partition by email order by date_maj desc) as rang
    from avec_age

)

select
    client_id,
    prenom,
    nom,
    email,
    date_naissance,
    age,
    -- T1 (2e partie) : tranche d'âge
    case
        when age < 20  then 'moins de 20'
        when age < 30  then '20-30'
        when age < 45  then '30-45'
        when age >= 45 then '45+'
    end                                             as tranche_age,
    date_maj,
    case
        when email is null then 'e-mail manquant'   -- sans e-mail, impossible d'identifier le client
        when rang > 1      then 'doublon e-mail'    -- M1 : une version plus ancienne du même client
    end                                             as raison_rejet
from numerotes
