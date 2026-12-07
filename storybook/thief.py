from .format import Choice, Story


STORY = Story(
    title="Garnitur na niedzielę",
    description="Kradniesz numerek do weselnej szatni. Chwilę później gonisz za furgonetką, żeby pan młody nie musiał brać ślubu w spodenkach do tenisa.",
    titles=(
        "Czternaście", "Pusta zawieszka", "Za furgonetką", "Posłaniec ma tremę",
        "Pod lewą klapą", "Wolna sobota", "Co leży w kieszeni",
    ),
    opening=(
        "Starszy pan oddaje do szatni piękny wełniany płaszcz. Za taki można dostać równowartość dwóch tygodni uczciwej roboty. "
        "Chwilę później, podczas powitania przy oranżadzie, masz już w dłoni blaszkę z jego kieszeni.\n\n"
        "Oglądasz łup pod obrusem. Czternaście. Tymczasem spod palców starszego pana wystaje drugi numerek. Na pewno czterdzieści, sam wieszak z płaszczem widać od drzwi. "
        "Nagle w sali staje pan młody w tenisówkach i krótkich spodenkach. — Czy ktoś widział mój garnitur? — pyta. — Tata brał w nim ślub.\n\n"
        "Jego wujek grzebie po kieszeniach w poszukiwaniu powierzonego mu numerka. Za oknem rusza teatralna furgonetka. Z drzwi wystaje rękaw z łatą w kratkę, dokładnie taką jak na rodzinnym zdjęciu."
    ),
    decisions=(
        Choice(
            "Oddajesz wujkowi czternastkę. W szatni na jednym wieszaku wisiały dwa jednakowe pokrowce. Wesele i teatr dzielą dziś budynek. "
            "W szatni dyżuruje Ula. Masz szansę dogonić furgonetkę przez kładkę. Jeśli wskoczysz na rower teraz, nikt nie usłyszy od ciebie, skąd masz numer.",
            "Co robisz, kiedy wujek woła Ulę?",
            ("Powiedz od razu, co zaszło", "Ula uniknie podejrzeń. Możesz stracić chwilę, w której da się jeszcze dogonić auto.",
             "— Ja go wyjąłem z kieszeni — mówisz. Wujek tak nabiera powietrza, że już szykujesz ucho. Podaje ci pompkę. — Tylne koło masz miękkie. Kłócić się będziemy potem."),
            ("Jedź za rękawem", "Masz szansę zatrzymać auto po drodze. Ula tymczasem sama wyjaśni, co stało się przy szatni.",
             "Podajesz Uli kartkę z numerem telefonu i pędzisz przez kładkę. Dzwonisz dzwonkiem tak głośno, że kierowca wreszcie zauważa cię w lusterku."),
        ),
        Choice(
            "Za kulisami garnitur nosi już chudy chłopak z namalowanym wąsikiem. Paweł ma wejść jako posłaniec. Gra pierwszy raz, a na widowni siedzi jego cała klasa. "
            "Jego właściwy kostium został w weselnej szatni. Na twoim rowerze wisi {cloak}. W sam raz dla królewskiego posłańca, jeśli Paweł umie biegać w długim okryciu. "
            "Dzwoni Tymek, pan młody.\n\n— Za kwadrans przysięga, zaraz potem wspólne zdjęcie. Zdążysz?",
            "Komu przyznajesz te piętnaście minut?",
            ("Zaproponuj Pawłowi zamianę", "Dostarczysz garnitur na zdjęcie. Chłopak zagra w kostiumie, którego wcześniej nie miał na sobie.",
             "Paweł przymierza pelerynę, robi trzy kroki i ćwiczy ukłon, przytrzymując połę łokciem. — Może być. Tylko jak zapomnę tekstu, macie mi podpowiedzieć."),
            ("Zostań do zejścia Pawła ze sceny", "Chłopak zadebiutuje tak, jak ćwiczył. Tymek będzie musiał pozować w tym, co ma.",
             "Tymek długo milczy w słuchawce, po czym prosi tylko, żeby przywieźć mu garnitur na tańce. Paweł tak ściska list dla króla, że pieczęć się kruszy."),
        ),
        Choice(
            "Wieczorem obie ekipy spotykają się w sali. Pomyłkę już wyjaśniono. Ula prosi cię o zastępstwo w następną sobotę. "
            "Dzięki temu wreszcie obejrzy brata w roli króla. W tej samej chwili Paweł zaprasza cię do pomocy przy zmianach dekoracji: "
            "robi je jego mama, która od premiery ani razu nie widziała syna od strony widowni. Przedstawienie zaczyna się dokładnie o otwarciu szatni.",
            "Komu oddajesz swoją sobotę?",
            ("Weź zmianę Uli", "Spędzisz popołudnie przy cudzych kieszeniach. W szatni nadal pamiętają twój wyczyn.",
             "Ula wciska ci do ręki klucz i plik blaszanych numerków. Na końcu sznurka dynda czternastka. Nigdy już jej nie pomylisz z żadną inną."),
            ("Zastąp mamę za kulisami", "Nauczysz się przesuwać ciężki pałac. Ula znów posłucha króla przez ścianę.",
             "Mama Pawła ustawia ci dłonie na ramie pałacu. — Na słowo „uciekać” w prawo — instruuje. — W poprzednim sezonie pałac pomylił strony i wyjechał na ulicę."),
        ),
    ),
    first={
        "A": (
            "Furgonetka znika. Ula, której nikt już nie magluje o numerek, wskakuje na bagażnik. Prowadzi cię na drugą stronę rzeki kładką dla pieszych. "
            "Ostatni odcinek niesiecie rower po schodach. Ula wie, gdzie szukać: jej brat gra w tym teatrze króla. Pod domem kultury kierowca wyjmuje z auta pluszowego smoka. "
            "Kraciasta łata jest na smoczej łapie. — Masz szczęście, że garnitur też przyjechał — mówi Ula."
        ),
        "B": (
            "Kierowca staje pod domem kultury i tłumaczy, że chłopak od kostiumów przyjechał tu wcześniej rowerem. Rękaw w drzwiach należy do pluszowego smoka. "
            "Dopiero z bliska widzisz, że łatę zrobiono z tych samych kuchennych ścierek. Telefon dzwoni. Ula ma właśnie trzeci raz przeliczać wieszaki. "
            "Prosisz o włączenie głośnika i przyznajesz przy całej sali, skąd masz czternastkę. — Do adresu podeślij pinezkę — dodaje Ula. — Mój brat tam dzisiaj gra."
        ),
    },
    second={
        "AA": (
            "Ula wraca z tobą przez kładkę. Tymek zdąża na zdjęcie. Pod klapą zauważa przyszyty maleńki dzwoneczek. Ula rozpoznaje rekwizyt posłańca: "
            "przed laty grał go tata Tymka. Pan młody celowo podskakuje przy każdym zdjęciu. — Nigdy mi nie mówił, że grał. — Ula wyciąga z telefonu zdjęcie starego afisza."
        ),
        "AB": (
            "Król zapomina, komu miał dać list. Paweł odchrząkuje w garniturze, spod klapy rozlega się brzęk i nagle obaj pamiętają tekst. "
            "Ula zna ten dzwonek z nagrań dawnych spektakli. Po powrocie pokazujecie go Tymkowi. Przez całe dzieciństwo myślał, że tata po prostu nosi w kieszeni dużo drobnych. "
            "Na zdjęciu ślubnym spod spodenek widać obtłuczone kolana pana młodego."
        ),
        "BA": (
            "Dostarczasz garnitur przed zdjęciem. Państwo młodzi stoją już na skrzynkach, fotograf ustawia trzy ciocie po wzroście. Kiedy Tymek prostuje klapę, odzywa się maleńki dzwonek. "
            "Wujek przestaje sapać: — Wiedziałem, że słyszę posłańca! Twój tata kiedyś grał w tym teatrze. — Na następnym zdjęciu wszyscy oglądają podszewkę, nawet fotograf."
        ),
        "BB": (
            "Telefon siedzi ci w kieszeni i dzwoni w najgorszym momencie. Paweł udaje, że odzywa się jego królewska poczta, a spod klapy garnituru naprawdę dobiega brzęk. "
            "W szwie wciąż tkwi dzwonek. Wieczorem Tymek rozpoznaje na afiszu ojca w roli posłańca. — Całą drogę do ślubu martwię się o jego garnitur, a on by został do końca przedstawienia."
        ),
    },
    endings={
        "AAA": ("Podkreślone numery",
                "Wujek bez wahania zostawia u ciebie płaszcz. Po przedstawieniu Ula przyprowadza brata w koronie i Pawła w pelerynie. "
                "Chcą obejrzeć ślubną fotografię, na której Tymek tańczy w garniturze jeszcze przed tańcami. Robisz dla nich miejsce na ladzie. Na koniec wujek odbiera płaszcz. Przez całą zmianę ani razu nie przyszło ci sprawdzić, co ma w kieszeni."),
        "AAB": ("Trzy kroki w prawo",
                "Mama Pawła siada w pierwszym rzędzie z wydrukowanym zdjęciem Tymka. Twój posłaniec znów wkłada pożyczoną pelerynę, chociaż tym razem ma własny kostium. "
                "Ula słucha przez ścianę, jak jej brat woła „uciekać!”. Po ukłonach jedziecie do niej z pałacem na kółkach. Król wychyla się z okienka i dziękuje siostrze za dowóz swojego pierwszego widza na premierę."),
        "ABA": ("Rezerwacja na króla",
                "Król z widowni wypatruje Uli. Kiedy ją dostrzega, przekrzywia koronę dokładnie tak jak na próbach w kuchni. Tymek przysyła do szatni odbitkę ślubnego zdjęcia w spodenkach. "
                "Detektywistyczną minę wujka na drugim planie oprawiasz w ramkę i stawiasz przy wieszakach. To jemu oddajesz czternastkę, kiedy przychodzi po odbitkę dla siebie."),
        "ABB": ("Dzwonek na zmianę",
                "Paweł wychodzi tym razem w swoim kostiumie. Mama siedzi na widowni i po cichu podpowiada każdą kwestię. Przy ukłonach od strony szatni słychać cichy brzęk. "
                "To Ula i Tymek. Pan młody przyszedł oddać do teatru sam dzwonek, z błogosławieństwem wujka i z prośbą o rolę za rok. Przesuwasz pałac, żeby w korytarzu niósł się aplauz."),
        "BAA": ("Próba kieszeni",
                "Pierwsza klientka każe ci głośno przeliczyć guziki płaszcza. Robisz to. Tydzień temu sama widziała, jak uciekał rowerzysta. "
                "Ze sceny słychać śmiech Uli i kwestię króla. Przy odbiorze klientka daje ci czternastkę. — Moja wnuczka uszyła tamtą pelerynę dla posłańca? — pyta. Opowiadasz, czyja była. Tym razem od początku."),
        "BAB": ("Pałac do wynajęcia",
                "Mama Pawła pierwszy raz widzi ukłon z połą pod łokciem. Pęka ze śmiechu, bo syn ćwiczy go od tygodnia przy zlewie. Po spektaklu wysyłasz Uli nagranie sceny z królem. "
                "Odpowiada zdjęciem z wesela: pod brzęczącą klapą stoi człowiek, który jako dzieciak grał tę samą rolę co Paweł. Mocujesz fotografię z tyłu pałacu, obok śladów po dłoniach poprzednich pomocników."),
        "BBA": ("Najlepsze miejsca",
                "Kolejka do twojej szatni zakręca na schody. Wszyscy przyszli zobaczyć posłańca, który umiał odebrać telefon w średniowieczu. Wieść rozeszła się z wesela. "
                "Ula dostaje krzesło tuż pod sceną. Po wszystkim płacze ze śmiechu, pokazując nagranie królewskiego potknięcia. Tym razem bez pytania wyciągasz z kieszeni tylko jedną rzecz. Własną chusteczkę."),
        "BBB": ("Przed pierwszym dzwonkiem",
                "O ślubnych spodenkach nikt w teatrze już nie mówi. Za to Paweł prosi, żeby podczas przedstawienia twój telefon znów zadzwonił. To jego mama dzwoni z widowni, a chłopak kłania się tylko jej. "
                "Ula odbiera po zmianie kostium króla. Pytasz, kiedy wypada następny spektakl. Zanim odpowie, zapisujesz swój numer na liście zastępstw w szatni. Tym razem czytelnie."),
    },
)
