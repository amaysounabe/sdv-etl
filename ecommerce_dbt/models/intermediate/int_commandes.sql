-- Commandes : on rattache chaque commande à son client et on MARQUE celles qu'on écarte.
-- raison_rejet vide (NULL) = commande gardée ; sinon, la raison de l'écart.
with numerotees as (

    select
        *,
        -- M4 : une même commande présente plusieurs fois dans le fichier -> on numérote ses exemplaires
        row_number() over (partition by numero_commande order by date_commande) as rang
    from {{ ref('stg_commandes') }}

),

clients_gardes as (

    select client_id, email, tranche_age
    from {{ ref('int_clients') }}
    where raison_rejet is null

)

select
    c.numero_commande,
    c.date_commande,
    c.code_barres,
    c.quantite,
    c.statut,
    cl.client_id,
    cl.tranche_age,
    case
        when cl.client_id is null then 'client inconnu'    -- M2 : aucun client gardé avec cet e-mail
    end                                                    as raison_rejet
from numerotees c
left join clients_gardes cl on cl.email = c.email
where c.rang = 1                                           -- M4 : on garde un seul exemplaire
