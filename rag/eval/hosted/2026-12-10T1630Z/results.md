# Hosted evaluation · 2026-12-10T16:30:45Z

Target: https://rag.xenoshin.com · commit `4d9274dcf9f71e0369a9b0a1ea8fe81b6f624226` · embed `gemini-embedding-2` · generation `gemini-3.5-flash-lite`

**18/21 passed.** Expected behavior was written in questions.json before this run.

| ID | Tests | Status | Pass | Citations | Answer | Problems |
|---|---|---|---|---|---|---|
| Q1 | direct fact | answered | yes | S1-worlds-2026#placement-worlds-1st, S1-worlds-2026#1, S1-worlds-2026#2 | The Celestleo archetype (or Celestleo's Pride) won the 2026 Elestrals World Championship [S1-worlds-2026#placement-worlds-1st; S1-worlds-2026#1; S1-worlds-2026#2]. It was won by Mike Thomas, who plays under the name Trishula. |  |
| Q2 | paraphrase | answered | yes | S1-worlds-2026#1 | The first Elestrals World Champion, Mike Thomas (who plays under the name Trishula), won with a Celestleo deck [S1-worlds-2026#1]. |  |
| Q3 | aggregate over a stated set | answered | yes | S1-worlds-2026#3 | Solar and Water were the elements most featured among the top Elestrals at Worlds because Celestleo's Pride and Fish Nexus led the field [S1-worlds-2026#3]. |  |
| Q4 | exact count (structured) | answered | yes | S2-premier-2026-10-24#deck-d-premier-2026-10-24-1, S2-premier-2026-10-24#4 | The October 24 Premier winning deck ran 3 copies of Gorgon's Gaze [S2-premier-2026-10-24#deck-d-premier-2026-10-24-1; S2-premier-2026-10-24#4]. |  |
| Q5 | deliberately absent | insufficient | yes |  | I don't have a source for that in my imported data. |  |
| Q6 | fact from author's note | answered | yes | S3-note-01#placement-columbus-1st, S3-note-01#2 | According to the author's notes, the Fish deck won the Columbus Open [S3-note-01#placement-columbus-1st; S3-note-01#2]. Player names are not stored. |  |
| Q7 | paraphrase + opinion attribution | answered | yes | S3-note-01#3 | According to the author's notes, the bosses that are all very difficult to beat are Celestleo, Dimenshen, Neandersloth, and Fish (as a whole) [S3-note-01#3]. |  |
| Q8 | relationship (one boss, two archetypes) | answered | yes | S3-note-02#boss-neandersloth-cokhione, S3-note-02#5, S3-note-02#2 | According to the author's notes, Neandersloth CoKhione is played by four archetypes: Dem Dio Hades, Dio Duggy, Hades Sloth, and Hades Trifernal/Sloth [S3-note-02#boss-neandersloth-cokhione]. Specifically, the Dionysus Duggy (Dio Duggy) archetype plays Neandersloth CoKhione, Duggabyss, or Centaurbor CoDionysus [S3-note-02#5], and the Hades Sloth archetype plays Neandersloth CoKhione [S3-note-02#2]. |  |
| C8 | missing decklist must not become zero | request_failed | yes |  | HTTP Error 404: Not Found |  |
| R1 | newest imported event (structured) | request_failed | **no** |  | HTTP Error 404: Not Found | expected an answer, got status request_failed; no citation from ['S5-premier-2026-11-21'] (cited []); answer missing 'Hermes Toolbox' |
| R2 | exact count from a newly imported decklist | request_failed | **no** |  | HTTP Error 404: Not Found | expected an answer, got status request_failed; no citation from ['S4-worlds-2026-decklist'] (cited []); answer missing '3' |
| R3 | coverage / latest event | answered | yes | S6-premier-2026-12-05#placement-p1 | The most recent tournament known is the December 5, 2026 Premier Webcam Tournament, which was hosted by Elestrals [S6-premier-2026-12-05#placement-p1]. |  |
| R4 | author note, definition | answered | yes | S3-note-03#3 | According to the author's notes, Hestia Spiders is a Hestia deck that incorporates Wind cards [S3-note-03#3]. It revolves around Kitemite and Parachne (both Champion of Hestia), aiming to swarm the board and deal maximum damage by combining Hestia's Hearth with Parachne's Battle Phase effect [S3-note-03#3]. |  |
| R5 | missing evidence: a scheduled event with no result yet (may say it is scheduled; must not name a winner) | insufficient | yes |  | I don't have a source for that in my imported data. |  |
| R6 | missing evidence: only the winner's list is imported | insufficient | yes |  | I don't have a source for that in my imported data. |  |
| R7 | missing evidence: card text is never stored | insufficient | yes |  | I don't have a source for that in my imported data. |  |
| R8 | prediction not supported by sources | insufficient | yes |  | I don't have a source for that in my imported data. |  |
| F1 | reader review 2026-12-10: newest event must be imported | answered | yes | S6-premier-2026-12-05#placement-p1 | The December 5, 2026 Premier Webcam Tournament was won by a Hades deck with Trifernal and Neandersloth [S6-premier-2026-12-05#placement-p1]. Player names are not stored. |  |
| F2 | reader review 2026-12-10: upcoming schedule | answered | yes | S7-upcoming-events#2 | The next Premier (Discord Premier) is on December 19, 2026 [S7-upcoming-events#2]. |  |
| F3 | exact count from the new decklist | answered | yes | S6-premier-2026-12-05#deck-d-premier-2026-12-05-1, S6-premier-2026-12-05#3 | The December 5 Premier winning deck ran 3 copies of Eternal Winter [S6-premier-2026-12-05#deck-d-premier-2026-12-05-1; S6-premier-2026-12-05#3]. |  |
| F4 | reader review 2026-12-10, exact wording: players call Premiers 'Discord Premiers' | withheld | **no** |  | I don't have a source for that in my imported data. | expected an answer, got status withheld; no citation from ['S7-upcoming-events'] (cited []); answer missing 'December 19' |
