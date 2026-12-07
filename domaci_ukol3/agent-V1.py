# Účel: ReAct agent "Rodinný kalendář". Hlídá narozeniny příbuzných v databázi
#       a k datům dohledá na Wikipedii slavné osobnosti a historické události.
# Jak funguje:
#   1. Načte nastavení ze souboru .env (klíč k modelu, adresa databáze PostgreSQL).
#   2. Nabídne modelu tři nástroje: kdo_slavi, sql_dotaz a wikipedie_den.
#   3. Model (Claude Haiku) sám volí, který nástroj zavolá (cyklus Thought -> Action -> Observation).
#   4. Smyčka v terminálu vypisuje každý krok barevně a nakonec odpověď.
# Historie verzí:
#   V1 – 2026-12-07 – Wikipedie: po chybě 429 (příliš mnoho požadavků) počká 3 s a zkusí to jednou znovu
#   V0 – 2026-12-07 – First version

import os
import sys
import time
from datetime import date, timedelta

import psycopg
import requests
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from rich.console import Console

# Nastavení: hodnoty ze souboru .env a pevné konstanty programu.
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "")
MODEL = os.getenv("MODEL", "claude-haiku-5-5")
WIKI_URL = "https://api.wikimedia.org/feed/v1/wikipedia/cs/onthisday/{typ}/{mesic:02d}/{den:02d}"
# Jedno vlákno konverzace (paměť pro navazující dotazy) a limit kroků proti zacyklení.
KONFIGURACE = {"configurable": {"thread_id": "1"}, "recursion_limit": 15}

console = Console()


# Vrátí dnešní datum. Proměnná DNES=YYYY-MM-DD ho přepíše, aby šel zkoušet třeba přelom roku.
def dnes() -> date:
    hodnota = os.getenv("DNES")
    return date.fromisoformat(hodnota) if hodnota else date.today()


# Spustí dotaz v databázi jen pro čtení a vrátí názvy sloupců a řádky.
# Režim read_only hlídá přímo databáze, takže dotaz nemůže nic změnit.
def nacti(sql: str, limit: int = 50):
    with psycopg.connect(DATABASE_URL, connect_timeout=10) as spojeni:
        spojeni.read_only = True
        kurzor = spojeni.execute(sql)
        return [sloupec.name for sloupec in kurzor.description], kurzor.fetchmany(limit)


# Vrátí datum narozenin v daném roce. Kdo se narodil 29. 2., slaví v nepřestupném roce 28. 2.
def narozeniny_v_roce(narozen: date, rok: int) -> date:
    try:
        return narozen.replace(year=rok)
    except ValueError:
        return date(rok, 2, 28)


# Nástroj 1: kdo slaví. Počítá se v Pythonu, aby model nemusel skládat SQL pro přelom roku.
@tool
def kdo_slavi(dny: int = 7) -> str:
    """Vrátí příbuzné, kteří mají narozeniny dnes a v následujících `dny` dnech
    (výchozí: dnešek a následujících 7 dní). U každého je datum oslavy, vztah a věk,
    kterého se dožívá. Použij vždy na otázky typu "kdo slaví tento týden"."""
    zacatek = dnes()
    konec = zacatek + timedelta(days=dny)
    _, osoby = nacti("SELECT jmeno, prijmeni, datum_narozeni, vztah FROM osoby", limit=1000)

    # Zkusí narozeniny v letošním i příštím roce, tím se pokryje přelom roku.
    oslavy = []
    for jmeno, prijmeni, narozen, vztah in osoby:
        for rok in (zacatek.year, zacatek.year + 1):
            oslava = narozeniny_v_roce(narozen, rok)
            if zacatek <= oslava <= konec:
                oslavy.append((oslava, f"{jmeno} {prijmeni} ({vztah}), oslaví {rok - narozen.year} let"))

    if not oslavy:
        return f"Dnes je {zacatek}. V období {zacatek} až {konec} nikdo neslaví."
    radky = [f"- {oslava}: {popis}" for oslava, popis in sorted(oslavy)]
    return f"Dnes je {zacatek}. Narozeniny v období {zacatek} až {konec}:\n" + "\n".join(radky)


# Nástroj 2: volný dotaz do databáze. Povolí jen jeden příkaz SELECT.
@tool
def sql_dotaz(sql: str) -> str:
    """Spustí jeden příkaz SELECT v databázi PostgreSQL a vrátí nejvýš 50 řádků.
    Použij na volné otázky nad tabulkou osoby (kdo je nejstarší, kolik je bratranců,
    kdy má někdo narozeniny). Jiné příkazy než SELECT nejsou povolené."""
    prikaz = sql.strip().rstrip(";").strip()
    if not prikaz.lower().startswith("select") or ";" in prikaz:
        return "Chyba: povolen je jen jeden příkaz SELECT."
    try:
        sloupce, radky = nacti(prikaz)
    except Exception as chyba:
        return f"Chyba SQL: {chyba}"
    if not radky:
        return "Dotaz nevrátil žádný řádek."
    vypis = [" | ".join(sloupce)] + [" | ".join(str(hodnota) for hodnota in radek) for radek in radky]
    return "\n".join(vypis)


