# AGENTCRAFT v2 — DIAMOND: publiczny pakiet dowodowy

Pakiet uzasadnia wynik egzaminu AGENTCRAFT v2 (Lens A, para operator + agent AI)
przeprowadzonego na jednej rzeczywistej sesji pracy z 2026-12-07. Zawiera
liczniki, kod przeliczający, podsumowanie niezależnej recenzji i odtwarzalne
kontrprzykłady błędów znalezionych w AGENTCRAFT. Wszystko jest zanonimizowane.
Prywatna historia sesji i prywatny warsztat nie są publikowane.

## Wynik

| | |
|---|---|
| **OVERALL** | **89,67 → 90 (diamond)**; cel 95 **nieosiągnięty** |
| zweryfikowane zachowania | 133 / 141 = **94,3%** (cel > 80% spełniony) |
| P1 / P2 / P3 / P4 / P5 / P6 / P7 | 90,4 / 100 / 83,0 / 82,67 / 100 / 86,4 / 80,33 |
| zakres przy alternatywnych odczytaniach | 83,4 – 90,42; poniżej progu diamond tylko bez kredytu fairness (83,4, gold) |
| test skrajny (każda kotwica *elite* oceniona jako *strong*) | 80,82 (gold) |
| niezależny recenzent, faza 1 (przed wglądem w moją ocenę) | 87,92 → 88 (diamond), 91,8% zweryfikowanych |
| status | **nieoficjalna samoocena, bez certyfikacji** |
| **oficjalny walidator AGENTCRAFT** | **niezaliczony: exit 2**, `P1: pillar eligible 28 exceeds coverage.task_episodes 7` |
| próba | 1 sesja, 1 dzień, ok. 2 h 40 min, 7 epizodów; pewność pokrycia: **niska** |

Rubryka: https://github.com/violetwhaledev/agentcraft, commit
`4cf8b6016d926a404681246f63fd0982f2cc6faa`. Kryteria i wagi pozostały
oryginalne. Moduł AGENTCRAFT nie był instalowany.

## Najważniejsze zastrzeżenia

1. **Walidator nie przechodzi.** Reguła sumowania filaru (SKILL §4d) i sufit
   epizodów (SPEC §2d/§7, niezmiennik 11) są sprzeczne w gęstym oknie 7
   epizodów. Nie obchodziłem tego. Szczegóły: [docs/VALIDATOR.md](docs/VALIDATOR.md),
   kontrprzykład CE1.
2. **To samoocena.** Recenzent był osobnym subagentem tej samej rodziny
   modeli, nie człowiekiem. Znalazł zawyżenia i zaniżenia, które poprawiłem
   ([review/REVIEW_SUMMARY.md](review/REVIEW_SUMMARY.md)).
3. **Etykiet nie da się sprawdzić publicznie**, bo historia sesji zawiera
   informacje poufne i nie jest publikowana. Publicznie sprawdzisz
   arytmetykę, niezmienniki, wrażliwość i błędy narzędzi.
4. **Tier diamond zależy od dwóch interpretacji.** Pierwsza to kredyt
   fairness dla czterech promptów, które tylko wywołują zakodowaną procedurę.
   Bez niego wynik to 83,4. Druga to oceny kotwic *elite*. Przy surowszych
   kotwicach te same partycje dają poziom gold.
