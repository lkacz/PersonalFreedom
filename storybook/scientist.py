from .format import Choice, Story


STORY = Story(
    title="Noc spadających jabłek",
    description="Nad Grójcem noc robi się na chwilę zielona. Do rana masz sad, ciężarówkę jabłek i dwa sprzeczne zeznania o tym, gdzie coś spadło.",
    titles=(
        "Zielone okno", "Dwa tropy", "Co pamięta noc", "Sto osiem skrzynek",
        "Gdy jabłko nie pływa", "Przez środek", "Ciężar w dłoni",
    ),
    opening=(
        "O drugiej w nocy wszystkie jabłka w kuchni robią się zielone. Nawet te czerwone na ceracie. "
        "Chwilę później przez otwarte okno słyszysz gruchot. Na ekranie telefonu czekają już wiadomości od kolegów z obserwatorium. "
        "Jeden wysyła trzy wykrzykniki, drugi zdjęcie własnego palca na tle nieba.\n\n"
        "Do sadu jedziesz w piżamie. Z domu zabierasz tylko to, co wisi przy drzwiach. Napis na metce: {cloak}. "
        "W radiu mówią o smudze widocznej z pół Polski, ale tylko tutaj ktoś słyszał pojedyncze łupnięcie. "
        "Przy wadze czekają skrzynki spadów do tłoczni. "
        "Basia, która dzwoniła, macha ci z trzeciego rzędu drzew. – Wreszcie ktoś, kto mi nie powie, że jabłko spadło."
    ),
    decisions=(
        Choice(
            "Basia prowadziła wózek, kiedy coś walnęło obok niej. Zna odgłos jabłka uderzającego o ziemię. Tamten był inny. Pokaże ci gdzie, "
            "dopóki skrzynki stoją tak jak wtedy. Już łapią je widły. "
            "W tym samym czasie stróż na sąsiedniej posesji zaprasza do swojej budki. Kamera ma w kadrze niebo. "
            "Za parę minut krótka pętla nagrania zacznie się od nowa, a on sam umie ją tylko oglądać.",
            "Dokąd biegniesz z telefonem?",
            ("Idziesz za Basią", "Zaznaczycie miejsce uderzenia. Film z zieloną smugą przepadnie.",
             "Gubisz kapeć w błocie. Basia wrzuca go do kabiny wózka, żeby nie został tu po ciemku. "
             "– Potem mi podziękujesz – mówi i klęka przy dwóch wgłębieniach w ziemi. Jedno pasuje do jej kolana."),
            ("Zgrywasz film u stróża", "Ocalisz zapis lotu. Układ skrzynek się zmieni, zanim wrócisz.",
             "Udaje się. Na ostatniej klatce oprócz smugi widać okno, w którym na zielono błyska akwarium stróża. "
             "– Pół życia kupuję tym rybom lampę, a takie światło było raz – mówi. Na podwórku pierwsze stosy już przestawiono."),
        ),
        Choice(
            "Trop kończy się na rampie tłoczni. W ciągu pięciu minut zacznie się rozładunek. "
            "Jeśli coś spadło do jabłek, będzie przypominać grudę zaschniętej ziemi. Kierowniczka, pani Roma, daje ci wybór. "
            "Możesz zlecić ręczne przebranie jednej dostawy i pokryć postój z pieniędzy na wyprawę. "
            "Albo czekać przy zbiorniku wstępnego mycia. Jabłka popłyną dalej, cięższe rzeczy opadną. "
            "Wtedy skrzynki z różnych gospodarstw będą już wymieszane.",
            "Jak szukasz?",
            ("Płacisz za postój linii", "Ludzie obejrzą każdą skrzynkę osobno. Na kolejny wyjazd zabraknie pieniędzy.",
             "Roma zapisuje godzinę. Basia zaraz prostuje: nockę liczą od pełnego kwadransa. "
             "Po chwili na stole rosną osobne stosiki jabłek, gruszek i przedmiotów opisanych przez Basię jako „to co zwykle, tylko droższe”."),
            ("Czekasz przy odpływie", "Zmiana skończy na czas. Woda wypłucze ziemię i pomiesza rzeczy z kilku sadów.",
             "Przez pierwszą godzinę masz na koncie pięć pestek, klamrę i monetę tak czystą, że wygląda na fałszywą. "
             "Przy trzecim koszu coś stuka inaczej. Roma odkłada śniadanie w połowie gryza."),
        ),
        Choice(
            "Wieczorem Roma wsadza ci w rękę poobijane jabłko, a w drugą ciemny kamyk z tłoczni. "
            "W powiększeniu widać pod skorupką błyszczące ziarno. Żeby je teraz zbadać, pracownia musiałaby przeciąć kamyk. "
            "Osobno taki odłamek można pomylić z dziesiątkami innych. W całości ma garbek, po którym Basia rozpoznaje go nawet z zamkniętymi oczami.\n\n"
            "Można też zgłosić okaz do badań bez cięcia. Termin jest za rok. Na razie na etykiecie zostanie znak zapytania. "
            "– Oby była z tego jakaś mądrość – mówi Basia. – Tylko nie pisz, że znaleziono w jabłku. Już do mnie dzwonili, czy sprzedaję sadzonki.",
            "Co zlecasz pracowni za zgodą znalazców?",
            ("Zgadzasz się na przecięcie", "Poznacie wnętrze kamyka od razu. Nikt już nie potrzyma go w pierwotnym kształcie.",
             "Basia odciska garbek w kawałku plasteliny. – Teraz tnijcie. – Zostaje do końca, a kiedy dwie połówki rozchodzą się "
             "na stole, to ona pierwsza zauważa jasne, okrągłe drobiny w ciemnym środku."),
            ("Zostawiasz kamyk w całości", "Zachowacie okaz dla późniejszych badań. Przez rok trzeba będzie wytrzymać z pytaniami.",
             "Odpowiadasz miejscowej gazecie, że na ostateczną odpowiedź trzeba poczekać. Redaktorka znika za drzwiami. "
             "Po minucie wraca już bez mikrofonu. – Ale potrzymać chyba wolno? Mam syna, który mi nie uwierzy."),
        ),
    ),
    first={
        "A": "Ślad z ziemi prowadzi do małej dziurki w rozpiętej nad skrzynkami siatce. Basia odtwarza trasę wózka, "
             "ty chodzisz za nią w jednym kapciu. Na zakręcie siatka musnęła górny rząd jabłek. "
             "Jakakolwiek była droga przez niebo, jej ostatnie dwa metry masz naszkicowane na odwrocie kwitu wagowego.",
        "B": "W budce przesuwasz film klatka po klatce. Smuga znika za topolą, dużo wcześniej niż błysk w oknie naprzeciwko. "
             "Drugi błysk to wózek wyjeżdżający spod drzew z włączonym kogutem. Basia rozpoznaje go po wygiętej lampie. "
             "– To moja dostawa. Mówiłam, że tam byłam. – W geometrii lotu masz pierwszy punkt, a w spisie przewozowym numer ciężarówki.",
    },
    second={
        "AA": "Basia rozstawia skrzynki na rampie tak, jak widnieją na szkicu. W jednej brakuje narożnika, zgadza się nawet dziura w siatce. "
              "Pod siatką leżą garbaty czarny okruch i jabłko wgniecione na jego kształt. "
              "Na stole zostają razem. Można je dopasować jak dwa klocki.",
        "AB": "Basia nasłuchuje przy zbiorniku i śmieje się, gdy z powagą wyławiasz nakrętkę. "
              "Drugi stuk wydaje ciemny kamyk z garbkiem. Wodą spłynął wszelki ślad sadu. Został szkic Basi, "
              "na tyle dokładny, że możecie pokazać, gdzie szukaliście, i na tyle uczciwy, że nie przypisujecie kamykowi cudzej skrzynki.",
        "BA": "Na filmie kogut błyska dwa razy przy załadunku ostatniego stosu. Właśnie w tej partii Roma dostrzega jabłko z guzkiem. "
              "Guzek daje się wyjąć i jest ciężki jak na swój rozmiar. Basia owija kamyk kwitem z numerem ciężarówki. "
              "Dziury w siatce już nie znajdziecie, ale owoc i obcy okruch macie razem.",
        "BB": "W jednym koszu leżą zwykły kawał żużla i mały czarny kamyk z garbkiem. Z bliska wyglądają zaskakująco podobnie. "
              "Zabierasz oba. Film dobrze pokazuje niebo, za to na ziemi brakuje wam więcej niż minuty. "
              "Opisujesz tę lukę w notesie. Basia dopisuje pod spodem, jak brzmiał ten pojedynczy stuk pośród jabłek.",
    },
    endings={
        "AAA": ("Dwie połówki i jabłko", "Badanie potwierdza meteoryt kamienny. Ze szkicu Basi i wgniecenia da się odtworzyć nawet to, "
                "którym bokiem osiadł w jabłku. Na spotkaniu ktoś pyta, kto go znalazł. Podajesz mikrofon Basi. "
                "Wyciąga twój zabłocony kapeć, wciąż jeszcze wożony w kabinie. – Najpierw ustalmy, kto znalazł to."),
        "AAB": ("Rok w szufladzie", "Jabłko wysycha, więc przedtem robicie odlew wgłębienia. Dzieci w bibliotece próbują wpasować w niego kamyk, "
                "tak jak wy wtedy na rampie. Po roku badanie potwierdza meteoryt. Najmniejsza z dziewczynek wzrusza ramionami. "
                "Ona przyszła po Basię. Na podwórku spadł jej pierwszy mleczak i nikt tak dobrze nie szuka w trawie."),
        "ABA": ("W rubryce na miejsce", "W środku kamyka badacze rozpoznają meteoryt. Rubryka na dokładne miejsce upadku zostaje pusta. "
                "Pokusa, żeby wpisać tam trzeci rząd, jest ogromna. Zamiast tego przypinasz do teczki szkic Basi i zdjęcie odpływu. "
                "Na następną wyprawę pożyczasz jej kalosze. Zdążyła na nich napisać „teren niepewny”."),
        "ABB": ("Czyje to niebo?", "Kamyk jeździ w pudełku po landrynkach od szkoły do szkoły. Rok później badanie potwierdza, że przyleciał z kosmosu, "
                "ale sadu nie potrafi wskazać. Przy gablocie stają gospodarze z trzech dostaw. Każdy po cichu uważa, że to jego. "
                "Basia rozdaje im kartki i każe narysować, co zapamiętali. Po raz pierwszy opowiadają sobie tę noc razem."),
        "BAA": ("Trzy sekundy filmu", "W pracowni rozpoznają w środku kamienny meteoryt. Drugie obserwatorium też zarejestrowało lot. Zestawiacie oba filmy. "
                "Na wystawie ludzie oglądają lot, pęknięte jabłko i powiększenie przeciętej powierzchni. Najdłużej stoją przy kasie. "
                "Roma przykleiła tam rachunek za postój. Jak dotąd nikt się nie domyślił, ile kosztowało ostatnie pół metra tej podróży."),
        "BAB": ("Film niemy", "Przez zimę w bibliotece można wziąć kamyk do ręki i puścić trzy sekundy zielonego światła. "
                "Dzieci zawsze proszą o dźwięk. Kamera go nie nagrała. Zapraszasz więc Basię, żeby opowiedziała o trzasku. "
                "Gdy rok później dopisujesz „meteoryt”, Basia dalej przychodzi w czwartki. Ludzie wolą wtedy pożyczać książki."),
        "BBA": ("Dwa kamienie", "Na stole zostaje przecięty meteoryt, a obok niego żużel ze zbiornika. Z filmu można policzyć kawałek drogi przez niebo. "
                "Z wody nie sposób wyczytać, skąd przyjechał który kamień. Na ćwiczenia dla studentów bierzesz oba. "
                "Pierwsze punkty dostaje dziewczyna, która zamiast odgadnąć, pyta o to, czego nie udało wam się zapisać."),
        "BBB": ("Na razie", "Kamyk i żużel leżą przez rok obok siebie. Przy obu piszesz „z odpływu”. Stróż puszcza swój film, "
                "a Basia opowiada dzieciom, jak co rano opróżnia się zbiornik. Po badaniu zmieniasz jeden podpis na „meteoryt”. "
                "Drugi zostawiasz. Bez niego nikt by nie uwierzył, jak łatwo tej nocy można było wrócić z zupełnie inną odpowiedzią."),
    },
)
