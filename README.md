# Auto Gaszenie Świateł

![Logo integracji](custom_components/auto_light_off/brand/logo.png)

Niestandardowa integracja do Home Assistant, która automatycznie wyłącza światło lub przełącznik po zadanym czasie.

Repozytorium zawiera gotową strukturę dla `custom_components/auto_light_off`.

## Najważniejsze funkcje

- konfiguracja wyłącznie z poziomu UI Home Assistant,
- osobny wpis integracji dla każdego pomieszczenia,
- dwa tryby pracy: `Ruch` i `Czasowy`,
- obsługa encji z domen `light` oraz `switch`,
- ręczna blokada auto-gaszenia z automatycznym wygaśnięciem,
- encje diagnostyczne pokazujące stan logiki i odliczanie,
- możliwość późniejszej edycji konfiguracji z poziomu koła zębatego.

## Tryby pracy

### Ruch

Tryb przeznaczony do pomieszczeń z czujnikiem PIR.

Działanie:

1. Gdy światło jest włączone i wykryty jest ruch, integracja nie gasi światła.
2. Gdy ruch ustanie, rozpoczyna się odliczanie.
3. Wykrycie ruchu w trakcie odliczania resetuje licznik.
4. Po dojściu licznika do zera integracja wyłącza wszystkie aktualnie włączone encje przypisane do danego wpisu.

### Czasowy

Tryb przeznaczony do pomieszczeń bez czujnika ruchu.

Działanie:

1. Po włączeniu światła lub przełącznika startuje odliczanie.
2. Ponowne włączenie encji z tej samej grupy resetuje licznik.
3. Ręczne wyłączenie encji przed końcem czasu anuluje odliczanie.
4. Po dojściu licznika do zera integracja wyłącza wszystkie aktualnie włączone encje przypisane do danego wpisu.

## Tworzone encje

### Zawsze tworzone

- `switch.auto_gaszenie_<pomieszczenie>` – włącza lub wyłącza logikę automatycznego gaszenia,
- `switch.blokada_auto_gaszenia_<pomieszczenie>` – ręczna blokada automatycznego wyłączania,
- `sensor.odliczanie_do_wylaczenia_<pomieszczenie>` – odliczanie w formacie `MM:SS`,
- `sensor.stan_auto_gaszenia_<pomieszczenie>` – aktualny stan logiki.

### Tylko w trybie `Ruch`

- `sensor.ostatni_ruch_<pomieszczenie>` – czas ostatniego wykrycia ruchu.

## Instalacja ręczna

1. Skopiuj folder `custom_components/auto_light_off` do katalogu `/config/custom_components/`.
2. Zrestartuj Home Assistant.
3. Przejdź do **Ustawienia → Urządzenia i usługi → Dodaj integrację**.
4. Wyszukaj **Auto Gaszenie Świateł**.
5. Dodaj pierwszy wpis integracji.

## HACS

Repozytorium zawiera plik `hacs.json`, więc może zostać dodane jako repozytorium niestandardowe HACS.

## Struktura repozytorium

```text
custom_components/auto_light_off/
├── __init__.py
├── brand/
│   ├── icon.png
│   └── logo.png
├── config_flow.py
├── const.py
├── manifest.json
├── room_controller.py
├── sensor.py
├── strings.json
├── switch.py
└── translations/
    ├── en.json
    └── pl.json
```

## Domyślne wartości

- czas do wyłączenia: `30 minut`,
- czas automatycznego wyłączenia blokady ręcznej: `8 godzin`.

## Diagnostyka

Po włączeniu opcji diagnostycznej integracja loguje istotne zdarzenia związane z działaniem pokoju, między innymi:

- start odliczania,
- reset odliczania,
- anulowanie odliczania,
- wykrycie ruchu,
- włączenie blokady,
- automatyczne wygaśnięcie blokady,
- wyłączenie świateł i przełączników.

## Licencja

Ten projekt jest objęty licencją niestandardową. Korzystanie prywatne jest dozwolone, ale sprzedaż, użycie komercyjne, dalsza odsprzedaż, rebranding oraz publikacja płatnych pochodnych bez pisemnej zgody autora są zabronione. Szczegóły znajdują się w pliku [LICENSE](LICENSE).
