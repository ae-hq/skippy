---
name: init
description: Branche le kit sur le projet courant en écrivant .claude/kit.env (commandes de vérification, zones rouges, migrations) et le job de CI du kit. À utiliser quand l'utilisateur veut activer le kit sur un projet, ou quand kit.env manque.
---

# Brancher le kit sur un projet

Le kit ne fait rien dans un projet sans `.claude/kit.env`. Un projet ne porte du kit que ce fichier, plus le job de CI (étape 7).

**Dossier du plugin** (pour les scripts et modèles cités ici) :

```bash
KIT_DIR="$(python3 -c 'import json,os;d=json.load(open(os.path.expanduser("~/.claude/plugins/installed_plugins.json")));print(d.get("plugins",d)["kit@claude-kit"][0]["installPath"])')"
```

1. **Détecter la stack.** Lis `package.json` et le lockfile (npm, pnpm, yarn, bun), `pyproject.toml` (uv, poetry, pip), `go.mod`, `Cargo.toml`, `pubspec.yaml`. Note les scripts déjà là. N'installe aucune dépendance sans accord.

2. **Choisir des commandes rapides.** Le hook de fin de tâche les lance à chaque fin de tâche : moins d'une minute. Préfère les tests liés aux fichiers modifiés :
   - Vitest : `npx vitest related --run --passWithNoTests` ;
   - Jest : `npx jest --findRelatedTests --passWithNoTests` ;
   - pytest : `bash "$KIT_HOOKS/pytest-related.sh"` (`KIT_HOOKS` est défini par le hook ; il trouve `test_<nom>.py` pour chaque fichier modifié et traite « aucun test collecté » comme un succès), avec `PYTEST_CMD="uv run pytest -q"` si le projet utilise uv. Ne mets jamais `pytest` seul dans `TEST_RELATED_CMD` : il recevrait des fichiers source, ne collecterait rien et sortirait en code 5 à chaque fin de tâche.

   Une commande vide désactive son étape.

3. **Lancer le typecheck une fois.** S'il échoue déjà sur le code existant, dis-le à l'utilisateur : chaque tâche serait renvoyée une fois pour des erreurs qui ne viennent pas d'elle. Propose de le corriger d'abord, ou de laisser `TYPECHECK_CMD` vide en attendant.

4. **Demander les zones rouges** : argent, droits, auth, secrets, migrations, effets externes. Propose une liste tirée du code (dossiers auth, billing, migrations…) et fais-la valider.

5. **Ajouter à `CLAUDE.md`** (créé s'il manque), **avant d'écrire `kit.env`** (ensuite `CLAUDE.md` est protégé), en trois lignes au plus : « Avant une PR : skill `kit:revue`. Une tâche se termine quand les vérifications du kit passent. Pas de test ou de vérification désactivé sans `kit-allow: raison` sur la ligne. »

6. **Écrire `.claude/kit.env`** en dernier :

```bash
# Lu par le plugin kit. Une commande vide désactive son étape.
# Les commandes marquées (fichiers) reçoivent les fichiers modifiés en fin de ligne.
KIT_BASE="main"                       # branche visée par les PR
TYPECHECK_CMD=""                      # tout le projet
LINT_CMD=""                           # (fichiers)
FORMAT_CMD=""                         # (un fichier), après chaque édition, ne bloque jamais
TEST_RELATED_CMD=""                   # (fichiers)
TEST_CMD=""                           # si pas de tests liés
TEST_OK_CODES="0"                     # codes de sortie acceptés
CODE_EXT_REGEX='\.(ts|tsx|js|jsx|py)$'
RED_ZONES=''                          # regex de chemins : revue renforcée avant PR
PROTECTED_PATHS=''                    # regex : protégés en plus de la liste par défaut
MIGRATIONS_REGEX=''                   # regex : une migration déjà sur KIT_BASE ne se modifie plus
INVARIANTS_FILE=''                    # ex. TESTS_INVARIANTS.md : on y ajoute, on n'y retire rien
```

   La liste protégée par défaut (`hooks/lib.sh`) couvre `CLAUDE.md`, `AGENTS.md`, `.claude/settings*.json`, `kit.env`, les configs ESLint / Biome / Prettier / tsconfig / Vitest / Jest / Playwright / pytest / ruff / mypy, la CI et `CODEOWNERS`. `package.json` et `pyproject.toml` ne sont pas protégés (les dépendances changent), mais le hook de fin de tâche signale tout changement de leurs scripts de test et de lint, ou de leurs exclusions.

7. **Installer la barrière en CI.** Les hooks sont un filet : une session peut toujours les contourner. Propose à l'utilisateur de copier `"$KIT_DIR/ci/kit-ci.sh"` dans `.github/kit/` et `"$KIT_DIR/ci/kit-ci.yml"` dans `.github/workflows/kit.yml`. Le job échoue si une PR modifie une migration déjà sur la base, retire un invariant, désactive une vérification sans `kit-allow: raison` ou contient une clé secrète (Gitleaks), et affiche en avertissement les fichiers protégés modifiés et les lignes `kit-allow`. Recommande aussi que la CI du projet lance les mêmes typecheck et tests, et un `CODEOWNERS` sur les zones rouges.

8. **Vérifier.** Après avoir modifié un fichier de code, lance `echo '{}' | bash "$KIT_DIR/hooks/check.sh"; echo $?` : 0 si tout passe. Montre la sortie. Ajoute `.claude/review/` au `.gitignore`.

Si le projet a déjà des hooks d'un ancien kit dans `.claude/hooks/`, déclarés dans `.claude/settings.json`, signale-le : ils tourneraient en double. L'utilisateur retire lui-même ces entrées (fichier protégé).
