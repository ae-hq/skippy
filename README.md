# claude-kit

Mes garde-fous de code, les mêmes dans tous mes projets, sans copie à maintenir.

## Ce que fait le kit

| Pièce | Rôle |
|---|---|
| Hook de fin de tâche | Typecheck, lint et tests liés aux fichiers modifiés ; refuse un test sauté ou un `ignore` ajouté sans `kit-allow: raison`. Renvoie Claude au travail **une fois** : pas de boucle sur un échec qu'il ne peut pas corriger. |
| Hook garde-fou | Refuse la modification des fichiers qui définissent les garde-fous, et d'une migration **déjà présente sur la branche de base**. Une migration encore propre à la branche reste modifiable. |
| Hook de format | Formate le fichier édité ; ne bloque jamais. |
| Skill `kit:revue` | Avant une PR. Revue de bugs intégrée (`code-review`) dans tous les cas ; agents `invariants` et `breaker` en plus si la diff touche une zone rouge. Le niveau suit le risque, pas la taille. |
| Skill `kit:init` | Écrit `.claude/kit.env` pour un projet. |

Un projet sans `.claude/kit.env` n'est pas touché : installer le kit ne change rien tant qu'on ne l'active pas.

## Installer, une fois par machine

```bash
claude plugin marketplace add ~/01-code/claude-kit
claude plugin install kit@claude-kit
```

## Activer sur un projet

Dans le projet : « lance kit:init ». Seul `.claude/kit.env` est ajouté au dépôt.

## Mettre à jour

Modifier ce dépôt, monter `version` dans `plugins/kit/.claude-plugin/plugin.json`, commit, puis :

```bash
claude plugin marketplace update claude-kit
```

Tous les projets ont la nouvelle version ; rien à recopier.

## Pourquoi c'est construit comme ça

- **Une seule source.** L'ancien kit était copié dans chaque dépôt et les copies divergeaient. Un plugin est le moyen prévu par Claude Code pour partager hooks, agents et skills entre projets.
- **Rien de fragile.** Bash et git seulement (jq, python3 ou node pour lire le JSON, le premier trouvé). Pas d'identifiant de modèle daté : `opus` suit la dernière version. Pas de dépendance à installer.
- **Ce qu'Anthropic maintient, on ne le refait pas.** La revue de bugs est le skill intégré, maintenu avec Claude Code. Le kit n'ajoute que ce qui manque : les invariants du projet et les tests qui cassent.
