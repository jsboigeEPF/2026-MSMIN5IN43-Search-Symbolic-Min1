window.RESULTS = [
 {
  "verdict": "inverifiable",
  "valeur": "4 805,59 m (autre période)",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q12495 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q19675 p:P1174 psv:P1174 psn:P1174)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q456 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q668 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "Wikidata n'a aucune valeur pour 2026 : la valeur affichée ne permet ni de confirmer ni d'infirmer.",
   "Valeur datée du 2023-10-05.",
   "6 déclarations dans Wikidata, 1 retenue(s)."
  ],
  "consulte_le": "2026-12-04",
  "id": "A1",
  "texte": "Le mont Blanc a été mesuré à 4 807,47 m en septembre 2026.",
  "origine": "media",
  "statut": "Retenue",
  "source": "L'Info Durable (AFP)",
  "url": "https://www.linfodurable.fr/le-mont-blanc-mesure-480747-metres-188-metre-de-plus-quen-2023-selon-des-geometres-experts-59361",
  "date_source": "2026-10-14",
  "citation": "a été mesuré en septembre 2026 à 4.807,47 mètres",
  "verification": {
   "type": "valeur",
   "entite": "Q583",
   "propriete": "P2044",
   "libelle": "mont Blanc",
   "unite": "Q11573",
   "valeur": 4807.47,
   "symbole": "m",
   "annee": 2026,
   "tolerance": 0.0001
  }
 },
 {
  "verdict": "inverifiable",
  "valeur": "68 605 616 habitants (autre période)",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q12495 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q19675 p:P1174 psv:P1174 psn:P1174)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q456 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q668 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "Wikidata n'a aucune valeur pour 2026 : la valeur affichée ne permet ni de confirmer ni d'infirmer.",
   "Valeur datée du 2025-01-01.",
   "66 déclarations dans Wikidata, 1 retenue(s)."
  ],
  "consulte_le": "2026-12-04",
  "id": "A2",
  "texte": "La France compte 69,1 millions d'habitants au 1er janvier 2026.",
  "origine": "media",
  "statut": "Retenue",
  "source": "CB News",
  "url": "https://www.cbnews.fr/cb/demographie-premier-solde-naturel-negatif-seconde-guerre-mondiale",
  "date_source": "2026-01-20",
  "citation": "La population de la France est estimée, par l’Insee, à 69,1 millions d’habitants au 1ᵉʳ janvier 2026",
  "verification": {
   "type": "valeur",
   "entite": "Q142",
   "propriete": "P1082",
   "libelle": "France",
   "unite": "Q199",
   "valeur": 69100000,
   "symbole": "habitants",
   "annee": 2026
  },
  "recoupement": {
   "texte": "Insee : 69 082 000 habitants au 1er janvier 2026 (donnée provisoire), compatible avec 69,1 millions.",
   "url": "https://www.insee.fr/fr/statistiques/5225246"
  }
 },
 {
  "verdict": "inverifiable",
  "valeur": "2 825 000 visiteurs (autre période)",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q12495 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q19675 p:P1174 psv:P1174 psn:P1174)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q456 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q668 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "Wikidata n'a aucune valeur pour 2024 : la valeur affichée ne permet ni de confirmer ni d'infirmer.",
   "Valeur datée du 2021-01-01.",
   "28 déclarations dans Wikidata, 1 retenue(s)."
  ],
  "consulte_le": "2026-12-04",
  "id": "A3",
  "texte": "Le Louvre a reçu 8,7 millions de visiteurs en 2024.",
  "origine": "media",
  "statut": "Retenue",
  "source": "La Libre (AFP)",
  "url": "https://www.lalibre.be/culture/arts/2025/01/06/presque-autant-de-visiteurs-au-louvre-en-2024-malgre-la-parenthese-jo-PM52HABDTFAF5DWDVJL3UF4DJQ/",
  "date_source": "2025-01-06",
  "citation": "La fréquentation du musée du Louvre s'est quasiment maintenue en 2024, à 8,7 millions de visiteurs",
  "verification": {
   "type": "valeur",
   "entite": "Q19675",
   "propriete": "P1174",
   "libelle": "musée du Louvre",
   "unite": "Q199",
   "valeur": 8700000,
   "symbole": "visiteurs",
   "annee": 2024,
   "tolerance": 0.01
  }
 },
 {
  "verdict": "inverifiable",
  "valeur": "1 326 093 247 habitants (autre période)",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q12495 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q19675 p:P1174 psv:P1174 psn:P1174)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q456 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q668 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "Wikidata n'a aucune valeur pour 2023 : la valeur affichée ne permet ni de confirmer ni d'infirmer.",
   "Valeur datée du 2020-07-01.",
   "60 déclarations dans Wikidata, 1 retenue(s)."
  ],
  "consulte_le": "2026-12-04",
  "id": "A4",
  "texte": "L'Inde comptera 1,429 milliard d'habitants mi-2023.",
  "origine": "media",
  "statut": "Retenue",
  "source": "La Libre (AFP)",
  "url": "https://www.lalibre.be/economie/conjoncture/2023/04/19/linde-sera-bientot-le-pays-le-plus-peuple-du-monde-devant-la-chine-6VJQ7BTLLJEIZOSMH3AGUFGRNQ/",
  "date_source": "2023-04-19",
  "citation": "Selon les estimations de l'ONU, l'Inde comptera 1,429 milliard d'habitants au milieu de cette année",
  "verification": {
   "type": "valeur",
   "entite": "Q668",
   "propriete": "P1082",
   "libelle": "Inde",
   "unite": "Q199",
   "valeur": 1429000000,
   "symbole": "habitants",
   "annee": 2023
  }
 },
 {
  "verdict": "inverifiable",
  "valeur": "31 760 000 habitants (autre période)",
  "requete": "SELECT DISTINCT ?name ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?searched ?name ?direct ?prop ?psv ?psn) {\n    (\"Jabodetabek\"@fr \"Jabodetabek\" wdt:P1082 p:P1082 psv:P1082 psn:P1082)\n    (\"Jabodetabek\"@en \"Jabodetabek\" wdt:P1082 p:P1082 psv:P1082 psn:P1082)\n    (\"Jabodetabek\"@mul \"Jabodetabek\" wdt:P1082 p:P1082 psv:P1082 psn:P1082)\n    (\"viaduc de Millau\"@fr \"viaduc de Millau\" wdt:P2048 p:P2048 psv:P2048 psn:P2048)\n    (\"viaduc de Millau\"@en \"viaduc de Millau\" wdt:P2048 p:P2048 psv:P2048 psn:P2048)\n    (\"viaduc de Millau\"@mul \"viaduc de Millau\" wdt:P2048 p:P2048 psv:P2048 psn:P2048)\n  }\n  ?entity rdfs:label ?searched ; ?direct [] .\n  BIND(STR(?searched) AS ?label)\n  ?entity ?prop ?statement .\n  ?statement wikibase:rank ?rank ;\n             ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n  OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n  OPTIONAL { ?statement pq:P585 ?date . }\n  OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n}",
  "incertitudes": [
   "Wikidata n'a aucune valeur pour 2025 : la valeur affichée ne permet ni de confirmer ni d'infirmer.",
   "Valeur datée du 2016-01-01."
  ],
  "consulte_le": "2026-12-04",
  "id": "A5",
  "texte": "Jakarta compte près de 42 millions d'habitants dans son aire métropolitaine.",
  "origine": "media",
  "statut": "Retenue",
  "source": "lepetitjournal.com",
  "url": "https://lepetitjournal.com/jakarta/actualites/avec-42-millions-dhabitants-jakarta-devient-la-premiere-megalopole-mondiale-428357",
  "date_source": "2025-11-25",
  "citation": "avec près de 42 millions d’habitants dans son aire métropolitaine",
  "verification": {
   "type": "valeur",
   "nom": "Jabodetabek",
   "propriete": "P1082",
   "libelle": "Jabodetabek",
   "unite": "Q199",
   "valeur": 42000000,
   "symbole": "habitants",
   "annee": 2025,
   "tolerance": 0.03
  }
 },
 {
  "verdict": "nuance",
  "valeur": "1. Nil (6 650 km) ; 2. Amazone (6 400 km) ; 3. Yangzi Jiang (6 300 km)",
  "requete": "SELECT ?item ?label ?statement ?rank ?value WHERE {\n  { ?item wdt:P31 wd:Q4022 . } UNION { VALUES ?item { wd:Q3392 wd:Q3783 } }\n  ?item p:P2043 ?statement .\n  ?statement wikibase:rank ?rank ; psn:P2043 [ wikibase:quantityAmount ?value ] .\n  FILTER(?value > 5000000 && ?rank != wikibase:DeprecatedRank)\n  OPTIONAL { ?item rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n}\nORDER BY DESC(?value)",
  "incertitudes": [
   "La vérification ne porte que sur le rang de l'Amazone : elle ne teste ni « de peu » ni la réserve « semble ».",
   "Périmètre : instances directes de « rivière » (Q4022) de plus de 5 000 km, plus le Nil et l'Amazone.",
   "Les valeurs comparées peuvent dater d'années différentes.",
   "Classement sensible à la valeur retenue face à : Nil.",
   "Amazone : plusieurs valeurs (6 400, 6 436, 6 800, 6 992 km).",
   "Position trouvée pour Amazone : 2."
  ],
  "consulte_le": "2026-12-04",
  "id": "A6",
  "texte": "L'Amazone semble être le plus long fleuve au monde, devançant de peu le Nil.",
  "origine": "media",
  "statut": "Retenue",
  "source": "Futura-Sciences",
  "url": "https://www.futura-sciences.com/planete/questions-reponses/environnement-plus-long-fleuve-monde-8396/",
  "date_source": "2018-03-10",
  "citation": "L’Amazone semble être le plus long fleuve au monde, devançant de peu le Nil.",
  "verification": {
   "type": "classement",
   "requete": "fleuves",
   "entite": "Q3783",
   "libelle": "Amazone",
   "position": 1,
   "facteur": 0.001,
   "symbole": "km",
   "perimetre": "Périmètre : instances directes de « rivière » (Q4022) de plus de 5 000 km, plus le Nil et l'Amazone.",
   "reserve": "La vérification ne porte que sur le rang de l'Amazone : elle ne teste ni « de peu » ni la réserve « semble »."
  }
 },
 {
  "verdict": "confirme",
  "valeur": "828 m",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q12495 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q19675 p:P1174 psv:P1174 psn:P1174)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q456 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q668 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "La valeur retenue n'est pas datée dans Wikidata.",
   "3 déclarations dans Wikidata, 1 retenue(s).",
   "Écart relatif minimal : 0,00 % (tolérance : 0,5 %)."
  ],
  "consulte_le": "2026-12-04",
  "id": "A7",
  "texte": "La Burj Khalifa mesure 828 m.",
  "origine": "media",
  "statut": "Retenue",
  "source": "TourMaG",
  "url": "https://www.tourmag.com/Burj-Khalifa-la-tour-de-tous-les-records-_a116625.html",
  "date_source": "2022-12-16",
  "citation": "Elle fait 828 mètres de haut après 6 ans de labeur",
  "verification": {
   "type": "valeur",
   "entite": "Q12495",
   "propriete": "P2048",
   "libelle": "Burj Khalifa",
   "unite": "Q11573",
   "valeur": 828,
   "symbole": "m"
  }
 },
 {
  "verdict": "confirme",
  "valeur": "522 228 habitants",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q12495 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q19675 p:P1174 psv:P1174 psn:P1174)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q456 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q668 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "Valeur datée du 2020-01-01.",
   "9 déclarations dans Wikidata, 1 retenue(s).",
   "Écart relatif minimal : 0,00 % (tolérance : 0,5 %)."
  ],
  "consulte_le": "2026-12-04",
  "id": "A8",
  "texte": "En 2020, Lyon comptait 522 228 habitants.",
  "origine": "media",
  "statut": "Retenue",
  "source": "Le Bonbon",
  "url": "https://www.lebonbon.fr/lyon/news/lyon-perdre-place-troisieme-ville-france/",
  "date_source": "2023-01-04",
  "citation": "Le dernier rapport avance une population de 522 228 habitants en 2020 à Lyon.",
  "verification": {
   "type": "valeur",
   "entite": "Q456",
   "propriete": "P1082",
   "libelle": "Lyon",
   "unite": "Q199",
   "valeur": 522228,
   "symbole": "habitants",
   "annee": 2020
  }
 },
 {
  "verdict": "infirme",
  "valeur": "viaduc de Millau : 343 m ; tour Eiffel : 330 m ; écart : 13 m",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q12495 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q19675 p:P1174 psv:P1174 psn:P1174)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q456 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q668 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}\n\nSELECT DISTINCT ?name ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?searched ?name ?direct ?prop ?psv ?psn) {\n    (\"Jabodetabek\"@fr \"Jabodetabek\" wdt:P1082 p:P1082 psv:P1082 psn:P1082)\n    (\"Jabodetabek\"@en \"Jabodetabek\" wdt:P1082 p:P1082 psv:P1082 psn:P1082)\n    (\"Jabodetabek\"@mul \"Jabodetabek\" wdt:P1082 p:P1082 psv:P1082 psn:P1082)\n    (\"viaduc de Millau\"@fr \"viaduc de Millau\" wdt:P2048 p:P2048 psv:P2048 psn:P2048)\n    (\"viaduc de Millau\"@en \"viaduc de Millau\" wdt:P2048 p:P2048 psv:P2048 psn:P2048)\n    (\"viaduc de Millau\"@mul \"viaduc de Millau\" wdt:P2048 p:P2048 psv:P2048 psn:P2048)\n  }\n  ?entity rdfs:label ?searched ; ?direct [] .\n  BIND(STR(?searched) AS ?label)\n  ?entity ?prop ?statement .\n  ?statement wikibase:rank ?rank ;\n             ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n  OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n  OPTIONAL { ?statement pq:P585 ?date . }\n  OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n}",
  "incertitudes": [
   "viaduc de Millau — La valeur retenue n'est pas datée dans Wikidata.",
   "tour Eiffel — La valeur retenue n'est pas datée dans Wikidata.",
   "tour Eiffel — Périmètre à vérifier : la valeur retenue s'applique à la partie « hauteur au sommet (Q26970842) ».",
   "tour Eiffel — 3 déclarations dans Wikidata, 1 retenue(s).",
   "Le dépassement lui-même est exact ; c'est l'écart annoncé qui ne l'est pas."
  ],
  "consulte_le": "2026-12-04",
  "id": "A9",
  "texte": "Le viaduc de Millau (343 m) dépasse la tour Eiffel de 19 m.",
  "origine": "media",
  "statut": "Retenue",
  "source": "France.fr (site touristique, pas un média)",
  "url": "https://www.france.fr/en/article/viaduc-millau/",
  "date_source": "mis à jour 2024-03-13",
  "citation": "Maximum height: 343 m, 19 m higher than the Eiffel Tower",
  "verification": {
   "type": "ecart",
   "gauche": {
    "nom": "viaduc de Millau",
    "propriete": "P2048",
    "libelle": "viaduc de Millau",
    "unite": "Q11573"
   },
   "droite": {
    "entite": "Q243",
    "propriete": "P2048",
    "libelle": "tour Eiffel",
    "unite": "Q11573"
   },
   "valeur": 19,
   "marge": 1,
   "symbole": "m"
  }
 },
 {
  "verdict": "confirme",
  "valeur": "4 805,59 m",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q12495 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q19675 p:P1174 psv:P1174 psn:P1174)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q456 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q668 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "Valeur datée du 2023-10-05.",
   "6 déclarations dans Wikidata, 1 retenue(s).",
   "Écart relatif minimal : 0,00 % (tolérance : 0,01 %)."
  ],
  "consulte_le": "2026-12-04",
  "id": "A10",
  "texte": "Le mont Blanc a été mesuré à 4 805,59 m en septembre 2023.",
  "origine": "media",
  "statut": "Retenue",
  "source": "La Libre (Belga)",
  "url": "https://www.lalibre.be/international/europe/2023/10/05/le-mont-blanc-mesure-222-metres-de-moins-quen-2021-F755KUCYNJB2DB7JZRC4JEF64Y/",
  "date_source": "2023-10-05",
  "citation": "a été mesuré en septembre 2023 à 4.805,59 mètres",
  "verification": {
   "type": "valeur",
   "entite": "Q583",
   "propriete": "P2044",
   "libelle": "mont Blanc",
   "unite": "Q11573",
   "valeur": 4805.59,
   "symbole": "m",
   "annee": 2023,
   "tolerance": 0.0001
  }
 },
 {
  "verdict": "confirme",
  "valeur": "330 m",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q142 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q17 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q17 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q183 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q90 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "La valeur retenue n'est pas datée dans Wikidata.",
   "Périmètre à vérifier : la valeur retenue s'applique à la partie « hauteur au sommet (Q26970842) ».",
   "3 déclarations dans Wikidata, 1 retenue(s).",
   "Écart relatif minimal : 0,00 % (tolérance : 0,5 %)."
  ],
  "consulte_le": "2026-12-04",
  "id": "T1",
  "texte": "La tour Eiffel mesure 330 m.",
  "teste": "Cas nominal",
  "origine": "test",
  "verification": {
   "type": "valeur",
   "entite": "Q243",
   "propriete": "P2048",
   "libelle": "tour Eiffel",
   "unite": "Q11573",
   "valeur": 330,
   "symbole": "m"
  }
 },
 {
  "verdict": "confirme",
  "valeur": "4 805,59 m",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q142 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q17 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q17 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q183 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q90 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "Valeur datée du 2023-10-05.",
   "6 déclarations dans Wikidata, 1 retenue(s).",
   "Écart relatif minimal : 0,09 % (tolérance : 0,5 %)."
  ],
  "consulte_le": "2026-12-04",
  "id": "T2",
  "texte": "Le mont Blanc culmine à 4 810 m.",
  "teste": "Arrondi, mesures variables selon l'année",
  "origine": "test",
  "verification": {
   "type": "valeur",
   "entite": "Q583",
   "propriete": "P2044",
   "libelle": "mont Blanc",
   "unite": "Q11573",
   "valeur": 4810,
   "symbole": "m"
  }
 },
 {
  "verdict": "infirme",
  "valeur": "2 103 778 habitants",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q142 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q17 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q17 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q183 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q90 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "Valeur datée du 2023-01-01.",
   "10 déclarations dans Wikidata, 1 retenue(s).",
   "Écart relatif minimal : 137,67 % (tolérance : 0,5 %)."
  ],
  "consulte_le": "2026-12-04",
  "id": "T3",
  "texte": "Paris compte 5 millions d'habitants.",
  "teste": "Périmètre : commune ou agglomération",
  "origine": "test",
  "verification": {
   "type": "valeur",
   "entite": "Q90",
   "propriete": "P1082",
   "libelle": "Paris",
   "unite": "Q199",
   "valeur": 5000000,
   "symbole": "habitants"
  }
 },
 {
  "verdict": "confirme",
  "valeur": "60 911 057 habitants",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q142 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q17 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q17 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q183 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q90 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "Valeur datée du 2000-01-01.",
   "66 déclarations dans Wikidata, 1 retenue(s).",
   "Écart relatif minimal : 1,50 % (tolérance : 3 %)."
  ],
  "consulte_le": "2026-12-04",
  "id": "T4",
  "texte": "La France comptait environ 60 millions d'habitants en 2000.",
  "teste": "Valeur datée",
  "origine": "test",
  "verification": {
   "type": "valeur",
   "entite": "Q142",
   "propriete": "P1082",
   "libelle": "France",
   "unite": "Q199",
   "valeur": 60000000,
   "symbole": "habitants",
   "annee": 2000,
   "tolerance": 0.03
  }
 },
 {
  "verdict": "confirme",
  "valeur": "France : 643 801 km² ; Allemagne : 357 587,77 km²",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q142 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q17 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q17 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q183 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q90 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "France — La valeur retenue n'est pas datée dans Wikidata.",
   "Allemagne — La valeur retenue n'est pas datée dans Wikidata.",
   "Allemagne — 3 déclarations dans Wikidata, 1 retenue(s).",
   "Sans qualificateur, Wikidata ne précise pas le périmètre des valeurs (métropole, outre-mer, eaux…)."
  ],
  "consulte_le": "2026-12-04",
  "id": "T5",
  "texte": "La France est plus grande que l'Allemagne.",
  "teste": "Comparaison, métropole ou outre-mer",
  "origine": "test",
  "verification": {
   "type": "comparaison",
   "gauche": {
    "entite": "Q142",
    "propriete": "P2046",
    "libelle": "France",
    "unite": "Q25343"
   },
   "droite": {
    "entite": "Q183",
    "propriete": "P2046",
    "libelle": "Allemagne",
    "unite": "Q25343"
   },
   "facteur": 1e-06,
   "symbole": "km²"
  }
 },
 {
  "verdict": "confirme",
  "valeur": "327,5 hab./km²",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q142 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q17 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q17 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q183 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q90 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "Population — Valeur datée du 2024-10-01.",
   "Population — 37 déclarations dans Wikidata, 1 retenue(s).",
   "Superficie — Valeur datée du 2026-07-01.",
   "Superficie — 2 déclarations dans Wikidata, 1 retenue(s).",
   "Densité calculée à partir de deux déclarations qui peuvent différer de date."
  ],
  "consulte_le": "2026-12-04",
  "id": "T6",
  "texte": "La densité du Japon dépasse 300 hab./km².",
  "teste": "Calcul en plusieurs étapes, unités",
  "origine": "test",
  "verification": {
   "type": "densite",
   "population": {
    "entite": "Q17",
    "propriete": "P1082",
    "libelle": "Japon",
    "unite": "Q199"
   },
   "superficie": {
    "entite": "Q17",
    "propriete": "P2046",
    "libelle": "Japon",
    "unite": "Q25343"
   },
   "seuil": 300
  }
 },
 {
  "verdict": "infirme",
  "valeur": "1. Paris (2 103 778 hab.) ; 2. Marseille (886 040 hab.) ; 3. Lyon (519 127 hab.)",
  "requete": "SELECT ?item ?label ?value WHERE {\n  {\n    SELECT ?item (MAX(?population) AS ?value) WHERE {\n      ?item wdt:P374 ?insee ; wdt:P1082 ?population .\n      FILTER(?population > 150000)\n      FILTER(!REGEX(?insee, \"^(751(0[1-9]|1[0-9]|20)|132(0[1-9]|1[0-6])|6938[1-9])$\"))\n      FILTER NOT EXISTS { ?item wdt:P576 ?end . }\n    }\n    GROUP BY ?item\n  }\n  OPTIONAL { ?item rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n}\nORDER BY DESC(?value)",
  "incertitudes": [
   "Périmètre : communes (code INSEE, non dissoutes, arrondissements municipaux de Paris, Lyon et Marseille exclus) de plus de 150 000 habitants.",
   "Les valeurs comparées peuvent dater d'années différentes.",
   "Position trouvée pour Lyon : 3."
  ],
  "consulte_le": "2026-12-04",
  "id": "T7",
  "texte": "Lyon est la deuxième commune la plus peuplée de France.",
  "teste": "Classement, définition de la classe",
  "origine": "test",
  "verification": {
   "type": "classement",
   "requete": "communes",
   "entite": "Q456",
   "libelle": "Lyon",
   "position": 2,
   "facteur": 1,
   "symbole": "hab.",
   "perimetre": "Périmètre : communes (code INSEE, non dissoutes, arrondissements municipaux de Paris, Lyon et Marseille exclus) de plus de 150 000 habitants."
  }
 },
 {
  "verdict": "nuance",
  "valeur": "1. Nil (6 650 km) ; 2. Amazone (6 400 km) ; 3. Yangzi Jiang (6 300 km)",
  "requete": "SELECT ?item ?label ?statement ?rank ?value WHERE {\n  { ?item wdt:P31 wd:Q4022 . } UNION { VALUES ?item { wd:Q3392 wd:Q3783 } }\n  ?item p:P2043 ?statement .\n  ?statement wikibase:rank ?rank ; psn:P2043 [ wikibase:quantityAmount ?value ] .\n  FILTER(?value > 5000000 && ?rank != wikibase:DeprecatedRank)\n  OPTIONAL { ?item rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n}\nORDER BY DESC(?value)",
  "incertitudes": [
   "Périmètre : instances directes de « rivière » (Q4022) de plus de 5 000 km, plus le Nil et l'Amazone.",
   "Les valeurs comparées peuvent dater d'années différentes.",
   "Classement sensible à la valeur retenue face à : Amazone.",
   "Amazone : plusieurs valeurs (6 400, 6 436, 6 800, 6 992 km).",
   "Position trouvée pour Nil : 1."
  ],
  "consulte_le": "2026-12-04",
  "id": "T8",
  "texte": "Le Nil est le plus long fleuve du monde.",
  "teste": "Valeurs concurrentes, contradiction possible",
  "origine": "test",
  "verification": {
   "type": "classement",
   "requete": "fleuves",
   "entite": "Q3392",
   "libelle": "Nil",
   "position": 1,
   "facteur": 0.001,
   "symbole": "km",
   "perimetre": "Périmètre : instances directes de « rivière » (Q4022) de plus de 5 000 km, plus le Nil et l'Amazone."
  }
 },
 {
  "verdict": "inverifiable",
  "valeur": null,
  "requete": null,
  "incertitudes": [
   "« La boulangerie du coin » ne désigne aucune entité identifiable : aucune requête envoyée."
  ],
  "consulte_le": null,
  "id": "T9",
  "texte": "La boulangerie du coin emploie 12 personnes.",
  "teste": "Donnée absente",
  "origine": "test",
  "verification": {
   "type": "sans_entite",
   "raison": "« La boulangerie du coin » ne désigne aucune entité identifiable : aucune requête envoyée."
  }
 },
 {
  "verdict": "infirme",
  "valeur": "330 m",
  "requete": "SELECT ?entity ?label ?prop ?statement ?rank ?raw ?rawUnit ?norm ?normUnit ?date ?part ?partLabel WHERE {\n  VALUES (?entity ?prop ?psv ?psn) {\n    (wd:Q142 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q142 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q17 p:P1082 psv:P1082 psn:P1082)\n    (wd:Q17 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q183 p:P2046 psv:P2046 psn:P2046)\n    (wd:Q243 p:P2048 psv:P2048 psn:P2048)\n    (wd:Q583 p:P2044 psv:P2044 psn:P2044)\n    (wd:Q90 p:P1082 psv:P1082 psn:P1082)\n  }\n  OPTIONAL { ?entity rdfs:label ?label . FILTER(LANG(?label) IN (\"fr\", \"mul\")) }\n  OPTIONAL {\n    ?entity ?prop ?statement .\n    ?statement wikibase:rank ?rank ;\n               ?psv [ wikibase:quantityAmount ?raw ; wikibase:quantityUnit ?rawUnit ] .\n    OPTIONAL { ?statement ?psn [ wikibase:quantityAmount ?norm ; wikibase:quantityUnit ?normUnit ] . }\n    OPTIONAL { ?statement pq:P585 ?date . }\n    OPTIONAL { ?statement pq:P518 ?part . OPTIONAL { ?part rdfs:label ?partLabel . FILTER(LANG(?partLabel) IN (\"fr\", \"mul\")) } }\n  }\n}",
  "incertitudes": [
   "La valeur retenue n'est pas datée dans Wikidata.",
   "Périmètre à vérifier : la valeur retenue s'applique à la partie « hauteur au sommet (Q26970842) ».",
   "3 déclarations dans Wikidata, 1 retenue(s).",
   "Écart d'au moins un facteur 10 : valeur aberrante ou erreur d'unité probable.",
   "Écart relatif minimal : 9900,00 % (tolérance : 0,5 %)."
  ],
  "consulte_le": "2026-12-04",
  "id": "T10",
  "texte": "La tour Eiffel mesure 33 000 m.",
  "teste": "Valeur aberrante, erreur d'unité",
  "origine": "test",
  "verification": {
   "type": "valeur",
   "entite": "Q243",
   "propriete": "P2048",
   "libelle": "tour Eiffel",
   "unite": "Q11573",
   "valeur": 33000,
   "symbole": "m"
  }
 }
];
window.CONTRADICTION = {"actuel": [{"fleuve": "Amazone", "km": 6400.0, "prefere": true}, {"fleuve": "Amazone", "km": 6436.0, "prefere": false}, {"fleuve": "Amazone", "km": 6800.0, "prefere": false}, {"fleuve": "Amazone", "km": 6992.15, "prefere": false}, {"fleuve": "Nil", "km": 6650.0, "prefere": true}], "historique": [{"date": "2015-09-09", "fleuve": "Nil", "km": 6853.0, "revid": 249849213}, {"date": "2015-10-21", "fleuve": "Amazone", "km": 6992.0, "revid": 260686539}, {"date": "2016-05-10", "fleuve": "Amazone", "km": 6400.0, "revid": 334758809}, {"date": "2016-05-20", "fleuve": "Amazone", "km": 6800.0, "revid": 338861872}, {"date": "2016-05-21", "fleuve": "Amazone", "km": 6992.15, "revid": 339016253}, {"date": "2016-05-21", "fleuve": "Amazone", "km": 6436.0, "revid": 339020228}, {"date": "2019-03-20", "fleuve": "Nil", "km": 6690.0, "revid": 889067328}, {"date": "2022-07-18", "fleuve": "Nil", "km": 6650.0, "revid": 1681383524}], "rangs": [{"fleuve": "Amazone", "km": 6400.0, "evenement": "normal -> preferred", "date": "2019-06-14", "revid": 962581756, "exact": true}, {"fleuve": "Nil", "km": 6650.0, "evenement": "créée au rang preferred", "date": "2022-07-18", "revid": 1681383524, "exact": true}], "sources": [{"fleuve": "Amazone", "km": 6400.0, "rang": "preferred", "references": ["http://global.britannica.com/place/Amazon-River"], "vu_le": "2022-08-24"}, {"fleuve": "Amazone", "km": 6436.0, "rang": "normal", "references": ["https://www.cia.gov/library/publications/the-world-factbook/fields/2093.html"], "vu_le": "2022-08-24"}, {"fleuve": "Amazone", "km": 6800.0, "rang": "normal", "references": ["http://news.nationalgeographic.com/news/2007/06/070619-amazon-river.html"], "vu_le": "2022-08-24"}, {"fleuve": "Amazone", "km": 6992.15, "rang": "normal", "references": ["https://web.archive.org/web/20110411011122/http://www.inpe.br/ingles/news/news_dest29.php", "http://www.ltid.inpe.br/Panamazonia/Publicacoes/2010_12/Martini_et_al_Amazonas_Nilo_SELPER_Havana_2008.doc"], "vu_le": "2022-08-24"}, {"fleuve": "Nil", "km": 6650.0, "rang": "preferred", "references": ["P248 Q455"], "vu_le": "2026-09-05"}]};
