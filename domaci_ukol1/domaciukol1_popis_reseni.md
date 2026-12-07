# Domácí úkol 1 – Volání LLM API s využitím toolu

**Zadání:** Vytvořte Python script na volání API LLM a doplňte ho o využití toolu.

**Prostředí:** lokální model **Gemma 4 (Q4)** na serveru **llama.cpp** (`http://192.168.0.35:8888/v1`), komunikace přes knihovnu `openai` (OpenAI-kompatibilní API).

\---

## Princip tool callingu

```mermaid
flowchart LR
    U\[Dotaz uživatele] --> L1\[LLM]
    L1 -->|potřebuje tool| T\[Python funkce]
    T -->|výsledek JSON| L2\[LLM]
    L2 --> A\[Finální odpověď]
    L1 -->|tool nepotřebuje| A
```

1. Skript pošle LLM dotaz **a popis dostupných toolů** (název, popis, JSON schéma parametrů).
2. LLM samo rozhodne, zda tool potřebuje – pokud ano, vrátí `tool\_calls` (název funkce + argumenty).
3. Skript **skutečně spustí** Python funkci a výsledek vrátí LLM jako zprávu s rolí `tool`.
4. LLM z výsledku sestaví finální odpověď v přirozeném jazyce.

\---

## Varianty řešení (postupný vývoj)

|Verze|Soubor|Tooly|Co umí|
|-|-|-|-|
|**v2**|`domaciukol1\_v2.py`|faktoriál|Kompletní cyklus: LLM vyžádá tool → Python spočítá `math.factorial` → výsledek zpět do LLM → finální odpověď.|
|**v3**|`domaciukol1\_v3.py`|faktoriál, počasí|Přidán tool `get\_weather` – aktuální počasí v Praze z veřejného API **Open-Meteo** (bez API klíče). Jeden dotaz využije oba tooly.|
|**v4**|`domaciukol1\_v4.py`|faktoriál, počasí|**Interaktivní chat:** uživatel píše libovolné dotazy, LLM samo rozhoduje, zda a který tool použít.|

### Klíčová vylepšení ve v4

* **System prompt** – model ví, jaké tooly má, a má je použít jen když je to potřeba.
* **Smyčka toolů** (`ask\_llm`) – opakuje volání, dokud LLM nevrátí finální odpověď (max. 5 kol proti zacyklení).
* **Paměť konverzace** – historie v `messages`, fungují doplňující otázky.
* **Registr toolů** `AVAILABLE\_TOOLS` – nový tool = funkce + záznam ve slovníku + definice v `tools`.
* **Ošetření chyb** – výpadek API nebo chybné argumenty vrátí LLM chybovou zprávu místo pádu skriptu.

\---

## Ukázka běhu (v4)

```text
You: Kolik je faktoriál 7?
\[LLM REQUESTED TOOL]  Tool: calculate\_factorial  Arguments: {'number': 7}
\[FINAL ANSWER] Faktoriál čísla 7 je 5040.

You: Jaké je počasí?
\[LLM REQUESTED TOOL]  Tool: get\_weather  Arguments: {}
\[FINAL ANSWER] V Praze je aktuálně … °C, polojasno …

You: Řekni mi vtip
\[FINAL ANSWER] …        ← bez použití toolu
```

\---

## Závěr

Úkol je splněn: skript volá LLM přes API a model **sám rozhoduje** o použití toolů. Řešení se vyvinulo od pouhé definice toolu (v1) přes plně funkční volání s reálným výpočtem (v2) a napojení na externí API (v3) až po interaktivního chatovacího agenta s více tooly (v4).

