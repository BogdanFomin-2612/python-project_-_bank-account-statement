# Punkt wejścia programu: wczytanie wyciągu i menu, z którego wybiera się rodzaj analizy.

from datetime import datetime
from zipfile import BadZipFile

from monobank.czytniki import wczytaj_plik
from monobank.kategorie import wczytaj_reguly, kategoryzuj
from monobank.analiza import (
    sumy_wedlug_kategorii,
    suma_cashbacku,
    suma_prowizji,
    wydatki_dzienne,
    statystyki,
    srednia_kroczaca,
    wydatki_miesieczne,
    prognoza_na_nastepny_miesiac,
)
from monobank.raport import (
    wypisz_sumy_kategorii,
    wypisz_cashback_i_prowizje,
    wypisz_statystyki_dzienne,
    wypisz_miesiace,
    zapisz_raport,
)
from monobank.wykresy import zapisz_wykres_kategorii
from monobank.bledy import BladWczytywania, NieobslugiwanyFormat

PLIK_REGUL = "kategorie.json"
KATALOG_RAPORTOW = "raporty"


def wczytaj_wyciag():
    # Pyta o plik i zwraca krotkę (wszystkie transakcje, transakcje po kategoryzacji).
    # Gdy się nie uda, wypisuje błąd i zwraca None.
    # strip('"') - Windows dodaje cudzysłowy przy "Kopiuj jako ścieżkę"
    sciezka = (
        input("Podaj ścieżkę do pliku z wyciągiem (np. dane/example_report.csv): ")
        .strip()
        .strip('"')
    )

    try:
        wszystkie = wczytaj_plik(sciezka)
        reguly = wczytaj_reguly(PLIK_REGUL)
    except FileNotFoundError:
        print(f"Nie znaleziono pliku: {sciezka}")
        return None
    except (BladWczytywania, NieobslugiwanyFormat) as blad:
        print(f"Błąd: {blad}")
        return None
    except (UnicodeDecodeError, BadZipFile, OSError):
        # plik jest uszkodzony, ma złe kodowanie albo to folder, a nie plik
        print(f"Nie można odczytać pliku: {sciezka}")
        return None

    transakcje = kategoryzuj(wszystkie, reguly)
    print(f"\n{podsumowanie(wszystkie, transakcje)}")
    return wszystkie, transakcje


def podsumowanie(wszystkie, transakcje):
    return f"Wczytano transakcji: {len(wszystkie)}, pominięto: {len(wszystkie) - len(transakcje)}"


# Każda funkcja poniżej obsługuje jedną opcję menu: wypisuje wynik na ekran
# i zwraca go jako listę wierszy, żeby opcja 5 mogła złożyć z nich raport.


def pokaz_transakcje(wszystkie, transakcje):
    linie = [
        f"{numer:3}. {transakcja}"
        for numer, transakcja in enumerate(transakcje, start=1)
    ]
    print("\n".join(linie))
    return linie


def pokaz_kategorie(wszystkie, transakcje):
    linie = wypisz_sumy_kategorii(sumy_wedlug_kategorii(transakcje))
    linie += wypisz_cashback_i_prowizje(
        suma_cashbacku(transakcje), suma_prowizji(transakcje)
    )
    return linie


def pokaz_statystyki_dzienne(wszystkie, transakcje):
    dzienne = wydatki_dzienne(transakcje)
    if len(dzienne) == 0:
        print("Brak wydatków do analizy.")
        return []
    return wypisz_statystyki_dzienne(statystyki(dzienne), srednia_kroczaca(dzienne))


def pokaz_miesiace(wszystkie, transakcje):
    miesiace, kwoty = wydatki_miesieczne(transakcje)
    return wypisz_miesiace(miesiace, kwoty, prognoza_na_nastepny_miesiac(kwoty))


def zapisz_wyniki(wszystkie, transakcje):
    # Składa raport ze wszystkich opcji 1-4 i zapisuje go do pliku razem z wykresem.
    raport = []
    for pokaz in (
        pokaz_transakcje,
        pokaz_kategorie,
        pokaz_statystyki_dzienne,
        pokaz_miesiace,
    ):
        raport += pokaz(wszystkie, transakcje)

    tekst = podsumowanie(wszystkie, transakcje)
    print(f"\n{tekst}")
    raport += ["", tekst]

    znacznik_czasu = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    try:
        nazwa_raportu = f"{KATALOG_RAPORTOW}/raport_{znacznik_czasu}.txt"
        zapisz_raport(raport, nazwa_raportu)
        print(f"\nZapisano raport do pliku: {nazwa_raportu}")

        sumy = sumy_wedlug_kategorii(transakcje)
        if sumy:
            nazwa_wykresu = f"{KATALOG_RAPORTOW}/wykres_kategorii_{znacznik_czasu}.png"
            zapisz_wykres_kategorii(sumy, nazwa_wykresu)
            print(f"Zapisano wykres do pliku: {nazwa_wykresu}")
    except OSError:
        # np. brak miejsca na dysku albo brak uprawnień do zapisu
        print("Nie udało się zapisać plików.")


# Słownik: numer opcji -> (opis w menu, funkcja do wywołania).
# Opcje 0 (wyjście) i 6 (nowy plik) obsługuje pętla w main(), bo zmieniają stan programu.
OPCJE = {
    "1": ("Lista transakcji", pokaz_transakcje),
    "2": ("Sumy według kategorii, cashback i prowizje", pokaz_kategorie),
    "3": ("Statystyki wydatków dziennych", pokaz_statystyki_dzienne),
    "4": ("Wydatki miesięczne i prognoza", pokaz_miesiace),
    "5": ("Zapisz raport i wykres do plików", zapisz_wyniki),
}


def wypisz_menu():
    print("\n===== MENU =====")
    for numer, (opis, funkcja) in OPCJE.items():
        print(f"  {numer} - {opis}")
    print("  6 - Wczytaj inny plik z wyciągiem")
    print("  0 - Wyjście")


def main():
    dane = wczytaj_wyciag()
    if dane is None:
        return
    wszystkie, transakcje = dane

    while True:
        wypisz_menu()
        wybor = input("Wybierz opcję: ").strip()
        print()

        if wybor == "0":
            print("Koniec programu.")
            break
        elif wybor == "6":
            nowe_dane = wczytaj_wyciag()
            if nowe_dane is not None:  # przy błędzie zostają poprzednie dane
                wszystkie, transakcje = nowe_dane
        elif wybor in OPCJE:
            opis, funkcja = OPCJE[wybor]
            funkcja(wszystkie, transakcje)
        else:
            print("Nieprawidłowa opcja - wybierz numer z menu.")


if __name__ == "__main__":
    main()
