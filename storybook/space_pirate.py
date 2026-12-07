from .format import Choice, Story


STORY = Story(
    title="Kino na orbicie",
    description="W szybę twojego pirackiego holownika uderza czerwony fotel. Na bilecie pod siedzeniem ktoś dopisał, żeby koniecznie zostać do końca.",
    titles=(
        "Miejsce w siódmym rzędzie", "Kto otworzy bramę", "Cena biletu",
        "Głos z kabiny", "Napisy końcowe", "Dwa porty", "Po seansie",
    ),
    opening=(
        "Czerwony fotel kinowy odbija się od szyby. Łapiesz go chwytakiem holownika. Pod siedzeniem tkwi bilet na miejsce 7B. "
        "Na odwrocie dziecko nabazgrało: „Tato, zostań do końca”. Przy pulpicie podskakuje {amulet}. Jeszcze chwila i cały rząd wleci wam do kuchni.\n\n"
        "Za fotelami płynie stare kino orbitalne „Jutrzenka”. Dawniej co sobotę wślizgiwaliście się tam z siostrą bez biletu. Dziś masz własny piracki holownik "
        "i uczciwe zlecenie. Za odstawienie kina do stoczni dostaniesz dość, by pierwszy raz od miesięcy zatankować do pełna. Sprzedadzą blachę, fotele i wszystko, co znajdą w środku.\n\n"
        "Z ciemnej sali błyska latarka. Kropka, kreska, kropka. Potem ktoś traci cierpliwość i przykłada do iluminatora kartkę. „MACIE MOJE KRZESŁO”."
    ),
    decisions=(
        Choice(
            "Kino dryfuje w stronę pracujących dźwigów. Z drogi trzeba usunąć dwie kolejki barek. Patrol może zatrzymać ruch, "
            "ale rozpozna twój holownik i ściągnie zaległą grzywnę. Po drugiej stronie bramy twoja siostra Iga właśnie doczekała się miejsca w kolejce z ładunkiem gruszek.",
            "Do kogo nadajesz, zanim kino wejdzie między dźwigi?",
            ("Zgłoś się patrolowi", "Podasz nazwę statku. Z zaliczki na hol zostaną grosze.",
             "— Holownik „Pestka”, dawniej również „Niewinna” i „Pomyłka Drukarska” — meldujesz. Dyżurny zna czwartą nazwę. Zamyka bramę i przesyła pokwitowanie."),
            ("Poproś Igę o miejsce", "Jej barka wyprowadzi kino z kolejki. Iga może stracić swój termin rozładunku.",
             "— Mogę cię przepuścić albo zwyzywać — mówi Iga. — Zrobię obie rzeczy.\n\nZawraca tuż przed bramą. Macie wolny tor."),
        ),
        Choice(
            "W kabinie jest jedna szpula, a na niej ostatni dzień przed rozbiórką rodzinnego osiedla. Kamera stoi nisko, ledwie sięga ludziom do pasa. "
            "Mila, właścicielka kina, sama sprzedawała bilety. Zleciła hol, bo nie stać jej już na remont. Przez radio dzieci tamtych mieszkańców proszą cię o pokaz, choćby na ekranie w porcie. "
            "Mila od lat nie oglądała szpuli. Nikt nie pamięta, co jest na końcu.",
            "Jak urządzasz ten pierwszy seans?",
            ("Nadaj film do portu", "Każdy zobaczy swoich bliskich. Nikt już nie cofnie obrazu puszczonego na żywo.",
             "Na statkach cichną komunikaty o cenach paliwa. Na ekranie ogłoszeń czyjaś mama wychodzi z piekarni i sprawdza językiem, czy ma mak na zębach."),
            ("Najpierw pokaż film w kabinie", "Mila obejrzy go z tobą i pomoże spytać o zgodę. Część rodzin odleci, zanim do nich dotrzecie.",
             "Mila siada na 7B. Ty przysiadasz na poręczy. Za oknem odłącza się pierwszy prom. Ktoś macha wam obiema rękami."),
        ),
        Choice(
            "Stocznia dotrzyma umowy. Bibliotekarka w porcie przyjmie film i bezpłatnie wypożyczy kopie, jeśli dostarczysz jej szpulę. "
            "Zewnętrzne kolonie składają inną ofertę: zacumują u siebie całe kino, naprawią je i zabiorą w trasę. Tam sieć ledwie działa. "
            "W porcie nikt nie wie, kiedy film wróci. Mila zgodzi się na każdy z tych dwóch kursów. Na oba nie wystarczy ci paliwa.",
            "Gdzie ciągniesz „Jutrzenkę”?",
            ("Do stoczni i portowej biblioteki", "Załoga dostanie zapłatę, film trafi na półkę, a kino pójdzie na części.",
             "Przybijasz do nabrzeża ze szpulą w skrzynce na kanapki. Stoczniowiec odkręca literę J. Mila prosi go o śrubkę na pamiątkę."),
            ("Na trasę przez kolonie", "Zachowacie salę dla ludzi daleko od portu. Za ten hol nikt załodze nie zapłaci.",
             "Odsyłasz umowę do stoczni i włączasz ciąg. Przy pierwszej boi ludzie z kolonii przesyłają plan widowni. Pytają, czy naprawdę wolno wnieść własny taboret."),
        ),
    ),
    first={
        "A": (
            "Dyżurny patrolu odsyła ci połowę grzywny. W tytule przelewu wpisuje „bilety dla drugiej zmiany”. "
            "Na częstotliwości alarmowej zaraz pyta dwadzieścia osób, o której początek.\n\n"
            "Kiedy doczepiasz hol, z „Jutrzenki” przechodzi do ciebie starsza kobieta. Przesuwa dłonią pod siedzeniem 7B i wyciąga stamtąd kluczyk do kabiny."
        ),
        "B": (
            "Kupiec odbiera Idze termin. Siostra zgrywa twardą, ale siada w ładowni i gryzie gruszkę za gruszką; jutro będzie już po towarze. "
            "Z kina macha wam kobieta z papierowymi torebkami na popcorn. — W plasterkach też się sprzeda — woła do Igi.\n\n"
            "Odzyskuje swój fotel i wysupłuje spod siedzenia kluczyk. W kabinie projekcyjnej wciąż pachnie kurzem."
        ),
    },
    second={
        "AA": (
            "Na końcu filmu kamera spada na kolana. Słychać kłótnię o to, kto właściwie ma zabrać babcię po eksmisji. Jest cicho aż do chwili, gdy z patrolu "
            "odzywa się dyżurny.\n\n— Ten, co się tak drze, to ja. Miałem dziewięć lat. Nikt mi nie powiedział, że babcia ma już miejsce.\n\n"
            "Za zgodą dyżurnego Mila dopisuje te słowa na pudełku. Tę kłótnię usłyszał cały port."
        ),
        "AB": (
            "Ostatni kadr przedstawia buty chłopca. To on kręcił. Gdy zaczyna się kłótnia o przeprowadzkę babci, dyżurny patrolu odzywa się przez interkom. "
            "Rozpoznaje własny głos i prosi, byście dali mu wieczór na telefon do siostry. Pod drzwiami stoi już druga zmiana z opłaconymi biletami. "
            "Rozdajesz zwroty, monetę po monecie. Dyżurny dostaje swój wieczór."
        ),
        "BA": (
            "Przy obrazie starej piekarni Iga sprzedaje ostatnią porcję gruszek. Nagle na nagraniu wybucha płacz chłopca. "
            "Wszyscy w porcie słyszą, jak błaga, żeby zabrali też babcię. Z odpływającego promu przychodzi wiadomość: „To mój brat. Nie puszczajcie tego kawałka drugi raz, póki z nim nie pogadam”. "
            "Iga zdejmuje szyld z ceną owoców i na odwrocie zapisuje częstotliwość promu."
        ),
        "BB": (
            "Pod koniec nagrania chłopiec upuszcza kamerę i płacze o babcię, której nikt nie pakuje walizki. "
            "Mila właśnie rozpoznaje operatora. Iga nadaje do niego, a ty w słuchawce po raz pierwszy słyszysz dyżurnego patrolu bez jego służbowej chrypy. "
            "Pozwala pokazać końcówkę po rozmowie z siostrą. Promy już odleciały. W trójkę jecie z torebek na popcorn bardzo dojrzałe gruszki."
        ),
    },
    endings={
        "AAA": ("Jedno zdanie na pudełku",
                "W bibliotece dyżurny podpisuje się pod zdaniem o babci. Nazywa się Romek. Strażnicy z drugiej zmiany dostają obiecany seans, już z jego komentarzem. "
                "Kiedy reflektor pada na puste miejsce po kinie, Romek pyta, czy ktoś pamięta dalsze losy piekarni. Otwierasz zeszyt wypożyczeń na ostatniej stronie. Do rana brakuje kartek."),
        "AAB": ("Gapowicz",
                "Na pierwszym przystanku między koloniami w fotelu 7B zastajesz dyżurnego. Zapłacił kiedyś za całą zmianę, a sam dopiero teraz ma wolne. "
                "Staje przed widownią i opowiada, co stało się z babcią po tamtej kłótni. Za hol dostajesz od niego kanapkę. Dzielicie ją na pół, kiedy dzieci przestawiają taborety bliżej ekranu."),
        "ABA": ("Kwadrans dla dwojga",
                "Bibliotekarka urządza pierwszy pokaz po zamknięciu, dla Romka i jego siostry. Ty wynosisz ze stoczni dwa czerwone fotele. Siostra wybiera zwykłe krzesło tuż obok brata. "
                "Rano wręczają ci kartkę z dopiskiem do filmu. Na dole dwoma różnymi charakterami pisma dodali zgodę na następny seans. Dopiero wtedy dzwonisz po zawiedzioną drugą zmianę."),
        "ABB": ("Wolne siedzenie",
                "Siostra dyżurnego przysyła do kolonii nagranie o przeprowadzce babci, a Romek dosyła zgodę na puszczenie całości. Na ścianie w przedsionku wieszasz ostatni niewykorzystany bilet patrolu. "
                "Przez miesiąc brakuje wam pieniędzy na lakier. Dzieciaki same wymyślają, dlaczego na statku pełnym czerwonych foteli jedno krzesło ma kolor gołej blachy. Każda wersja jest dla kogoś biletem wstępu."),
        "BAA": ("Przerwa na gruszki",
                "Iga oddaje bibliotece szyld z częstotliwością. Udaje się połączyć prom z Romkiem. Rodzeństwo prosi, by do czasu ich spotkania wypożyczać film bez ostatnich minut. "
                "Na parapecie po pierwszym pokazie pojawia się skrzynka gruszek dla bileterki. Iga bierze jedną. — Za stracony kurs wciąż mi wisisz — mówi. Płacisz jej z pieniędzy za hol."),
        "BAB": ("Druga strona cennika",
                "Zanim sieć zniknie za rufą, Iga zdąży podać rodzeństwu rozkład waszej trasy. W czwartej kolonii czekają oboje, z własną opowieścią o babci. "
                "Tego wieczoru Iga pierwszy raz ma kolejkę chętnych na gruszki przed kinem. Na kartonie zamiast ceny widnieje rozkład następnych seansów. Za owoc płaci się tyle, ile kto może."),
        "BBA": ("Zwrot do właściciela",
                "Po tygodniu Romek przynosi bibliotekarce zgodę i zdjęcie babci po przeprowadzce. Iga przesyła kopię filmu na prom, który odleciał przed seansem. "
                "Wraca do domu pustą barką, za to z połową twojej zapłaty. Przy kolacji odkrywasz pod talerzem bilet na 7B. Z drugiej strony Iga dopisała: „Następnym razem siedzę obok”."),
        "BBB": ("Objazdowe",
                "Rodzeństwo przysyła zgodę na pełny pokaz. Za ostatnie drobne Iga zamawia suszarkę do owoców, mocuje ją pod ciepłym projektorem i na kolejnym przystanku otwiera sezon na gruszkowe chipsy. "
                "Mila zostawia wolny fotel 7B. Pewnego wieczoru przychodzi wiadomość z promu: za pół roku wasze trasy się przetną. Wpisujesz rezerwację ołówkiem i ostrzysz go dla następnej osoby."),
    },
)
