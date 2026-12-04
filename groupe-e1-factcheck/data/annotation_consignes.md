# Consignes d'annotation

Pour un membre du groupe, à la main. Fiche : `annotation_vierge.csv` (séparateur `;`).

## But

Juger si chaque affirmation est **vraie**, d'après des sources que vous lisez vous-même. Il ne s'agit pas de deviner ce que le programme répondra.

## Avant de commencer

- Ne lisez ni `results.json`, ni la page web, ni le notebook pour ces affirmations.
- N'utilisez ni Wikidata, ni Wikipédia, ni un site qui les recopie, ni l'article qui porte l'affirmation.
- Ne demandez pas le verdict à un assistant d'IA.

## Sources admises

- institut statistique officiel (Insee, Office fédéral de la statistique…) ;
- institut géographique ou hydrologique officiel ;
- propriétaire, exploitant ou maître d'ouvrage de l'édifice ou du musée (rapport annuel, communiqué) ;
- à défaut, un autre média **qui cite sa source**, en l'indiquant dans la justification.

## Verdicts

| Verdict | Quand |
|---|---|
| `confirme` | la source donne la même valeur, à la précision écrite près, pour la même date et le même périmètre |
| `nuance` | valeur proche mais pas à cette précision, ou date ou périmètre légèrement différents |
| `infirme` | la source contredit nettement la valeur |
| `inverifiable` | aucune source admise trouvée pour cette date ou ce périmètre |

Notez la valeur lue, l'adresse de la source, une phrase de justification, votre pseudo et la date. A11 et A12 : vérifiez aussi les mentions légales du Journal Catalan et écrivez le résultat dans la justification.
