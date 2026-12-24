---
name: orchestrer
description: Quand déléguer à des sous-agents, comment découper et quoi écrire dans leur consigne. À charger AVANT de lancer un ou plusieurs agents (outil Agent), et quand l'utilisateur demande d'avancer en parallèle, de déléguer ou d'orchestrer.
---

# Orchestrer

Un agent repart de zéro et ne rend qu'un résumé. Il vaut son prix s'il garde beaucoup de lecture hors de la conversation, ou si des parties avancent vraiment en parallèle.

**Fais-le toi-même** si la tâche est petite, si tu as déjà les fichiers en tête, si chaque étape dépend de la précédente, ou si écrire la consigne prend autant de temps que le travail.

## Qui et combien

| Travail | Agent | En même temps |
|---|---|---|
| Chercher, lire de la doc ou des logs | `kit:eclaireur` | 6 au maximum |
| Relire une diff | skill `kit:revue` | 6 au maximum |
| Coder une sous-tâche claire | `kit:codeur` | 2 ou 3 |
| Bug subtil, architecture | `kit:expert` | 1 |

Prends le plus petit nombre qui suffit. Commence par un seul si tu n'es pas sûr du découpage.

## Découper

- Une sous-tâche a un résultat qu'on peut vérifier seul.
- Deux agents qui codent ne touchent **jamais** aux mêmes fichiers. Sinon, l'un après l'autre.
- Fais d'abord toi-même ce que les autres partagent : types, interface, migration.

## La consigne

L'agent ne voit pas la conversation. Écris :

1. **But** : le résultat attendu, et pourquoi.
2. **Fichiers** : où lire, lesquels modifier.
3. **Limites** : ce qu'il ne doit pas toucher, ce qui est déjà décidé ou écarté.
4. **Critère de fin** : la commande qui doit passer, ou la forme de la réponse.

Si tu n'arrives pas à remplir ces quatre points, la tâche n'est pas prête à être déléguée.

## Relire

Le résumé d'un agent est une affirmation, pas une preuve. Lis la diff, relance le critère de fin toi-même et ouvre les `fichier:ligne` qui comptent. Une petite erreur : corrige-la. Un agent bloqué : précise la consigne, ou passe à `kit:expert`, mais ne relance pas la même.
