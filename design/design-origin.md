---
version: 0.1.11
name: etBim1Go! (style d'origine)
author: Pierre Lebailly
description: Style d'origine de l'appli Android etBim1Go!, versions 0.1.1 à 0.1.11. Le disque du téléphone en grands carrés de couleurs vives sur fond blanc, avec une encre violet nuit et la police Rubik en très gras. Ludique, plat, sans ombre ni dégradé.
lastUpdated: 2026-12-27

colors:
  # Marque
  tomate: "#ff6b4a"          # vidéos, « Je jette », « Et bim ! », curseur de lecture
  soleil: "#ffc531"          # photos, bandeau de message, bouton « Renommer »
  menthe: "#7fd8c8"          # audio, corbeille vidée
  ciel: "#6db4ff"            # documents
  lilas: "#c9b6ff"           # applis
  indigo: "#2f2a6b"          # écran d'ouverture, accueil, fond de l'icône
  # Encre et fonds, thème clair
  ink: "#1b1726"
  canvas: "#ffffff"
  soft: "#eceaf2"            # boutons secondaires, lignes de liste
  muted: "#5b566b"           # texte secondaire
  libre: "#dddae6"           # place libre, autres dossiers
  corbeille: "#b9b4c7"
  # Thème sombre
  dark-canvas: "#17141f"
  dark-ink: "#ffffff"
  dark-soft: "#322d40"
  dark-muted: "#c3bed2"
  # Fichier ouvert (sombre dans les deux thèmes)
  view-canvas: "#1b1726"
  view-card: "#2f2942"
  view-button: "#3a3548"
  view-muted: "#d5d1e2"
  # Divers
  on-indigo-soft: "#dcd9f7"
  label-overlay: "#1b1726d9" # étiquettes posées sur les images, 85 % d'opacité
  focus: "#4a7dff"
  app-data: "#e6dcff"        # part « Données » dans le détail d'une appli
  # Dossiers, dans l'ordre du plus gros au plus petit
  folders: ["#ff6b4a", "#ffc531", "#6db4ff", "#7fd8c8", "#ffa9c6", "#f3e36b", "#a5d86e", "#ffb27a", "#9fc3d9"]
  # Éclats de l'écran « Et bim ! »
  confetti: ["#1b1726", "#ffffff", "#ffc531", "#6db4ff", "#c9b6ff", "#7fd8c8", "#ff6b4a"]

typography:
  fontFamily: "Rubik, system-ui, sans-serif"
  source: "@fontsource/rubik 5, sous-ensemble latin, graisses 400, 500, 700 et 900, licence OFL"
  body:            { fontSize: 16px, fontWeight: 400, lineHeight: 1.35 }
  muted:           { fontSize: 15px, fontWeight: 400 }
  splash-title:    { fontSize: "clamp(44px, 14.5vw, 68px)", fontWeight: 900, lineHeight: 0.95, rotate: -5deg }
  splash-by:       { fontSize: 19px, fontWeight: 700 }
  splash-job:      { fontSize: 17px, fontWeight: 500 }
  start-title:     { fontSize: "clamp(40px, 12vw, 60px)", fontWeight: 900, lineHeight: 1.08 }
  bim-title:       { fontSize: "clamp(64px, 20vw, 120px)", fontWeight: 900, lineHeight: 1.08, rotate: -5deg }
  bim-gain:        { fontSize: 28px, fontWeight: 900 }
  bim-euro:        { fontSize: 21px, fontWeight: 700 }
  screen-title:    { fontSize: 24px, fontWeight: 900, lineHeight: 1.08 }
  brand:           { fontSize: 16px, fontWeight: 900 }
  tile-size:       { fontSize: "13 à 27px selon le carré", fontWeight: 900, lineHeight: 1.1 }
  tile-price:      { fontSize: 13px, fontWeight: 700, lineHeight: 1.15 }
  tile-name:       { fontSize: 14px, fontWeight: 500, lineHeight: 1.1 }
  picture-size:    { fontSize: "11 à 14px", fontWeight: 900 }
  picture-price:   { fontSize: 11px, fontWeight: 700 }
  picture-name:    { fontSize: 12px, fontWeight: 500 }
  file-name:       { fontSize: 19px, fontWeight: 700 }
  file-size:       { fontSize: 22px, fontWeight: 900 }
  app-title:       { fontSize: 30px, fontWeight: 900 }
  app-size:        { fontSize: 38px, fontWeight: 900 }
  button:          { fontSize: 16px, fontWeight: 700 }
  button-large:    { fontSize: 18px, fontWeight: 700 }
  action:          { fontSize: 17px, fontWeight: 700 }
  action-small:    { fontSize: 14px, fontWeight: 500 }
  stamp:           { fontSize: 26px, fontWeight: 900 }

rounded:
  label: 8px
  thumbnail: 10px
  tile: 12px
  field: 14px
  button: 16px
  card: 20px

spacing:
  tile-gap: 4px
  seg-gap: 4px
  list-gap: 8px
  action-gap: 10px
  stack: 12px
  screen: 16px
  brand-height: 34px
  screen-top: 44px

sizes:
  touch-min: 48px
  action-height: 70px
  action-small-width: 84px
  button-large-height: 60px
  icon: 22px
  icon-stroke: 2.6
  action-icon: 26px
  action-icon-stroke: 2.4

motion:
  splash: 4 s, passe au toucher
  splash-tiles: 0.55s cubic-bezier(.2, .9, .3, 1.15), décalage 0.07 s par carré
  bim: 0.5s ease-out, de l'échelle 0.4 à 1.12 puis 1
  confetti: 0.6s cubic-bezier(.1, .8, .3, 1), depuis le centre
  tile-open: 0.34s cubic-bezier(.3, .85, .25, 1), fondu de sortie 0.17 s
  tile-close: 0.28s, même courbe
  tile-cascade: 0.36s cubic-bezier(.2, .9, .3, 1.25), décalage 0.035 s par carré
  tile-press: échelle 0.96 en 0.08 s
  card-fly: 0.22 s ease-in, inclinaison 20°
  card-back: 0.26s cubic-bezier(.3, 1.5, .6, 1)
  reduced-motion: toutes les animations sont coupées

android:
  widget-text: police système en gras, chiffres de 12 à 21 sp, prix et nom à 13 sp
  widget-background: "#ffffff / #17141f, coins du système"
  widget-tile-radius: 10dp
  icon-background: "#2f2a6b"
---

## L'idée

Le contenu du téléphone devient une **carte de carrés** : plus c'est gros, plus ça prend de place. Les couleurs vives et la typographie très grasse donnent un ton de jeu au ménage. Tout est plat : ni ombre, ni dégradé.

## Couleurs

Une couleur par type de contenu, la même partout : tomate pour les vidéos, soleil pour les photos, menthe pour l'audio, ciel pour les documents, lilas pour les applis. Les gris violacés sont réservés à ce qui n'est pas à nettoyer (place libre) ou attend (corbeille).

Le texte sur une couleur vive est toujours en encre `#1b1726`, jamais en blanc. L'indigo ne sert qu'à l'ouverture, à l'accueil et à l'icône.

## Typographie

Une seule famille, **Rubik**, dont les angles arrondis rappellent les carrés. Le contraste vient des graisses : 900 pour les titres et les chiffres, 700 pour les boutons, 500 pour les noms, 400 pour le texte.

## Composants

| Élément | Style |
|---|---|
| Carré résumé | couleur du type, coins 12px, taille en haut à gauche, prix dessous, nom en bas, symbole en bas à droite |
| Symbole de carré | une forme en encre à 15 % et une en blanc à 45 %, jusqu'à 150px |
| Carré image | vignette pleine, étiquettes `#1b1726d9` en blanc, prix sur la même ligne que la taille |
| Fichier gardé | le carré passe en niveaux de gris |
| Bouton principal | encre sur fond clair, texte blanc, coins 16px |
| Bouton secondaire | fond `soft`, texte encre, graisse 500 |
| Je jette, Modifier, Je garde | tomate, `view-button` (84px de large), blanc ; icône au-dessus du mot |
| Sélecteur Par type / Par dossier | fond `soft`, choix actif en encre, coins 16px et 12px |
| Carte à balayer | fond `view-card`, coins 20px, carte suivante à 93 % et assombrie à 60 % |
| Tampon | « Je jette » tomate à +10°, « Je garde » blanc à -10°, coins 12px |
| Champ de renommage | fond blanc, coins 14px, extension en gris et verrouillée |
| Bandeau de message | soleil, texte encre, bouton encre, 4 secondes |
| Et bim ! | plein écran dans la couleur du type, éclats carrés de 22 à 65px |

## Logo

Quatre carrés dans un carré : tomate et lilas en haut, soleil et ciel en bas. L'icône de l'appli ajoute un carré menthe, sur fond indigo.

## Ton

Tutoiement, phrases courtes, exclamations rares et réservées aux gains : « Et bim ! », « Bim ! 36 Mo de moins », « Oups, je le récupère ».
