from .format import Choice, Story


STORY = Story(
    title="Byle do zakrętu",
    description="Dwoje ludzi, jeden wózek zrobiony z szuflady i ostatni wyścig na górce za kinem. Kto siada za kierownicą?",
    titles=(
        "Szuflada po skarpetkach", "Kto dziś pcha?", "Kreda na języku",
        "Czwarte koło", "Próba za kinem", "Ostatni zjazd", "Zdjęcie pod kasą",
    ),
    opening=(
        "Mydelniczka numer osiemnaście pachnie cebulą. Przednie koła są od wózka z warzywniaka, "
        "tylne od spacerówki, a fotel jeszcze w środę służył za szufladę na skarpetki. "
        "Za oparciem leży twój talizman: {amulet}. Na przodzie Tosia maluje szczypior.\n\n"
        "Za kinem od trzydziestu lat ścigają się takie cuda. W poniedziałek na górkę wjeżdża koparka. "
        "Dzisiejszy zjazd jest ostatni. Marzy ci się zdjęcie pod starą kasą, obok zdjęcia taty. "
        "Tata widnieje na nim od pasa w dół. Pchał.\n\n"
        "Tosia po kolei kopie wszystkie opony. Hamulec też jest jej roboty. "
        "Kiedy podajesz jej rękawiczki do pchania, chowa ręce do kieszeni."
    ),
    decisions=(
        Choice(
            "– Wiesz, dlaczego na każdym zdjęciu mam otwartą buzię? – pyta Tosia. – Bo biegnę pod górę po twój wózek. "
            "Dziś chcę zobaczyć zakręt od przodu.\n\n"
            "Na treningach to ty prowadzisz. Znasz bruk, który ściąga w lewo. Tosia zna każdą śrubę. "
            "Sędzia już podaje kartę załogi. Obok rubryki „kierowca” jest miejsce na jedno nazwisko.",
            "Kogo wpisujesz na kartę?",
            ("Oddajesz kierownicę Tosi", "Tosia pierwszy raz pojedzie na czas. Ty bierzesz rozbieg.",
             "Tosia wpisuje się wielkimi literami. Na pole „osoba pchająca” zostaje ciasny pasek papieru. "
             "Kiedy zaczynasz w nim skrobać, rozumiesz, czemu zawsze oddawała ci długopis."),
            ("Siadasz za kierownicą", "Chcesz raz w życiu mieć własny wynik na tej górce.",
             "– Pcham, bo chcę, żeby nasza cebula wygrała – mówi Tosia. – Tylko mi potem nie mów, że wygrała sama. "
             "Wpisujesz oba nazwiska, każde równie dużymi literami. Drugie wychodzi poza rubrykę."),
        ),
        Choice(
            "Przyjeżdża Olek, faworyt w białej strzale. A właściwie przynosi białą strzałę pod pachą. "
            "Pękła obręcz. Wasze zapasowe koło pasuje jak ulał. Olek zerka na nie, potem na tylny uchwyt waszego wózka. "
            "– Albo pożyczcie, albo dajcie popchać. Całą zimę trenowałem starty, głupio tak iść po frytki.",
            "Co proponujesz Olkowi?",
            ("Pożyczasz mu zapasowe koło", "Olek wystartuje przeciw wam. Wasz wózek pojedzie bez zapasu.",
             "Olek nakłada koło. Jeden bok białej strzały jest teraz różowy i ma kaczuszki. "
             "– Jak dojadę pierwszy, wszystkim powiem, dzięki komu – obiecuje. – Jak ostatni, to też. Uprzedzam."),
            ("Bierzesz go do załogi", "Przy starcie przydadzą się drugie ręce. Biała strzała zostanie w boksie.",
             "Olek przewraca swój wózek kołami do góry i prosi o dopisanie siebie w rubryce dla pchających. "
             "Sędzia przykleja kawałek papieru taśmą. Wreszcie jest tam tyle miejsca, ile trzeba."),
        ),
        Choice(
            "Został finał. Gospodarz kina otwiera furtkę w połowie stoku. Przy furtce jest płaska zatoczka. "
            "– Jeśli oboje chcecie prowadzić, tutaj można się zmienić – mówi. – Wtedy wpiszę was do protokołu jako przejazd pokazowy. "
            "Stoper należy do tych, co jadą na czas.\n\n"
            "Patrzysz na nią pierwszy raz jak na rozstaje. Za dwie minuty górka zamknie się na dobre.",
            "Jak pojedzie osiemnastka?",
            ("Jedziecie na czas", "Osoba wpisana jako kierowca dostanie cały stok i oficjalny wynik.",
             "Furtka miga po lewej. Nikt nie hamuje. Od dołu słychać kumpla sędziego, który czyta przez tubę nazwiska. "
             "Czyta wszystkie, do ostatniej litery."),
            ("Zmieniacie się przy furtce", "Każde z was poprowadzi na części stoku. Oddajecie miejsce w klasyfikacji.",
             "Pierwsza zmiana kierowcy w dziejach kina trwa wieczność, bo obojgu zakleszcza się w szufladzie lewy but. "
             "Pod płotem ktoś się śmieje. Kiedy wreszcie ruszacie, śmiejecie się głośniej."),
        ),
    ),
    first={
        "A": "Na próbnym zjeździe pchasz tak zawzięcie, że aż za linią startu masz w ustach kredę. "
             "Tosia nie walczy z brukiem. Daje się ściągnąć w lewo i wychodzi z zakrętu przy samej beli słomy. "
             "Na dole pyta, czemu nikt jej nie powiedział, że od przodu kino wygląda, jakby jechało prosto na człowieka.",
        "B": "Na pierwszym zakręcie celujesz w jasną łatę, jak zawsze. Wózek już jest obok. "
             "Tosia wymieniła tulejkę w osi i po raz pierwszy luz, który odruchowo nadrabiasz, zniknął. "
             "Omijasz słomę o włos. Na dole prosisz Tosię, żeby pokazała ci palcem na bruku, jak teraz brałaby zakręt.",
    },
    second={
        "AA": "Biała strzała rusza obok was na rozgrzewce. Tosia widzi, że różowe koło Olka podskakuje. "
              "Każe mu zwolnić przed kostką. Za zakrętem Olek czeka, żeby zdradzić jej w rewanżu, gdzie kończy się bruk. "
              "Z góry wygląda to na naradę dwóch wrogich warzywniaków.",
        "AB": "Ty i Olek pchacie z obu stron. Wózek ścina do płotu. – To nie zakupy w markecie! – woła Tosia. "
              "Ustawiacie się jedno za drugim i ćwiczycie aż do chwili, gdy wystarczy jej jedno skinienie. "
              "Jeszcze rano była osobą od biegania pod górę. Teraz dyryguje startem.",
        "BA": "Na rozgrzewce Olek wjeżdża różowym kołem w twój dawny tor. Tosia zakreśla butem łuk bliżej kina. "
              "Posłusznie tniesz zakręt według jej kreski i mijasz białą strzałę. "
              "Olek gwiżdże przez zęby. Na mecie po raz pierwszy pyta o radę Tosię, chociaż to ty siedzisz w fotelu.",
        "BB": "Olek umie pchnąć mocniej niż ktokolwiek, tylko że pierwszym szarpnięciem prawie wybija ci zęby o kierownicę. "
              "Tosia każe mu zdjąć ręce i powtarza start po swojemu. Kiedy naśladują się nawzajem, "
              "cała szuflada płynie. Dopiero teraz dociera do ciebie, czego właściwie uczyła się przez te wszystkie soboty.",
    },
    endings={
        "AAA": ("Jedna kaczuszka przed wami", "Tosia przegrywa o grubość różowej opony. Na zdjęciu z mety widać nawet kaczuszkę, "
                "która wjechała pierwsza. Olek chce wam oddać puchar. Tosia woli rewanż, choćby na płaskim. "
                "Pod kasą wieszasz zdjęcie obu wózków. Tata rozpoznaje cię po nogach i przesuwa swoje zdjęcie bliżej."),
        "AAB": ("Widok z dolnego siedzenia", "Z górnej połowy Tosia zapamiętuje pędzący budynek. Tobie, na dolnej, "
                "najbardziej zostaje w głowie biały wózek z waszą różową oponą czekający za metą. "
                "Olek zdążył wygrać, odstawić puchar i wrócić z aparatem. Pod kasą wieszacie dwa zdjęcia. "
                "Na jednym prowadzisz, na drugim widać całą twoją twarz spoconą od pchania. Bierzesz odbitkę tego drugiego."),
        "ABA": ("Trzy nazwiska", "Tosia wygrywa o długość szuflady. Olek dobiega na metę w jednym bucie i dopiero teraz zauważa, "
                "że drugi został na starcie. Ktoś przynosi zgubę. Fotograf już ustawia Tosię przy pucharze. Ona stawia w pucharze but i macha po was. "
                "Na zdjęciu nikt nie potrafi zachować powagi. Kartkę spod taśmy wsuwasz za ramkę, na wypadek gdyby ktoś kiedyś pytał, kto to jest."),
        "ABB": ("Wszystko na kółkach", "Tosia bierze górę, ty dół, a Olek leci chodnikiem i z wielką powagą pokazuje wam tablicę z czasem. "
                "Na tablicy jest rysunek cebuli. W wynikach was nie ma. Za kinem czeka za to piątka dzieci, które pytają, "
                "czy na płaskim też można się zmieniać. Olek wyjmuje zapasowe koło i wytycza nim na placu pierwszą pętlę nowego wyścigu."),
        "BAA": ("Przednie koło", "Wygrywasz na kresce. Na oficjalnym zdjęciu widać ciebie i różowe koło Olka. "
                "Tosi ani kawałka. Zanim fotograf odejdzie, prosisz, żeby obrócił aparat. Za linią startu Tosia "
                "właśnie uczy malucha pchać z ugiętych kolan. W domu oprawiasz oba zdjęcia w jedną ramkę. Dopiero teraz wyścig ma początek."),
        "BAB": ("Zakaz wyprzedzania szuflad", "Tosia po raz pierwszy bierze dolny zakręt, a Olek na różowym kole zwalnia obok, "
                "żeby zobaczyć, czy jej wyjdzie. Wychodzi. Na mecie Olka wyprzedza biała furgonetka, czyli trzech braci w kartonie. "
                "– Ani słowa o rewanżu – zaznacza pod kasą, kiedy wszyscy troje próbujecie odkleić mu kaczuszki z opony. – Gdzie jest ten plac na płaskim?"),
        "BBA": ("Zdjęcie z początku", "Ze startu wystrzeliwujesz tak szybko, że na dole starcza sił ledwie na trzeci wynik. "
                "Przez całe pół minuty masz ochotę kopnąć szufladę. Potem na ekranie aparatu widzisz Tosię i Olka "
                "w tej samej pozie, z piętami w powietrzu. Prosisz o tę odbitkę pod kasę. Olek wyjmuje długopis i nareszcie ma miejsce na podpis."),
        "BBB": ("Kierownica do domu", "Po zmianie Tosia omija ostatnią belę tak blisko, że masz we włosach źdźbła słomy. "
                "Na mecie Olek bierze wózek za oś. Dziś to on odprowadzi szufladę pod górę. Ze starego kina zabieracie do domu kierownicę "
                "i ani jednego wyniku. Na placu Tosia rysuje kredą następny zakręt. Tym razem pytasz, z którego miejsca ma ochotę go obejrzeć."),
    },
)
