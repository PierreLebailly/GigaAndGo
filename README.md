# Giga n’ Go

L'appli s'appelait etBim1Go! ; l'identifiant `fr.lebailly.etbim1go` et les noms de stockage restent les mêmes, pour que les mises à jour gardent les pièces et le parcours. Le bonhomme s'appelle Gigo, son cri est « Giga n’ Go! ».

Le disque du téléphone en carrés : plus c’est gros, plus ça prend de place. On regarde, on garde ou on jette. Android 12 et plus.

- `app/src/main/assets/index.html` : l’interface.
- `Store.java` : mesure, corbeille, renommage (l’extension ne change jamais).
- `MainActivity.java` : l’écran et le lecteur vidéo.
- `BimWidget.java`, `Refresh.java`, `Squares.java` : le widget.

À chaque changement : une entrée en tête de `CHANGELOG.md` (elle fixe la version) et un test dans `tests/non_regression.py`.

Chaque envoi sur `main` passe les tests, fabrique l’appli et la range dans **Releases**. L’appli n’a pas la permission Internet.

La clé `app/debug.keystore` est une clé de test : elle sert seulement à installer les mises à jour par-dessus. À remplacer avant toute publication sur le Play Store.
