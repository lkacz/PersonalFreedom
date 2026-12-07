from .format import Choice, Story


STORY = Story(
    title="Przystanek na żądanie",
    description="Tata prosi, żeby odebrać go z kąpieliska. Jest trzecia nad ranem. Kąpielisko zasypano jeszcze przed twoimi siódmymi urodzinami.",
    titles=(
        "Nocny donikąd",
        "Rozwidlenie przy mleczarni",
        "Ślady na betonie",
        "Szum za murem",
        "Numer trzy",
        "Pięć minut do świtu",
        "Droga powrotna",
    ),
    opening=(
        "Wiadomość od taty przychodzi o trzeciej. „Jestem na kąpielisku. Jakby jechał nocny, weź mi buty”. "
        "Domofon oddzwania, jakby wiadomość miała nogi i już stała na dole. W przedpokoju wisi twój "
        "ekwipunek. Najbliżej drzwi jest {cloak}. Zabierasz też buty taty, te zapinane na rzepy, które słychać na całej klatce.\n\n"
        "Na przystanku czeka pojedynczy czerwony autobus. Na tablicy za przednią szybą przesuwają się nazwy "
        "miejsc, które pamiętasz głównie z rodzinnych kłótni o to, gdzie co kiedyś stało.\n\n"
        "— Kąpielisko? — Kierowczyni wzdycha. — Wysiadł w klapkach. Mówiłam, że w takich się nie wraca piechotą. "
        "Wsiadaj. O świcie wszystkie te miejsca znów znikną."
    ),
    decisions=(
        Choice(
            "Kierowczyni zatrzymuje się przed dawną mleczarnią. Do kąpieliska prowadzą dwie drogi. "
            "Przez wrotkarnię jest bliżej, ale szlaban od lat się zacina. Dalej, przez działki, "
            "krąży ogrodnik Romek. Czeka na podwózkę od poprzedniego kółka. Za oknem grudniowa "
            "mleczarnia paruje w lipcowym upale.",
            "Którędy pojedziecie po tatę?",
            (
                "Skręćcie na wrotkarnię",
                "Zyskacie trochę czasu, jeśli uda się podnieść szlaban. Romek wróci od siebie na piechotę.",
                "Zeskakujesz po poręczy na pusty tor. Po betonie sunie deskorolka z przymocowanym do niej "
                "końcem sznurka. Przy ogrodzeniu dziewczyna w kasku podciąga nią szlaban. — Dorośli robią "
                "to ręcznie — tłumaczy z wyższością.",
            ),
            (
                "Podjedźcie pod działki po Romka",
                "Ogrodnik zdąży na autobus. Na szukanie taty zostanie mniej czasu.",
                "Romek czeka z jedną poziomką na dłoni. — Przeszedłem tu pół miasta, żeby sprawdzić, "
                "czy jeszcze rosną — mówi. Daje ci ją po drodze. Smakuje zwyczajnie. Dopiero po chwili "
                "zauważasz, że trzymasz szypułkę tak ostrożnie, jakby była ze złota.",
            ),
        ),
        Choice(
            "Przy kąpielisku asfalt kończy się w połowie plamy po oleju. Za murem słychać cichy plusk. "
            "Tata może być już na pomoście albo dopiero szukać wejścia. Możesz dostać się wprost nad wodę "
            "wąskim przejściem między przebieralniami. Możesz też objechać z kierowczynią całą posesję "
            "i zabrać do środka porządną latarnię z autobusu.",
            "Jak wejdziesz na kąpielisko?",
            (
                "Przeciśnij się między kabinami",
                "Szybciej dotrzesz do wody. Pójdziesz po ciemku.",
                "Bokiem mieścisz się między ścianą a żywopłotem. Klamka łapie reklamówkę. Jeden z butów "
                "taty przelatuje ci nad głową. Słychać chlup. Z ciemności ktoś "
                "woła z wyrzutem, że w brodziku obowiązuje zmiana obuwia.",
            ),
            (
                "Weź latarnię i poszukaj bramy",
                "Zobaczysz numery szafek i twarze. Okrążenie muru zabierze parę minut.",
                "W autobusowej latarni podskakuje owad z papieru. To stary bilet wciśnięty między "
                "szybki. W jego cieniu widzisz szczelinę w bramie. Napierasz ramieniem. Chwilę "
                "później całe kąpielisko wie po skrzypieniu, że ktoś przyszedł.",
            ),
        ),
        Choice(
            "Na pomoście tata siedzi obok siwego Szymka. Rozpoznajesz go po krzywym zębie, który "
            "widać na wszystkich wakacyjnych zdjęciach. — Jeżdżę tu co roku — mówi Szymek. — "
            "Wreszcieś się odważył przyjść.\n\nW dzieciństwie tata popchnął go z tego pomostu. Od lat opowiadał w domu, "
            "że Szymek wtedy na dobre porzucił pływanie.\n\n"
            "— Ja robię czterdzieści długości w każdy czwartek — mówi Szymek. — Ale tyś potem przestał "
            "przychodzić. A bez ciebie strasznie nudno było grać w statki. "
            "Rozkładają na deskach pogniecione kartki w kratkę. Spod bramy dobiega klakson. "
            "Kierowczyni wytrzyma jeszcze minutę. Ojciec patrzy na ciebie. — Jak wracamy?",
            "Zaliczacie ostatni kurs czy zostajecie na partię?",
            (
                "Zostań do końca gry",
                "Dokończą partię dokładnie tam, gdzie ją przerwali. Do domu przejdziecie przez całe miasto.",
                "Machasz kierowczyni. Silnik cichnie za murem. Szymek stawia na kartce kropkę. "
                "— Be sześć. Pudło. Widzisz, czterdzieści lat do namysłu i znowu pudło.",
            ),
            (
                "Zabierz obu do autobusu",
                "Wrócicie przed porannym ruchem. Panowie będą musieli zostawić pomost.",
                "Przytrzymujesz drzwi, aż ojciec i Szymek zajmą tylną kanapę. Szymek przykłada kartkę "
                "do szyby, żeby zapamiętać rozstaw drewnianych słupków. Za szybą pojawia się już parking.",
            ),
        ),
    ),
    first={
        "A": (
            "Dziewczyna jedzie obok autobusu od słupka do słupka. Rozpoznaje klapki taty z twojego "
            "opisu. — Ten pan pytał, czy Szymek nadal przychodzi pływać. Na wrotkach też chciał "
            "spróbować, ale mu zwiewały ze stóp. Oddaje ci niebieską kredę, którą tata zaznaczył "
            "sobie drogę. Przy ostatnim słupku odpycha się mocno i znika za zakrętem."
        ),
        "B": (
            "Przy ławce w autobusie Romek rozgniata w palcach liść porzeczki. Nazwisko taty przypomina "
            "mu dwóch chłopaków, którzy suszyli kiedyś kąpielówki na jego płocie. — Jeden zawsze "
            "wychodził z wody suchy. Siedział na pomoście i rozstawiał papierowe statki. "
            "Romek zapina kurtkę. Ma zamiar sprawdzić, czy któryś zostawił mu wreszcie miejsce na ręcznik."
        ),
    },
    second={
        "AA": (
            "Na lustrze wody kiwa się sznur od odkurzacza basenowego. Przyciągasz nim mokry but. "
            "Na skrzynce z numerem trzy widzisz niebieską smugę taką samą jak na palcach po kredzie. "
            "Stawiasz but obok skrzynki i wołasz. Z pomostu dolatują dwa głosy naraz. Oba proszą o ręcznik."
        ),
        "AB": (
            "W świetle latarni miga na szafce trójka pociągnięta niebieską kredą. Otwierasz drzwiczki. "
            "Za nimi wisi zdjęcie dwóch chudzielców na pomoście. Każdy ma na nodze jedną płetwę. "
            "Jeden z nich ma taki uśmiech, jak twój tata, kiedy udaje niewinnego. Bierzesz zdjęcie "
            "i niesiesz latarnię w stronę desek."
        ),
        "BA": (
            "Romek maszeruje za tobą aż po kolana w brodziku. Wyławia but taty, potrząsa nim z uznaniem "
            "i kładzie go na własnym ręczniku. Na trzecim słupku pomostu ktoś ołówkiem wyrysował "
            "kratkę do gry. Pod spodem widzisz swoje nazwisko. Litery kładą się w lewo jak na listach zakupów taty. "
            "— Ten od suchych kąpielówek — potwierdza Romek."
        ),
        "BB": (
            "Romek unosi latarnię wysoko. Na drzwiach szafki numer trzy zostaje po starym ręczniku "
            "jaśniejszy prostokąt. Ogrodnik odkrywa za szafką dwa składane stołki. — Przynajmniej "
            "będę siedział na suchym — mruczy. Z pomostu ktoś woła, żeby wziąć oba."
        ),
    },
    endings={
        "AAA": (
            "Cała flota na parkingu",
            "Rano siedzicie na parkingu. Na asfalcie rysujesz niebieską kredą nowe kratki, bo na papierze "
            "skończyło się miejsce. But taty piszczy po każdym kroku. Po drodze do domu Szymek pokazuje "
            "wam skrót przez obecną wrotkarnię. Okazuje się, że chciałby nauczyć się jeździć. Tata też. "
            "W sobotę oglądasz ich za bandą. Ciągle puszczają poręcz i łapią się nawzajem za rękawy.",
        ),
        "AAB": (
            "Odcisk podeszwy",
            "Z mokrego buta ścieka na podłogę. Dziewczyna z wrotkarni wsiada przystanek dalej, ogląda "
            "ślad podeszwy i obrysowuje go kredą. W kształcie podeszwy można zmieścić dwa niszczyciele "
            "i jeden kuter. Nim autobus wraca między poranne kursy, cała trójka gra na podłodze. "
            "Kierowczyni prosi, żeby zostawić rysunek do wieczora.",
        ),
        "ABA": (
            "Zdjęcie z dwiema płetwami",
            "Wieszasz latarnię nad planszą. Tata widzi zdjęcie z szafki i przyznaje, że nigdy się "
            "porządnie nie nauczył pływać. W czwartkowy wieczór czekasz pod nową pływalnią. "
            "Szymek wychodzi ostatni, pod pachą niesie dwie piankowe deski. Oddają ci fotografię "
            "z dopiskiem na odwrocie. Tym razem podano dzień następnej lekcji.",
        ),
        "ABB": (
            "Wspólny bilet",
            "W świetle latarni doczytujesz drobny druk na bilecie ze środka. Dawniej na jeden przejazd "
            "rodzinny mieściło się czworo pasażerów. W sam raz, bo dosiada się dziewczyna z wrotkarni. "
            "Kierowczyni kasuje wam bilet na pamiątkę. Tata oddaje Szymkowi znalezione zdjęcie. "
            "W zamian dostaje jego numer telefonu, zapisany na tym samym bilecie.",
        ),
        "BAA": (
            "Poziomki przy parkingu",
            "Romek suszy przemoczone rzeczy na poręczy, dopóki poręcz nie zmienia się w parkomat. "
            "Wracacie razem pieszo. Romek wyjmuje z kieszeni saszetkę nasion poziomki i wysypuje kilka w "
            "ziemię pod płotem. Po paru tygodniach zabierasz tam obu graczy. Nic jeszcze nie rośnie. "
            "Idziecie po sadzonki. Tym razem chcecie mieć gdzie przyjść w przyszłym roku.",
        ),
        "BAB": (
            "Bez rozkładu",
            "Na działkach Romek rozwiesza mokry ręcznik w autobusowym oknie jak flagę. Kierowczyni "
            "śmieje się i robi ostatni postój. Tata i Szymek wysiadają z nim po herbatę z liści "
            "porzeczki. — Chodź z nami — prosi tata. — Wrócimy zwykłym porannym.\n\nSiadasz na działkowej ławce "
            "akurat wtedy, gdy pod nią wyrasta znajomy krawężnik. Pierwszy autobus zatrzymuje się na machnięcie.",
        ),
        "BBA": (
            "Dwa stołki",
            "Na stołkach Romka rozgrywacie turniej na zmianę aż do świtu. Po kąpielisku zostaje parking, "
            "a po ranku bolące nogi. Tydzień później ktoś stawia dwa zwyczajne składaki za płotem "
            "ogrodnika. Tata zabiera papier w kratkę. Ty kupujesz pół kilo poziomek. Nareszcie jest ich "
            "tyle, żeby każdy mógł jeść po dwie naraz.",
        ),
        "BBB": (
            "Rezerwacja z tyłu",
            "Romek wnosi oba stołki do autobusu. Na jednym ląduje kartka do gry, na drugim latarnia. "
            "Przez całą drogę słyszysz od rzekomo dorosłych ludzi odgłosy tonących okrętów. "
            "Kiedy kierowczyni gasi światło, ojciec już umawia się z Szymkiem i Romkiem na czwartek. "
            "Tym razem spotkają się u was w kuchni. Nawet rozkładu jazdy nie trzeba sprawdzać.",
        ),
    },
)
