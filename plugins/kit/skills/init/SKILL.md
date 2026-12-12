---
name: init
description: Branche le kit sur le projet courant en écrivant .claude/kit.env (commandes de vérification, zones rouges, migrations). À utiliser quand l'utilisateur veut activer le kit sur un projet, ou quand kit.env manque.
---

# Brancher le kit sur un projet

Le kit ne fait rien dans un projet sans `.claude/kit.env`. Ce fichier est tout ce qu'un projet porte du kit : pas de copie de hooks ni d'agents.

1. **Détecter la stack.** Lis `package.json` et le lockfile (npm, pnpm, yarn, bun), `pyproject.toml` (uv, poetry, pip), `go.mod`, `Cargo.toml`, `pubspec.yaml`. Note les scripts déjà là (typecheck, lint, test). N'installe aucune dépendance sans accord.

2. **Choisir des commandes rapides.** Le hook de fin de tâche les lance à chaque fin de tâche : elles doivent tenir en moins d'une minute. Préfère « tests liés aux fichiers modifiés » à « toute la suite » (`vitest related --run`, `jest --findRelatedTests --passWithNoTests`, `pytest` sur les dossiers touchés). Une commande vide désactive son étape.

3. **Demander les zones rouges** à l'utilisateur : argent, droits, auth, secrets, migrations, effets externes. Propose une liste tirée du code (dossiers auth, billing, migrations…), fais-la valider.

4. **Écrire `.claude/kit.env`** :

```bash
# Lu par les hooks du kit. Une commande vide désactive son étape.
# Les commandes marquées (fichiers) reçoivent les fichiers modifiés en fin de ligne.
KIT_BASE="main"                       # branche visée par les PR
TYPECHECK_CMD=""                      # tout le projet
LINT_CMD=""                           # (fichiers)
FORMAT_CMD=""                         # (un fichier), après chaque édition, ne bloque jamais
TEST_RELATED_CMD=""                   # (fichiers)
TEST_CMD=""                           # si pas de tests liés
CODE_EXT_REGEX='\.(ts|tsx|js|jsx|py)$'
RED_ZONES=''                          # regex de chemins : revue renforcée avant PR
PROTECTED_PATHS='(^|/)(tsconfig[^/]*\.json|\.claude/settings\.json|\.claude/kit\.env|\.github/workflows/[^/]+)$'
MIGRATIONS_REGEX=''                   # regex : une migration déjà sur KIT_BASE ne se modifie plus
INVARIANTS_FILE=''                    # ex. TESTS_INVARIANTS.md
```

5. **Ajouter à `CLAUDE.md`** (créé s'il manque), en trois lignes au plus : « Avant une PR : lancer le skill `kit:revue`. Une tâche se termine quand les vérifications du kit passent. Ne pas désactiver un test ou une vérification sans `kit-allow: raison` sur la ligne. »

6. **Vérifier.** Lance `echo '{}' | bash "<racine du plugin>/hooks/check.sh"; echo $?` après avoir modifié un fichier de code : 0 si tout passe. Montre la sortie. Ajoute `.claude/review/` au `.gitignore`.

Si le projet a déjà des hooks du kit copiés dans `.claude/hooks/` et déclarés dans `.claude/settings.json`, signale-le : ils tourneraient en double. L'utilisateur retire lui-même ces entrées de `settings.json` (fichier protégé).