# Stáhne z Wikipedie jeden seznam pro daný den (births = narození, events = události)
# a vrátí jen řádky "rok: text". Celá odpověď má stovky kB, proto se zbytek zahodí.
# Když Wikipedie odpoví 429 (příliš mnoho požadavků), počká 3 s a zkusí to jednou znovu.
def wikipedie_seznam(typ: str, mesic: int, den: int, limit: int) -> list[str]:
    for pokus in range(2):
        odpoved = requests.get(
            WIKI_URL.format(typ=typ, mesic=mesic, den=den),
            headers={"User-Agent": "rodinny-kalendar-ukol/1.0"},
            timeout=30,
        )
        if odpoved.status_code != 429 or pokus == 1:
            break
        time.sleep(3)
    odpoved.raise_for_status()
    return [f"{polozka.get('year')}: {polozka.get('text')}" for polozka in odpoved.json().get(typ, [])[:limit]]


# Nástroj 3: osobnosti a události dne z české Wikipedie ("tento den v historii").
@tool
def wikipedie_den(mesic: int, den: int) -> str:
    """Vrátí z Wikipedie seznam lidí narozených v daný den v roce (mesic 1-12, den 1-31)
    a seznam historických událostí toho dne. Každý řádek má tvar "rok: text".
    Použij na otázky "kdo slavný se narodil..." a "co se stalo...". Na rok se neptá."""
    try:
        narozeni = wikipedie_seznam("births", mesic, den, limit=200)
        udalosti = wikipedie_seznam("events", mesic, den, limit=20)
    except Exception as chyba:
        return f"Chyba Wikipedie: {chyba}"
    return (
        f"Narození {den}. {mesic}.:\n" + "\n".join(narozeni)
        + f"\n\nUdálosti {den}. {mesic}.:\n" + "\n".join(udalosti)
    )


# Sestaví system prompt. Dnešní datum se dosazuje při každém spuštění.
def system_prompt() -> str:
    return f"""Jsi "Rodinný kalendář". Hlídáš narozeniny příbuzných a k datům dohledáváš
slavné osobnosti a historické události. Odpovídáš česky, stručně a přátelsky.

Dnešní datum je {dnes()}.

Databáze PostgreSQL má jednu tabulku:
osoby(jmeno, prijmeni, datum_narozeni DATE, vztah, poznamka)
Měsíc a den získáš přes to_char(datum_narozeni, 'MM-DD').

Pravidla:
- Na otázky "kdo slaví / kdo má narozeniny tento týden" použij vždy nástroj kdo_slavi, ne SQL.
- Na ostatní otázky nad daty rodiny použij sql_dotaz.
- Na osobnosti a události dne použij wikipedie_den. Vyber 3 až 5 nejznámějších, ne celý seznam.
- Databázi jen čteš. Zápis, změnu ani mazání neumíš. Když o to někdo požádá, zdvořile odmítni
  a řekni, že osoby se přidávají přímo v databázi.
- Když něco v datech není, řekni to. Nevymýšlej si osoby, data ani fakta.
"""


# Vytvoří agenta: model, tři nástroje, system prompt a paměť konverzace.
def vytvor_agenta():
    model = ChatAnthropic(model=MODEL, max_tokens=8000)
    return create_agent(
        model,
        [kdo_slavi, sql_dotaz, wikipedie_den],
        system_prompt=system_prompt(),
        checkpointer=InMemorySaver(),
    )


# Vypíše jednu zprávu z běhu agenta: volání nástroje žlutě, výsledek šedě, odpověď zeleně.
# V tichém režimu vypíše jen závěrečnou odpověď.
def vypis_zpravu(zprava, tichy: bool) -> None:
    if isinstance(zprava, ToolMessage):
        if not tichy:
            text = str(zprava.content).replace("\n", " ")
            zkraceny = text[:300] + ("..." if len(text) > 300 else "")
            console.print(f"Observation: {zkraceny}", style="grey50", markup=False)
    elif isinstance(zprava, AIMessage):
        if zprava.tool_calls:
            if not tichy:
                if zprava.text:
                    console.print(f"Thought: {zprava.text}", style="yellow", markup=False)
                for volani in zprava.tool_calls:
                    console.print(f"Action: {volani['name']}({volani['args']})", style="yellow", markup=False)
        else:
            console.print(zprava.text, style="green", markup=False)


# Pošle dotaz agentovi a průběžně vypisuje kroky, jak přicházejí.
def zpracuj_dotaz(agent, dotaz: str, tichy: bool) -> None:
    vstup = {"messages": [{"role": "user", "content": dotaz}]}
    for krok in agent.stream(vstup, KONFIGURACE, stream_mode="updates"):
        for vystup_uzlu in krok.values():
            if isinstance(vystup_uzlu, dict):
                for zprava in vystup_uzlu.get("messages", []):
                    vypis_zpravu(zprava, tichy)


# Hlavní program: zkontroluje nastavení, vypíše kdo slaví (bez modelu) a čeká na dotazy.
def main() -> None:
    tichy = "--quiet" in sys.argv
    if not DATABASE_URL:
        sys.exit("Chybí DATABASE_URL v souboru .env.")

    console.print(kdo_slavi.invoke({"dny": 7}), style="bold", markup=False)

    if not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("Chybí ANTHROPIC_API_KEY v souboru .env. Bez něj agent neodpovídá.")
    agent = vytvor_agenta()

    console.print("\nPtej se. Program ukončíš slovem: konec", style="bold")
    while True:
        dotaz = console.input("\n[bold cyan]Dotaz:[/] ").strip()
        if dotaz.lower() == "konec":
            break
        if not dotaz:
            continue
        try:
            zpracuj_dotaz(agent, dotaz, tichy)
        except Exception as chyba:
            console.print(f"Chyba: {chyba}", style="red", markup=False)


if __name__ == "__main__":
    main()
