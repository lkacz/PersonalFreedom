from .format import Choice, Story


STORY = Story(
    title="Kto ukradł ostatnią stronę?",
    description="Z każdego egzemplarza starej gazetki ktoś wyrwał finał przygód Felki. Do wieczora masz znaleźć choć jeden.",
    titles=(
        "Strona czterdziesta szósta",
        "Dwoje świadków",
        "Ślad kleju",
        "Sortownia przy Krzywej",
        "Ręce do góry",
        "Ostatnia ryza",
        "Świeża farba",
    ),
    opening=(
        "W pudle z rekwizytami amatorskiego teatru znajdujesz spis. Pierwsza pozycja to {cloak}, "
        "druga to szczęka wieloryba. Pod szczęką leży dwanaście egzemplarzy tej samej gazetki. "
        "Na stronie czterdziestej szóstej Felka skacze z dachu wprost do komina piekarni. "
        "Dalej w każdym egzemplarzu sterczy ten sam postrzępiony brzeg.\n\n"
        "— Ktoś dwanaście razy zjadł zakończenie? — pyta twój pomocnik Iwo. Ma dziesięć lat "
        "i sporządza katalog biblioteki według własnego klucza. Ten zeszyt uzyskał właśnie ocenę "
        "„bardzo pilne”.\n\n"
        "Dziś na święcie drukarni masz odbić dla dzieci wznowienie gazetki. Iwo stawia na okładce "
        "kuchenny minutnik. O szóstej mistrz oddaje prasę następnej zmianie."
    ),
    decisions=(
        Choice(
            "Na zdjęciu redakcji rozpoznajesz dwie twarze. Dawna listonoszka Nuna "
            "kręci przed drukarnią katarynką. Pan Adam, zecer, akurat wsiada do autobusu na drugi "
            "koniec rynku. Za chwilę oboje zaczną pracę przy festynie. Zdążysz dopaść jednego.",
            "Od kogo zaczniesz poszukiwania?",
            (
                "Pobiegnij za Adamem",
                "Zecer może pamiętać druk. Nuna zaraz zagra dla publiczności.",
                "Wskakujesz do autobusu z gazetką w zębach. Pan Adam unosi ją pod światło "
                "i każe ci wysiąść przystanek dalej, pod zakładem szewskim. — On ma moje okulary.",
            ),
            (
                "Pomóż Nunie z katarynką",
                "Listonoszka znała czytelników. Zecer pojedzie dalej.",
                "Łapiesz za korbę. Dwa gołębie obrażają się już po pierwszym takcie. "
                "Nuna ma wreszcie wolne ręce. Wygładza strzępek papieru na okładce i wącha go z miną znawcy.",
            ),
        ),
        Choice(
            "Trop prowadzi do dawnej sortowni przy ulicy Krzywej. Nad wagą wciąż wisi emaliowana skrzynka "
            "z napisem „Poczta Felki”. Przez szparę widać rożek koperty. Iwo chce otworzyć klapkę "
            "i odnieść list pod adres z wierzchu. Za twoimi plecami gromadzą się ludzie. "
            "Ktoś rozpoznaje charakter pisma, ktoś inny już wkłada okulary.",
            "Jak dotrzesz do czytelnika, który może pokazać swoją stronę?",
            (
                "Zanieś zamknięty list pod wskazany adres",
                "Poszukasz jednego adresata. Wyprawa zabierze część popołudnia.",
                "Kluczyk dynda obok na sznurku. Kopertę adresowano do „najwolniejszego bramkarza na ulicy Krótkiej”. "
                "Zza twojego ramienia odzywają się trzej kandydaci. Trzeba będzie przejść się na boisko.",
            ),
            (
                "Wpuść dawnych czytelników do sortowni",
                "Poprosisz o przyniesienie stron z domu. Ludzie usłyszą też od siebie nawzajem, kto co zachował.",
                "Unosisz drewnianą klapę i odsuwasz worki spod wielkiego stołu do sortowania. Iwo ustawia "
                "przy nim stołki. Po kwadransie wszystkie miejsca są już zajęte, nawet w koszu na paczki.",
            ),
        ),
        Choice(
            "Iwo odrysowuje na czystej kartce wygląd strony czterdziestej siódmej. W rogu maluje pieczątkę "
            "„Dokończ i poślij dalej”, u dołu komin. Każdy czytelnik dopisywał ciąg dalszy "
            "i składał kartkę w kopertę. Dlatego w dwunastu gazetkach zostały strzępki.\n\n"
            "Iwo przynosi własny finał. Całe popołudnie rysował, jak Felka wpada do ciasta i ucieka "
            "na preclu toczącym się w dół ulicy. — Tylko powiedz od razu, czy składać litery — prosi. "
            "W maszynie została jedna ryza. Na ostatniej stronie zmieści się albo miejsce na list, albo jego komiks.",
            "Co dostaną dziś dzieci z drukarni?",
            (
                "Odtwórz stronę do korespondencji",
                "Nowi czytelnicy dopiszą własne finały. Komiks Iwa poczeka.",
                "Iwo odkłada rysunek pod ciężką szczękę wieloryba, żeby papier się nie zwijał. "
                "Uczy cię za to składać stronę jednym ruchem. Pierwsza próba przypomina czapkę piekarza.",
            ),
            (
                "Wydrukuj komiks Iwa pod jego nazwiskiem",
                "Gazetka dostanie gotowy finał. W tym wydaniu zabraknie miejsca na listy.",
                "Iwo składa swoje imię w lustrzanym odbiciu i z przejęcia zamienia dwie litery. "
                "Na próbnej odbitce widnieje „Iow”. Dobrze, że pierwszą kartkę sprawdza jeszcze palcem.",
            ),
        ),
    ),
    first={
        "A": (
            "Szewc oddaje okulary owinięte w bibułkę. Adam wodzi paznokciem wzdłuż resztki strony. "
            "— Dziurki co pół centymetra. Sam nastawiałem maszynę. Te kartki miały się wyrywać. "
            "Na brzegu wyłazi odbite na wspak słowo „Krzywa”. Szewc przykłada do niego lusterko "
            "do mierzenia butów. — Do starej sortowni wciąż można wejść przez podwórko — podpowiada."
        ),
        "B": (
            "— Klej z mąki — orzeka Nuna. — Tego się dużo człowiek nalizał. Z kieszeni na drobniaki "
            "wytrząsa trójkątny papierek. W dzieciństwie podkładała go pod nóżkę katarynki, żeby "
            "instrument nie tańczył. Widać na nim znaczek z kominem i kawałek datownika. Nuna "
            "rozpoznaje na pieczątce wyszczerbione K. — Krzywa! Sama go upuściłam na podłogę."
        ),
    },
    second={
        "AA": (
            "Na ulicy Krótkiej Adam ustawia trzech bramkarzy w rządku. Żaden nie chce być najwolniejszy. "
            "Dopiero pani Ela ze sklepu podnosi rękę. — Panowie, przecież stałam na bramce o kulach. "
            "Rozpoznaje podpis koleżanki i otwiera list. Felka rozpościera spódnicę jak spadochron. Ląduje "
            "w mące, a piekarz bierze ją za ducha. Ela pokazuje brzeg z kominem i pieczątką. Obrazek składa dla siebie."
        ),
        "AB": (
            "Adam wiesza nad stołem lupę na sznureczku. Każdy po kolei ogląda przez nią strzęp. "
            "Ludzie przynoszą koperty z domowych szuflad. Każda ma taki sam drukowany komin i zupełnie "
            "inne zakończenie. Adam długo obraca jedną z nich pod lampą. Pod rysunkiem zająca rozpoznaje "
            "bazgroły młodszej siostry. Całe życie sądził, że gazetka ją nudziła."
        ),
        "BA": (
            "Na boisku Nuna gwiżdże melodię z katarynki. Pani Ela wychyla się ze sklepu. Na widok "
            "koperty prostuje ręce jak do obrony. — To mnie tak nazywali, jak grałam o kulach! "
            "Czyta pod nosem i pozwala wam rozłożyć list na szybie. Na obrazku Felka spada w mąkę na "
            "spadochronie z czerwonej spódnicy. Nuna aż klaszcze. Tę kredkę koleżanka pożyczyła od niej."
        ),
        "BB": (
            "Pierwsza wchodzi piegowata pani z pudełkiem po herbacie. Nuna zaczyna kręcić korbą. "
            "Przy pierwszych taktach starego walczyka pani otwiera pudełko. W środku tuzin "
            "rysunków. Na jednym Felka wylatuje z pieca jako piernik. Jedna koperta wciąż jest "
            "zamknięta. Właścicielka chowa ją do kieszeni. — Tę przeczytam sobie po drodze do domu."
        ),
    },
    endings={
        "AAA": (
            "Podanie do bramkarki",
            "Wieczorem Iwo niesie pierwszą złożoną stronę pani Eli. W narysowanej przez niego "
            "bramce stoi Felka w piekarskiej czapce. Ela na odwrocie rozrysowuje obronę karnego "
            "o kulach. Adam dostaje od nich gotową kopertę, podziwia równy brzeg i po raz pierwszy "
            "w życiu prosi, żeby ktoś nauczył go rysować.",
        ),
        "AAB": (
            "Autograf na papierowej torbie",
            "Pani Ela robi z papierowej torby oprawkę na stary list. Obok kładzie drukowany precel "
            "i prosi Iwa o podpis. Adam zagląda mu przez ramię, ale tym razem zostawia litery w spokoju. "
            "Widzisz, jak Iwo z powagą dopisuje dedykację dla najszybszej bramkarki na ulicy Krótkiej.",
        ),
        "ABA": (
            "Zając dostaje odpowiedź",
            "Adam bierze puste zakończenie dla siostry. Przez pół wieczoru próbuje narysować jej "
            "zająca na rowerze. Iwo wyciąga spod szczęki wieloryba własny komiks i na jego odwrocie "
            "pokazuje, jak zrobić uszy rozwiane pędem. Odbitki gazetki rozchodzą się co do jednej. "
            "Tę pomazaną ćwiczeniami Adam zabiera do domu pod marynarką.",
        ),
        "ABB": (
            "Pierwszy recenzent",
            "Na premierze Adam sadza w pierwszym rzędzie siostrę od zająca. Pyta ją, czemu tak długo "
            "chowała rysunki. — Nikt nie chciał drukować — odpowiada. Iwo daje jej swój świeży egzemplarz "
            "i prosi o opinię. Kiedy zamykasz drukarnię, oboje spierają się, czy precel skręci na zakręcie.",
        ),
        "BAA": (
            "Czerwona kredka",
            "Nuna przy korbie katarynki mocuje sznurek z czerwoną kredką. Dzieci kończą listy, czekając "
            "na piosenkę. Iwo najpierw patrzy obrażony, potem dostrzega panią Elę. Potrzebuje rysownika "
            "do odpowiedzi dla dawnej koleżanki. Dostaje w prezencie spadochron, precel i prywatną lekcję "
            "składania kopert. Kartkę wysyła następnego ranka.",
        ),
        "BAB": (
            "Muzyka do pościgu",
            "Nuna gra szybciej za każdym razem, kiedy na kolejnych rysunkach precel nabiera rozpędu. "
            "Iwo przewraca kartki na pulpicie. Pani Ela siedzi obok ciebie ze swoim listem na kolanach. "
            "Publiczność woła o bis. Ela wsuwa kopertę do torebki i pierwsza domaga się powtórki.",
        ),
        "BBA": (
            "Miejsce na jeden list",
            "Piegowata pani wraca do sortowni z wnuczką. Pokazuje jej starą, już otwartą kopertę, a potem "
            "pomaga wyrwać nową kartkę wzdłuż dziurek. Obie zajmują wolny stołek pod oknem. "
            "Iwo zamierza podpowiedzieć im precel, lecz w porę gryzie się w język. Wnuczka właśnie rysuje "
            "piekarzowi wąsy dłuższe od komina.",
        ),
        "BBB": (
            "Drugie życie pocztowego okienka",
            "Po pokazie Iwo zostaje przy dawnym okienku pocztowym i podpisuje swój preclowy pościg. Piegowata "
            "pani wyciąga przeczytaną już kopertę. W środku ktoś dawno temu też posadził Felkę "
            "na czymś okrągłym. Na obwarzanku. Oboje wybuchają śmiechem. Pani przysiada przy okienku. "
            "W kolejce ustawiają się ludzie ciekawi, co sama narysuje im dziś na zwyczajnej pocztówce.",
        ),
    },
)
