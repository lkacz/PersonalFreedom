from .format import Choice, Story


STORY = Story(
    title="Proporzec w błocie",
    description="Kto przyniesie proporzec, ten zdobędzie dla swojej wsi tydzień wypasu. Tylko jak wygrać turniej z krową?",
    titles=(
        "Honorowa straż przy krowie",
        "But Meli",
        "Kto widział Pchełkę?",
        "Przeprawa",
        "Cena jednego ogona",
        "Przy ostatnim słupku",
        "Pierwsza trawa",
    ),
    opening=(
        "Na odprawie dowiadujesz się, że straż zamkowa wystawia cię do turnieju. Dostajesz "
        "do przeczytania spis uzbrojenia. Pierwsza pozycja to {helmet}, druga to {shield}. "
        "Pod spodem babcia dopisała marchew.\n\n"
        "Za rzeką, na wyspie, pasie się Pchełka. Niebieski proporzec przywiązano jej do kantara. Kto przyniesie "
        "proporzec pod dzwon, ten zdobywa dla swojej wsi pierwszy tydzień na wiosennym pastwisku. "
        "Po zimie w stodole babci prześwituje już dno.\n\n"
        "Obok ciebie Mela z drugiego brzegu poprawia wielkie buty po bracie. "
        "— Jakby kto pytał, jestem tu dla sławy — mówi. Z jej kieszeni wystaje druga marchew."
    ),
    decisions=(
        Choice(
            "Po strzale z bicza ruszacie groblą. Tuż przed zagrodą Mela zapada się w błoto po kolano. "
            "Próbuje zrobić krok i siada z głośnym plaśnięciem. Tymczasem przekrzywiona furtka "
            "otwiera się pod ciężarem Pchełki. Za nią przepychają się cielęta.",
            "Masz czas albo wyciągnąć Melę, albo dopaść furtki. Co robisz?",
            (
                "Podaj Meli rękę",
                "Razem wydostaniecie but. Cielęta zdążą wybiec.",
                "Mela wyskakuje na suchy grunt w jednej skarpecie. Wracasz po but i wyławiasz "
                "go pełnego małych żab. Tymczasem cztery cielęta sadzą przez rozwieszone nad wodą pranie.",
            ),
            (
                "Domknij furtkę",
                "Utrzymasz cielęta w zagrodzie. Mela sama powalczy z błotem.",
                "Zatrzask wskakuje tuż przed czterema mokrymi nosami. Pchełka jest już na zewnątrz. "
                "Za tobą Mela wyciąga nogę z buta. Sam but znika pod wodą. — Był pożyczony! — woła.",
            ),
        ),
        Choice(
            "Pchełka stoi pod wierzbą na drugim końcu wyspy. Odpinasz proporzec, ale woda już "
            "przelewa się przez groblę. Podpływa przewoźniczka. Zabierze was i krowę na prom, "
            "jeśli ręczysz za jej nowe deski. Możecie też obejść wyspę mielizną. Przez ten czas "
            "ludzie na brzegu będą czekać z zamkniętym pastwiskiem.",
            "Jak wrócicie z Pchełką?",
            (
                "Płyń promem",
                "Zdążycie na czas. Zostawisz tarczę pod zastaw za pokład.",
                "Tarcza ląduje za ławką sterniczki. Przez pół przeprawy Pchełka stoi jak posąg. "
                "Potem zauważa własne odbicie, stawia kopyto na ławce i słychać cichy trzask.",
            ),
            (
                "Idź przez mieliznę",
                "Zachowasz tarczę. Nadłożycie drogi, prowadząc krowę.",
                "Idziesz po jasnym piasku tuż przy brzegu wyspy. Pchełka nagle przestaje stawiać kroki. "
                "Mela łamie swoją marchew na jedenaście kawałków. Pchełka rusza. Szkoda, że zakrętów jest dwanaście.",
            ),
        ),
        Choice(
            "Pod dzwon docieracie razem. Proporzec masz w ręku, więc tydzień trawy należy się twojej wsi. "
            "Mela proponuje wymianę. Otworzy swoją studnię przy pastwisku dla całego waszego brzegu, "
            "jeżeli teraz oddacie pierwszy wypas jej wsi. Latem studnia oszczędzi wam godzin noszenia wody. "
            "Tylko czym babcia nakarmi krowy w poniedziałek?\n\n"
            "Babcia wyjmuje ci z kieszeni ogryzek marchwi. — Mnie tu latem też będzie gorąco. "
            "Nie zasłaniaj się mną, tylko wybierz.",
            "Co obwieścisz ludziom pod dzwonem?",
            (
                "Weź tydzień wypasu",
                "Twoja wieś ma paszę od jutra. Latem wciąż będziecie nosić wodę z rzeki.",
                "Dzwon odzywa się raz. Babcia otwiera furtkę dla waszych krów. Mela zawija "
                "klucz od studni w chustkę. Przez chwilę obie liczą zwierzęta w milczeniu.",
            ),
            (
                "Wymień trawę na wodę",
                "Obie wsie będą korzystać ze studni. Na najbliższy tydzień musicie znaleźć paszę.",
                "Wieszasz klucz od studni na haku przy dzwonie. Mela pierwsza przegania swoje "
                "krowy przez furtkę. Babcia przysiada na korycie i na palcach liczy brakujące snopki.",
            ),
        ),
    ),
    first={
        "A": (
            "Zbieracie cielęta między prześcieradłami. Przy ostatnim zastaje was praczka z mokrym "
            "rękawem przyklejonym do policzka. — Turniej macie w tamtą stronę. Pranie jutro od szóstej. "
            "— Będziemy — obiecuje Mela w waszym imieniu. Praczka wskazuje niebieską szmatkę "
            "migającą między wierzbami. Jedna z koszul odchodzi w ślad za nią na czterech nogach."
        ),
        "B": (
            "Mela kuśtyka do zagrody na jednej skarpecie. Po drugiej stronie płotu chłopiec "
            "wyciąga jej but na patyku. — Mogę wystartować za rok? — pyta przez sztachety. "
            "Mela wkłada but, w którym coś przy każdym kroku robi chlup. Chłopiec już biegnie "
            "przodem. Wypatrzył Pchełkę po niebieskiej szmatce między wierzbami."
        ),
    },
    second={
        "AA": (
            "Na przystani czeka praczka. Wyciąga z pyska Pchełki ostatni rękaw koszuli i owija "
            "nim pękniętą ławkę. Przewoźniczka wpisuje wam dwie dniówki za naprawę. Mela "
            "dopisuje trzecią za pranie. Po raz pierwszy widzisz, by ktoś wracał z turnieju z grafikiem pracy."
        ),
        "AB": (
            "Przy dwunastym zakręcie czeka praczka. Macha koszulą, którą Pchełka najwyraźniej "
            "bierze za coś pysznego. Krowa pokonuje ostatnie metry kłusem. Praczka puszcza koszulę "
            "dopiero wtedy, kiedy obiecujesz jutro przytaszczyć ze wsi kocioł na wielkie pranie."
        ),
        "BA": (
            "Na przystani czeka chłopiec od buta. Stuka w złamaną ławkę. Drewno kruszy się w "
            "palcach. — Mamo, to ta, co ją już malowałaś trzy razy? — Przewoźniczka oddaje tarczę "
            "bez słowa. Chłopiec prosi cię na ucho, żeby rano pomóc mu wstawić zdrową deskę."
        ),
        "BB": (
            "Na ostatnim zakręcie Mela wylewa wodę z odzyskanego buta. Ze środka wypada garść "
            "owsa. — Brat nosi w nim przekąskę dla konia — przyznaje. Pchełka zjada wszystko "
            "razem ze sznurowadłem. Spod dzwonu dobiega śmiech chłopca, który łowił but na patyk."
        ),
    },
    endings={
        "AAA": (
            "Trzy dniówki",
            "O szóstej babcine krowy są po pierwszym śniadaniu. Ty z Melą stoicie po łokcie w pianie. "
            "Za dwa dni siadacie okrakiem na nowej ławce promu, każde z wiadrem wody dla domu. "
            "— Wygrana wyszła pracowita — zauważa Mela i przesuwa się, żeby zrobić ci miejsce.",
        ),
        "AAB": (
            "Zapłata w sianie",
            "Po naprawie promu przewoźniczka zamawia u was ławkę pod wierzbę przy studni. Płaci sianem. "
            "Praczka dorzuca dwa snopki za suche koszule. Tydzień schodzi wam na odrabianiu długów. "
            "Latem babcia i Mela siadają tam w cieniu i dzielą się dzbankiem wody. Babcia nalewa drugą szklankę.",
        ),
        "ABA": (
            "Koszula na mecie",
            "W poniedziałek taszczysz kocioł przez całą wieś. Babcia zostawia ci na dnie kubka "
            "najgęstszą śmietankę z pierwszej trawy. Latem nosicie tym samym kotłem wodę z rzeki. "
            "Pewnego dnia Mela chwyta za drugie ucho. — Pranie było wspólne. Jeszcze pamiętam.",
        ),
        "ABB": (
            "Siano na strychu",
            "Na strychu pralni schnie siano, którym praczka dotąd wypychała sienniki. Za kocioł "
            "i dzień pracy pozwala wam zabrać ostatni stóg. Po tygodniu babcia zwraca jej tyle samo "
            "świeżego. Pierwszą balię ze wspólnej studni napełniasz na wielkie pranie. Przynajmniej "
            "tym razem cielęta oglądają je zza płotu.",
        ),
        "BAA": (
            "Ławka rezerwowych",
            "Kiedy krowy twojej wsi skubią pierwszą trawę, pomagasz chłopcu wstawić ławkę na promie. "
            "Zostaje kawałek deski. Robicie z niego stopień dla dzieciaków noszących latem wodę z rzeki. "
            "Chłopiec wycina pod spodem swoje imię. Przewoźniczka schyla się, żeby je przeczytać.",
        ),
        "BAB": (
            "Pierwszy kurs",
            "Chłopiec i jego mama przypływają po deski. W drodze powrotnej przywożą babci siano na kredyt. "
            "Za tydzień odbiorą zapłatę w mleku. W lipcu chłopiec czerpie ze wspólnej studni wodę "
            "do mycia promu. Siadasz na ławce jego roboty. Trzyma nawet wtedy, kiedy dosiada się babcia.",
        ),
        "BBA": (
            "Owies w bucie",
            "Na osłodę przegranej chłopiec wiąże Meli but kawałkiem sznurka od proporca. Za rok "
            "sędziowie widzą pod dzwonem troje zawodników. Najmniejszy ma oba buty wypchane owsem. "
            "Rozpoznajesz jego patyk. Podajesz mu swój kubek wody, tej z rzeki. Wiesz, ile waży pełne wiadro.",
        ),
        "BBB": (
            "Klucz na sznurowadle",
            "Brat Meli sprzedaje wam owies dla krów na te kilka dni bez pastwiska. Kosztuje to "
            "twoją nagrodę za służbę w zamku. Pierwszego upalnego dnia widzisz, jak babcia zlatuje "
            "ze ścieżki do studni z pustym wiadrem. Klucz wisi wciąż na haku, już na porządnym "
            "sznurowadle. Babcia ma siłę wrócić drogą pod górę i jeszcze przy tym gwizdać.",
        ),
    },
)