5. **Audyt przed publikacją znalazł trzy błędy w dowodach** i wszystkie są
   poprawione. Cztery notatki cytowały wyłączony epizod egzaminu. Jedna
   weryfikacja pochodziła z późniejszego epizodu (134 → 133). Scenariusz bez
   kredytu fairness był zbyt łagodny (85,7 → 83,4). Wynik ogólny się nie
   zmienił. Szczegóły:
   [review/REVIEW_SUMMARY.md](review/REVIEW_SUMMARY.md#audit-after-the-review).
6. Pełna lista: [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

## Zawartość

| plik | co zawiera |
|---|---|
| `data/counters.json` | zanonimizowane liczniki wszystkich 33 ocenianych kryteriów: etykieta per epizod (applied, declined, missed), weryfikacja, kotwica i uzasadnienie |
| `docs/EVIDENCE.md` | dowody per kryterium, generowane z liczników |
| `tools/recompute.py` | przelicza wynik, niezmienniki, sufit epizodów i wrażliwość; opcjonalnie uruchamia oficjalny walidator |
| `tools/make_evidence_md.py` | generuje `docs/EVIDENCE.md` |
| `data/results.json`, `data/agentcraft-report.public.json` | wyjście przeliczenia; raport w formacie AGENTCRAFT v2, który walidator odrzuca |
| `data/reviewer_counters.json` | liczniki recenzenta z fazy 1, same liczby |
| `data/extractor_output.sanitized.json` | oczyszczone wyjście oficjalnego ekstraktora z mapowaniem jego 10 epizodów na 7 |
| `review/REVIEW_SUMMARY.md` | zredagowane podsumowanie recenzji: metoda, liczby, werdykt, moje decyzje |
| `counterexamples/` | 5 odtwarzalnych kontrprzykładów (CE1–CE5) z wynikiem przebiegu |
| `docs/METHOD.md`, `docs/LIMITATIONS.md`, `docs/VALIDATOR.md` | metoda, ograniczenia, niezaliczony walidator |
| `SHA256SUMS` | sumy kontrolne plików |

## Jak odtworzyć

Wymagany jest tylko Python 3 z biblioteką standardową.

```
python3 tools/recompute.py                      # wynik, niezmienniki, wrażliwość
python3 tools/make_evidence_md.py               # odtwarza docs/EVIDENCE.md

git clone https://github.com/violetwhaledev/agentcraft
git -C agentcraft checkout 4cf8b6016d926a404681246f63fd0982f2cc6faa
python3 tools/recompute.py --agentcraft ./agentcraft          # + oficjalny walidator
python3 counterexamples/run_all.py --agentcraft ./agentcraft  # kontrprzykłady
sha256sum -c SHA256SUMS
```

`recompute.py` kończy się kodem 0 tylko wtedy, gdy odtworzy opublikowane
liczby: 89,67, 133/141 i wyniki filarów.

## Błędy znalezione w AGENTCRAFT (stan na commit 4cf8b60)

| id | rodzaj | skrót |
|---|---|---|
| CE1 | sprzeczność specyfikacji | suma pod-sygnałów w filarze i sufit epizodów nie mogą obowiązywać jednocześnie w gęstym oknie |
| CE2 | błąd ekstraktora | podsumowanie kompaktowania kontekstu liczone jako nowy prompt użytkownika; zeruje pamięć odczytów |
| CE3 | błąd ekstraktora | `decomposition`: applied może być większe od eligible |
| CE4 | luka pomiarowa | odczyty i edycje przez powłokę niewidoczne dla `inspect_before_edit` |
| CE5 | niejednoznaczność reguły | utworzenie nowego pliku liczone jako edycja bez inspekcji |

Opis i fiksy: [counterexamples/README.md](counterexamples/README.md).

---

## English summary

This package is the public evidence for an AGENTCRAFT v2 (Lens A) assessment
of one real working session (2026-12-07, 7 task episodes) of an operator and
AI-agent pair. The history and private tooling are withheld; everything here
is anonymized.

This is an unofficial self-assessment, not a certification.

**Result.**
- Overall **89.67 → 90 (diamond)**. The target of 95 was **not met**.
- Verified behaviours: **94.3% (133/141)**.
- Range under alternative readings: 83.4-90.42. Only the reading without
  fairness credit for prompts that merely invoke an encoded procedure falls
  below diamond (83.4, gold).
- Stress test with every elite anchor judged strong: 80.82 (gold).
- Independent reviewer, phase 1, before seeing the scorer's work: 87.92 → 88,
  91.8% verified.

**The official validator fails** (exit 2,
`P1: pillar eligible 28 exceeds coverage.task_episodes 7`). This comes from a
specification conflict: the SUM roll-up versus the episode ceiling (CE1). It
was reported, not worked around.

**Run it.**
- `python3 tools/recompute.py` reproduces every number from
  `data/counters.json`.
- `python3 counterexamples/run_all.py --agentcraft <checkout at 4cf8b60>`
  reproduces five findings in the AGENTCRAFT extractor and specification.

**Limits.**
- One session, low coverage confidence.
- A self-assessment with a same-family AI reviewer and no human scorer.
- Labels cannot be checked publicly, because the history is confidential.
- See `docs/LIMITATIONS.md`.
