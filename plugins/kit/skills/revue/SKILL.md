---
name: revue
description: Revue d'une branche avant d'ouvrir sa PR. Revue de bugs dans tous les cas ; sur une zone rouge, en plus, vérification des invariants et tests qui essaient de casser le code. À utiliser avant chaque PR, ou quand l'utilisateur demande une revue.
---

# Revue avant PR

Le niveau de revue suit le risque de la diff, pas sa taille. Une PR longue sans zone rouge reçoit la revue de bugs ; une PR courte qui touche une zone rouge reçoit tout.

1. **La diff.** Base : `KIT_BASE` de `.claude/kit.env`, sinon la branche par défaut du dépôt distant. Lance `git fetch origin <base>`, puis écris `git diff origin/<base>...HEAD` dans `.claude/review/current.diff` et la liste des fichiers dans `.claude/review/files.txt`. Vérifie que `.claude/review/` est ignoré par git.

2. **Revue de bugs, toujours.** Lance le skill intégré `code-review` sur la branche, au niveau `high`. Il suit la méthode d'Anthropic : plusieurs relecteurs indépendants, puis une validation de chaque point pour ne garder que les problèmes certains.
   **Si ce skill n'est pas dans la liste des skills disponibles, ou s'il refuse le niveau `high`, arrête-toi et dis-le à l'utilisateur.** Ne fais pas une revue à ta façon à la place : il croirait avoir eu la revue à plusieurs relecteurs.

3. **Zone rouge.** Si un fichier de `files.txt` correspond à `RED_ZONES` de `.claude/kit.env`, lance en parallèle, dans le même message :
   - l'agent `invariants`, avec le chemin de la diff ;
   - l'agent `breaker`, avec le chemin de la diff et la commande de tests du projet (`TEST_CMD`, et celle des tests d'intégration si le projet en a).

4. **Trier.** Corrige ce qui touche à la correction, à la sécurité ou aux invariants. Ignore le style. Un point que tu ne peux pas reproduire ou qui te paraît faux : dis-le à l'utilisateur au lieu de le corriger à l'aveugle.

   **Tests rouges du breaker.** Aucun ne reste rouge à la fin de la revue, sinon le hook de fin de tâche bloque. Pour chacun, une seule des trois issues :
   - le code est corrigé et le test passe ;
   - le scénario est impossible en vrai : adapte le test et explique pourquoi dans sa docstring ;
   - le défaut est connu et laissé pour plus tard, avec l'accord de l'utilisateur : marque le test comme échec attendu (`it.fails` / `test.fails`, `@pytest.mark.xfail(strict=True)`) avec `kit-allow: breaker, <le défaut>` sur la ligne. Il apparaîtra dans la PR.

5. **Revérifier.** Relance le typecheck et toute la suite de tests, et garde les sorties.

6. **Exceptions à montrer.** Liste les lignes ajoutées par la diff qui contiennent `kit-allow:` (`git diff -U0 origin/<base>...HEAD | grep '^+.*kit-allow:'`) et les fichiers protégés modifiés. Rien de tout ça ne part sans qu'un humain le voie.

7. **Description de PR.** Remplis le modèle du dépôt (`.github/pull_request_template.md` s'il existe) :
   - quoi et pourquoi, ticket ;
   - commandes lancées avec un extrait de sortie ;
   - fichiers de zone rouge et leur comportement, pour la relecture humaine ;
   - une section « Exceptions » avec les lignes `kit-allow` et les fichiers protégés modifiés (ou « aucune ») ;
   - risques et retour arrière.

   Ne coche aucune case non vérifiée.

Termine par une ligne : quels relecteurs ont tourné, combien de points trouvés, combien corrigés, combien d'exceptions.
