# claude-kit

Mes garde-fous de code, les mêmes dans tous mes projets, sans copie à maintenir.

Les hooks sont un **filet** : ils attrapent tôt les erreurs courantes et font gagner du temps, mais une session peut les contourner. La **barrière**, c'est la CI qui lance les mêmes contrôles sans pouvoir être évitée, et un humain qui relit les zones rouges.

## Ce que fait le kit

| Pièce | Rôle |
|---|---|
| Hook de fin de tâche | Typecheck, lint et tests liés aux fichiers modifiés. Signale un test sauté ou un `ignore` ajouté sans `kit-allow: raison`, un script de test ou une exclusion modifiés dans `package.json` / `pyproject.toml`, une ligne retirée du fichier d'invariants. Renvoie Claude au travail **une fois** : pas de boucle sur un échec qu'il ne peut pas corriger. |
| Hook garde-fou (éditions et Bash) | Arrête la modification des fichiers qui définissent les vérifications (`CLAUDE.md`, configs de lint et de tests, CI…) et d'une migration **déjà sur la branche de base** (après un fetch de moins de 5 min). Côté Bash, c'est une heuristique sur le texte de la commande. |
| Hook sur les agents | Refuse un agent généraliste (`general-purpose`, `claude`, `Explore`) lancé sans modèle précisé, et rappelle lequel choisir. |
| Hook de format | Formate le fichier édité ; ne bloque jamais. |
| Job de CI (`ci/`) | La barrière : échoue si une PR modifie une migration déjà sur la base, retire un invariant ou désactive une vérification sans `kit-allow: raison`, ou si un de ses commits contient une clé secrète ([Gitleaks](https://github.com/gitleaks/gitleaks), version fixée). Affiche les fichiers protégés modifiés et les lignes `kit-allow`. Les règles viennent de la branche de base, pas de la PR. |
| Agents `eclaireur`, `codeur`, `expert` | Le bon modèle pour chaque travail : haiku pour chercher (lecture seule), sonnet pour coder une sous-tâche bien décrite, opus pour un bug subtil ou un choix d'architecture. |
| Skill `kit:revue` | Avant une PR. Revue de bugs intégrée (`code-review`) dans tous les cas, `invariants` et `breaker` en plus sur une zone rouge. Liste les exceptions (`kit-allow`, fichiers protégés) dans la PR. |
| Skill `kit:orchestrer` | Quand déléguer et quand ne pas le faire, comment découper, quoi écrire dans la consigne, puis relire. |
| Skill `kit:init` | Écrit `.claude/kit.env` et propose le job de CI. |

Un projet sans `.claude/kit.env` n'est pas touché.

## Installer, une fois par machine

```bash
claude plugin marketplace add ~/01-code/claude-kit
claude plugin install kit@claude-kit
```

## Activer sur un projet

Dans le projet : « lance kit:init ».

## Mettre à jour

Modifier ce dépôt, monter `version` dans `plugins/kit/.claude-plugin/plugin.json`, commit, puis :

```bash
claude plugin marketplace update claude-kit
claude plugin update kit@claude-kit
```

Le job de CI est copié dans chaque projet (`.github/kit/`) : il change rarement, recopie-le si `ci/` évolue.

## Quels agents le hook laisse passer

- **Un appel qui précise son modèle**, et tout agent qui n'est pas généraliste : son modèle se choisit dans sa définition.
- **Un fork** : il garde toujours le modèle de la conversation, on ne peut pas le changer, et il réutilise son cache.
- **Plan** : un plan mérite le modèle de la conversation.
- **Un agent lancé par un autre agent** : un skill intégré comme `code-review` suit sa propre méthode.
- **Tout**, si `CLAUDE_CODE_SUBAGENT_MODEL` ou `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` est réglé : tu as déjà choisi.

`Explore` est refusé parce qu'il prend lui aussi le modèle de la conversation. `eclaireur` fait le même travail sur haiku.

## Limites connues

- Le garde-fou Bash lit le texte de la commande : un script qui écrit un fichier sans le nommer passe. La CI le rattrape pour les migrations ; pour les fichiers protégés, elle le signale dans la PR.
- Une PR peut modifier le job de CI lui-même : il est protégé et signalé, mais seule une relecture humaine (ou un `CODEOWNERS` obligatoire) l'arrête.
- `kit-allow:` est déclaratif : Claude peut l'écrire. C'est voulu : l'exception est permise, mais `kit:revue` et la CI la mettent sous les yeux d'un humain.
- Le typecheck tourne sur tout le projet : un dépôt qui a déjà des erreurs renvoie chaque tâche une fois. `kit:init` le signale.

## Si la CI trouve une clé secrète

1. **Révoque la clé** chez le fournisseur et crées-en une autre. La supprimer du code ne suffit pas : elle reste dans l'historique.
2. Mets la nouvelle dans un fichier ignoré par git, comme `.env`.
3. Fausse alerte (clé d'exemple) : copie son `Fingerprint`, affiché par le job, dans `.gitleaksignore`. Le relecteur le verra.

## Pourquoi c'est construit comme ça

- **Une seule source.** L'ancien kit était copié dans chaque dépôt et les copies divergeaient. Un plugin est le moyen prévu par Claude Code pour partager hooks, agents et skills entre projets.
- **Rien de fragile.** Bash et git (plus jq, python3 ou node pour lire le JSON). Pas d'identifiant de modèle daté. Pas de dépendance à installer.
- **Ce qu'Anthropic maintient, on ne le refait pas.** La revue de bugs est le skill intégré. Le kit n'ajoute que ce qui manque : les invariants du projet et les tests qui cassent.
