# Journal des versions

La version en tête est celle que l'appli affiche et que GitHub publie. Chaque ligne a son test dans `tests/non_regression.py` ou dans `essai/`.

## 0.1.35 - 2027-01-01

- Nouveau : touche le logo pour voir le numéro de version et le journal des changements. C'est aussi dans le menu, « Version et nouveautés ».

## 0.1.34 - 2027-01-01

- Corrigé : les photos et vidéos WhatsApp masquées de la galerie s'affichent, se jettent et se récupèrent comme les autres. Elles donnaient « Pas d'aperçu » et « Android a refusé ».
- Corrigé : un long message d'erreur ne sort plus de son cadre.

## 0.1.33 - 2026-12-31

- Corrigé : les photos sans aperçu, impossibles à jeter (« Android a refusé »). Android annonçait des fichiers déjà supprimés du téléphone : ils n'apparaissent plus dans les listes.
- Corrigé : si un fichier disparaît pendant le tri, l'appli le retire de la liste et passe au suivant, sans compter de gain.
- Changé : si Android refuse une action, le message donne la raison précise.

## 0.1.32 - 2026-12-31

- Changé : le carré « Applis » quitte l'accueil et le widget, car Android interdit à une appli d'en vider une autre. L'accueil ne montre que ce qui peut se trier.
- Nouveau : « Mes applis » dans le menu, et en haut de l'accueil avec leur poids total.
- Nouveau : « Désinstaller » dans la fiche d'une appli, avec un avertissement sur les données perdues. Android demande ensuite de confirmer.
- Nouveau : « Vider le cache » indique son poids et ouvre les réglages de l'appli.

## 0.1.31 - 2026-12-31

- Nouveau : un fichier gardé porte une pastille verte avec une coche, sur une image grise et éclaircie. Son nom reste affiché.
- Nouveau : un filtre « Tous », « À trier » ou « Gardés », avec leur nombre, dès qu'une liste contient un fichier gardé.
- Changé : « Tout cocher » ne prend que ce qui est affiché.

## 0.1.30 - 2026-12-31

- Nouveau : après « Je garde », un message propose « Annuler ». Le fichier redevient à trier. Plusieurs appuis remontent plusieurs fichiers.
- Nouveau : un fichier déjà gardé, rouvert, propose « Remettre à trier ».
- Nouveau : en sélection, des fichiers déjà gardés peuvent être remis à trier d'un coup.
- Nouveau : « Tout garder » d'une valise peut s'annuler.

## 0.1.29 - 2026-12-31

- Nouveau : dans une liste, choisis l'ordre : « Plus gros », « Plus anciens » ou « Plus récents ». L'appli retient ton choix.
- Nouveau : par date, un intertitre marque chaque changement de mois, avec le nombre de fichiers et leur poids. Il reste visible quand on défile.
- Nouveau : une poignée apparaît à droite quand on défile dans une longue liste. On la saisit pour descendre plus vite, avec les mois affichés.
- Nouveau : touche le nom du mois pour sauter à un autre mois.
- Nouveau : en sélection, la case de l'intertitre coche tout le mois.
- Nouveau : le tri un par un suit l'ordre choisi.
- Changé : la date affichée est celle de la prise de vue si le téléphone la connaît, sinon celle écrite dans le nom du fichier (WhatsApp, captures d'écran), sinon la dernière modification.

## 0.1.28 - 2026-12-29

- Nouveau : un appui long sur un fichier, ou « Choisir », fait apparaître des cases à cocher. On jette ou on garde tout le lot d'un coup, y compris dans « Ajouts du jour ».
- Nouveau : pendant la sélection, un appui long montre la photo entière sans perdre les coches.
- Nouveau : « Tout cocher » laisse de côté les fichiers déjà gardés. « Annuler » défait tout le lot.

## 0.1.27 - 2026-12-28

- Changé : la corbeille est une promesse, en pointillés verts (« Tu pourras gagner… »). Le gain ne devient réel que lorsqu'elle est vidée.
- Nouveau : « Broyer » ouvre un chemin où chaque fichier jeté est une étape, avec Gigo et ses ciseaux géants au bout. On peut passer en liste simple.
- Nouveau : récupérer un fichier fait baisser la promesse ; Gigo recule et verse deux larmes. « Remettre » annule.
- Nouveau : Gigo découpe tout quand on broie, puis avance d'une étape par Go dans « Ton parcours ». Cette fête n'a plus lieu quand on jette.
- Changé : l'effacement définitif se confirme avec le nombre de fichiers, et « Annuler » prend la place du premier appui.
- Changé : ce qui attend dans la corbeille redevient une promesse à la mise à jour. Gigo garde ses pièces.
- Interne : cinq tests de la 0.1.25 se déclenchent maintenant au broyeur.

## 0.1.26 - 2026-12-28

- Nouveau : chaque Go reçu (photos, vidéos, téléchargements) arrive en valise sur « Ton parcours ». On l'ouvre pour trier ce qu'elle contient, du plus lourd au plus léger, ou « Tout garder ».
- Nouveau : le nombre de valises à trier s'affiche sur l'accueil.
- Nouveau : une alerte par jour au plus, le soir, s'il y a une nouvelle valise ou 1 Go gagné. Éteinte au départ, heure réglable dans le menu.

## 0.1.25 - 2026-12-28

- Nouveau : à chaque Go de plus dans la journée, « Ton parcours » s'ouvre et Gigo avance de Go en Go jusqu'au total du jour, avec une animation par Go.
- Nouveau : le tri revient tout seul ensuite, ou d'un appui. « Annuler » reste possible pendant et après.
- Changé : quand un Go est passé, cette page remplace la fête par-dessus le fichier suivant.
- Changé : Gigo se pose au-dessus de l'étape, sans cacher son numéro.

## 0.1.24 - 2026-12-27

- Nouveau : zoom à deux doigts sur les images et les PDF. Un doigt déplace, pincer ou toucher deux fois revient à la taille normale.
- Nouveau : une image agrandie se recharge en plus fin.
- Interne : ce journal, et des tests de non-régression qui bloquent la publication s'ils échouent.

## 0.1.23 - 2026-12-27

- Nouveau : lecteur de PDF dans l'appli.

## 0.1.22 - 2026-12-27

- Corrigé : le sourire manquait sur l'icône.

## 0.1.21 - 2026-12-27

- Nouveau : icône aux carrés arrondis avec des yeux, et sa version à thème.

## 0.1.20 - 2026-12-27

- Nouveau : lecteur de son, note de musique, « Modifier » ouvre l'éditeur de son.

## 0.1.19 - 2026-12-27

- Corrigé : défilement des catégories, plus de fichier écrasé en bande, ombres sous le haut et le bas.

## 0.1.18 et avant

- 0.1.18 : l'appli s'appelle Giga n’ Go.
- 0.1.17 : fichiers d'une appli à trier.
- 0.1.13 à 0.1.16 : trois styles, pile de carrés, parcours, pièces, gagné et perdu du jour.
- 0.1.12 : nouveau style, version sur l'écran d'ouverture.
- 0.1.8 à 0.1.11 : tirer vers le bas pour fermer, Modifier dans Google Photos, chiffres plus discrets.
- 0.1.1 à 0.1.7 : première version, écran d'ouverture, prix dans les carrés, défilement vertical.
