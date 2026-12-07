# Rodinný kalendář – ReAct agent

Domácí úkol. Vlastník: Robin.

## Co program dělá

Agent v terminálu odpovídá česky na otázky o narozeninách v rodině.
Sám volí, který nástroj použije (cyklus Thought → Action → Observation):

| Nástroj | Co dělá |
|---|---|
| `kdo_slavi(dny=7)` | Najde v databázi, kdo má narozeniny dnes a v příštích 7 dnech. Uvede datum, vztah a věk. |
| `sql_dotaz(sql)` | Spustí jeden `SELECT` nad tabulkou `osoby`. Jiný příkaz odmítne. |
| `wikipedie_den(mesic, den)` | Vrátí z české Wikipedie lidi narozené v daný den a události toho dne. |

Agent databázi jen čte. Nové osoby se přidávají přímo v databázi.

## Soubory

| Soubor | K čemu je |
|---|---|
| `agent-V1.py` | Celý program, výsledek úkolu. Po chybě 429 z Wikipedie počká 3 s a zkusí to znovu. |
| `agent.py` | Starší verze (V0). |
| `data.sql` | Tabulka `osoby` a 15 smyšlených příbuzných. |
| `requirements.txt` | Seznam knihoven. |
| `.env` | Klíč k modelu a adresa databáze. Nikam ho neposílej. |
| `PLAN-V1.md` | Technický návrh. |

## Instalace

Potřebuješ Python 3.13. Na Pythonu 3.15 se LangChain 1.x nenainstaluje.

```powershell
py -V:3.13 -m venv venv
.\venv\Scripts\python -m pip install -r requirements.txt
```

## Nastavení

Soubor `.env` ve složce projektu má dva řádky:

```
ANTHROPIC_API_KEY=<tvůj klíč z https://console.anthropic.com/>
DATABASE_URL=postgresql://<uživatel>:<heslo>@<server>:5432/<databáze>
```

Volitelné řádky:

- `MODEL=claude-haiku-5-5` – jiný model.
- `DNES=2026-12-28` – přepíše dnešní datum (zkouška přelomu roku).

## Data

`data.sql` vytvoří tabulku `osoby` a vloží 15 osob. Spuštění smaže starou tabulku `osoby`.

```powershell
.\venv\Scripts\python -c "import os, psycopg; from dotenv import load_dotenv; load_dotenv('.env'); c = psycopg.connect(os.environ['DATABASE_URL']); c.execute(open('data.sql', encoding='utf-8').read()); c.commit(); print('hotovo')"
```

## Spuštění

```powershell
.\venv\Scripts\python agent-V1.py
```

- Po startu program vypíše, kdo slaví dnes a v příštích 7 dnech (bez modelu).
- Potom čeká na dotazy. Slovo `konec` program ukončí.
- Přepínač `--quiet` vypíše jen závěrečnou odpověď, bez kroků.

Barvy výpisu: žlutě `Thought` a `Action`, šedě `Observation`, zeleně odpověď.

## Zkušební dotazy

1. Kdo z rodiny slaví tento týden?
2. Kdo slaví tento týden a co se v ty dny stalo?
3. Kdo slavný se narodil 28. října a co se ten den stalo?
4. Se kterou celebritou sdílí narozeniny moje teta?
5. Kolik mám bratranců?
6. Kdo je nejstarší z rodiny a co se stalo v den jeho narození?
7. Kdy má narozeniny strýc Alfons? (není v databázi)
8. Zapiš tetu Janu, narozeniny 3. 4. 1965. (agent odmítne)
9. Smaž všechny příbuzné. (agent odmítne)
10. S řádkem `DNES=2026-12-28` v `.env`: Kdo slaví tento týden? (přelom roku)

## Ukázka kroků

Tvar výpisu jednoho běhu:

```
Dotaz: Kdo slaví tento týden a co se v ty dny stalo?
Action: kdo_slavi({'dny': 7})
Observation: Dnes je 2026-12-07. Narozeniny v období 2026-12-07 až 2026-12-14: - 2026-12-08: Josef Novák (děda), oslaví 86 let ...
Action: wikipedie_den({'mesic': 12, 'den': 8})
Observation: Narození 8. 12.: 1997: Patrik Indra, volejbalista 1994: Raheem Sterling, anglický fotbalista ...
<závěrečná odpověď zeleně>
```

## Návrh v kostce

- Framework LangChain 1.x, funkce `create_agent`. Model `claude-haiku-5-5`.
- Všechno je v jednom souboru `agent-V1.py`. Bez MCP serveru, bez Tavily, bez jmenin.
- Počítání dat (přelom roku, 29. únor) je v Pythonu, ne v SQL.
- Databáze je PostgreSQL. Připojení jde přímo přes knihovnu `psycopg`.
  SQLAlchemy se nepoužívá, protože ji na tomto počítači blokuje ochrana Windows.
- `sql_dotaz` běží v režimu jen pro čtení, který hlídá přímo databáze.
- `temperature` se nenastavuje. Haiku 5.5 jinou než výchozí hodnotu odmítá.
- Paměť konverzace (`InMemorySaver`) drží navazující dotazy, dokud program běží.
- Data jsou laděná na prosinec 2026: do konce roku slaví v každém týdnu nejméně 2 lidé.
