# ADR-0001 — Score d'engagement sur une échelle 0–10, calculé selon le barème

- **Statut :** Acceptée
- **Date :** 2026-09-05
- **Décideurs :** Équipe projet (validé avec le lead Sécu/Data Science)

## Contexte

Le cahier des charges (section 3.2 et 4) exige un **score d'engagement sur 0–10** calculé
automatiquement selon un barème explicite (participation +1, rôle comité +2, certification validée
+1,5, candidature Travel Grant +1, ancienneté +0,5/semestre, inactivité >3 mois −1).

Or, l'implémentation actuelle génère des scores **aléatoires sur 0–100**
(`src/datascience_partie/fake_data/generation.py` : `random.uniform(0, 100)`), et l'endpoint
`/api/v1/stats/dashboard` ainsi que l'UI ont été adaptés à cette échelle 0–100 (bandes, seuil
at-risk). Cela contredit l'exigence du cahier des charges et l'exemple donné (« score > 7/10 »).

## Décision

1. Le score d'engagement est **calculé** selon le barème du cahier des charges, jamais généré
   aléatoirement ni saisi manuellement.
2. L'échelle de référence est **[0, 10]** (bornes incluses), conformément à la spécification.
3. Les métriques dérivées sont recalées sur 0–10 :
   - distribution par bandes de 2 points (0–2, 2–4, 4–6, 6–8, 8–10) ;
   - seuil « at risk » : score **< 4** (bandes basses), seuil haut de référence « > 7/10 ».
4. L'endpoint stats et l'UI reviennent à cette échelle (annulation de l'adaptation 0–100).

## Conséquences

- **Positives :** conformité totale avec la spécification ; scores explicables et auditables
  (décomposition des points dans `details`) ; cohérence avec l'exemple du cahier des charges.
- **Négatives :** reprise des seuils/bandes dans `stats.py` et `App.jsx` ; les données 0–100
  existantes sont remplacées (données de test synthétiques, sans impact réel).
- **Risque :** les scores réels dépendent de la qualité des données sources (participations,
  certifications, candidatures) — le pipeline doit les valider (cf. ADR-0002).

## Références

- `docs/cahier_de_charge.md` § 3.2, 4
- `docs/PLAN.md` — Phase A