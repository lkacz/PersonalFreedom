from .format import Choice, Story


STORY = Story(
    title="Siedem różowych, jeden szary",
    description="Po wichurze na pętli tramwajowej stoi siedem flamingów. W zoo powinno być osiem. Brakuje akurat tego, którego nikt nie szukałby wśród różowych ptaków.",
    titles=(
        "Pasażerowie bez biletów", "Pierwszy kurs", "Siedem szyi", "Dwa szare ptaki",
        "Od strony rzeki", "Wolna hala", "Następny przystanek",
    ),
    opening=(
        "O piątej rano budzi cię telefon z zajezdni. — Czy wasze flamingi mają obrączki? — pyta motornicza. Odpowiadasz, że owszem. "
        "— To dobrze. Bo biletów raczej nie mają.\n\n"
        "W nocnej wichurze topola położyła się na siatce woliery. Na bocznym peronie pętli liczysz siedem wygiętych szyi. "
        "Pani Halina z tramwaju trzyma ludzi z dala od ptaków, a twoja ekipa z zoo zabezpiecza plac. Halina przybiegła z mieszkania nad dyspozytornią w kapciach. "
        "Wyjmujesz z plecaka zapasową parę. Na mokrej ławce lądują {boots}.\n\n"
        "Liczysz od nowa. Brakuje Kluski. To najmłodszy ptak, wciąż szary jak mokra gazeta. Przez radio Halina już zdążyła poprosić całe miasto, żeby wypatrywało różowego."
    ),
    decisions=(
        Choice(
            "Ludzie z porannego targu czekają przy bramie zoo, dwa przystanki stąd. Jedni z wiadrami kwiatów, drudzy z ciastem na sprzedaż. "
            "Obok nich stoi wasz sprzęt do przewozu stada. Po wichurze jeździ jeden krótki wagon. Halina może dowieźć na pętlę sprzęt albo ludzi z towarem. "
            "Druga grupa ruszy pieszo. Weterynarka zostaje przy flamingach.",
            "Kogo prosisz Halinę zabrać w pierwszym kursie?",
            ("Zespół ze sprzętem", "Szybciej osłonicie stado od ulicy. Handlarze będą sami nieść swoje rzeczy.",
             "Wagon wraca z parawanami. Przez szparę widzisz jeszcze kwiaciarkę, która próbuje podnieść dwa wiadra naraz. W końcu zostawia jedno pod wiatą."),
            ("Ludzi z targu", "Uratują towar. Twoja ekipa dłużej postoi ze stadem na mokrej pętli.",
             "Z tramwaju wysiada rodzina z trzypiętrowym tortem. Górne piętro jedzie na kolanach dziadka. Ludzie z zoo idą już chodnikiem, zlani deszczem jak po kąpieli."),
        ),
        Choice(
            "Przychodzą dwie wiadomości. Kwiaciarka widzi szarego ptaka pod pasiastą markizą. Halina widzi drugiego w lusterku pustego wagonu. "
            "Markiza stoi po drugiej stronie targowiska. Wagon za chwilę ma wrócić do zajezdni. Masz czas sprawdzić jeden trop, zanim drugi zniknie. "
            "Przy siedmiu pozostałych flamingach zostaje doświadczony zespół.",
            "Dokąd idziesz z weterynarką?",
            ("Pod markizę", "Targ zaraz się otworzy. Jeśli Kluska tam jest, chcecie go odnaleźć przed kupującymi.",
             "Kwiaciarka odsuwa ludzi od swojego stoiska i zaprasza was na tyły. Spod markizy wystaje długi dziób. Zdecydowanie zbyt prosty na flaminga."),
            ("Do pustego wagonu", "Wagon za chwilę odjedzie. Jeśli źle odczytaliście odbicie, na targu trudniej będzie znaleźć drugi ślad.",
             "Halina zatrzymuje wagon. Przechodzicie wzdłuż pustych siedzeń. Pod jednym leży rękawiczka, pod drugim papierek po krówce. Ptak w lusterku wciąż stoi na swoim miejscu."),
        ),
        Choice(
            "Cała ósemka jest już pod opieką zoo, lecz naprawa woliery potrwa tydzień. Weterynarka zatwierdza dwa miejsca na ten czas. "
            "W starej hali przy pętli ptaki zamieszkają razem. W sobotę ma się tam odbyć giełda staroci. Drugi ogród ma dwie sąsiednie woliery. "
            "Ptaki będą się widzieć i słyszeć, ale podzielicie stado na dwie grupy i czeka je długa podróż.",
            "Które miejsce wybierasz na ten tydzień?",
            ("Poproś o halę przy pętli", "Stado zostanie razem. Giełda będzie musiała znaleźć adres w środku sezonu.",
             "Halina dostaje klucze do hali. Na tablicy ogłoszeń zostają po wczorajszej zapowiedzi cztery pinezki i jasny prostokąt. Ktoś pyta z nadzieją, czy giełda się jeszcze odbędzie."),
            ("Umów transport do drugiego zoo", "Giełda zachowa swój termin. Zespół z zoo dopilnuje przeprowadzki obu grup.",
             "Weterynarka dobiera grupy tak, by Kluska znalazł się z dorosłym ptakiem, za którym najczęściej chodzi. Halina zanosi klucze organizatorce giełdy."),
        ),
    ),
    first={
        "A": (
            "Parawany stoją, ulica znika ptakom z oczu. Możesz wreszcie iść po drugie wiadro kwiaciarki. "
            "Po powrocie odkrywasz za parawanem osobliwy sklep: ludzie z kolejki przerzucają sobie wiązanki z rąk do rąk, żeby nadrobić spóźnienie. "
            "Kwiaciarka zawiązuje ci na nadgarstku gumkę z bukietu. — Oddasz, jak znajdziesz szarego."
        ),
        "B": (
            "Gdyby ktoś zapytał, co najbardziej smakuje na zimnej pętli o szóstej, cała ekipa odpowie: górne piętro tortu. "
            "Dziadek przyznaje, że na zakręcie usiadł na nim łokciem i takiego już nie sprzeda. W zamian prosisz go, by pokazał handlarzom zdjęcie szarego flaminga. "
            "Po chwili cały rząd straganów zna Kluskę po imieniu."
        ),
    },
    second={
        "AA": (
            "Pod markizą stoi czapla. Gdy na targ przyjeżdża dostawca ryb, odlatuje nad rzekę. Kwiaciarka pokazuje wam przejście dla dostaw. "
            "Za halą targową ciągnie się długa kałuża, a w niej brodzi Kluska. Halina odwołuje alarm z zajezdni: z wagonu widziała w lusterku właśnie tylną ścianę hali. "
            "Oddajesz kwiaciarce gumkę. Ściska nią przemoknięte włosy i pierwszy raz tego ranka siada."
        ),
        "AB": (
            "Prosisz Halinę, żeby pokazała dokładnie, gdzie widzi ptaka. Stajesz na jej miejscu i patrzysz ponad siedzeniami. "
            "Lusterko obejmuje bramę hali po drugiej stronie ulicy! Za nią w kałuży drepcze Kluska. Gdy weterynarka przejmuje opiekę nad ptakiem, z targu przychodzi zdjęcie dostojnej czapli na wiadrze róż. "
            "Kwiaciarka sama dopisała: „Ten już może zostać”."
        ),
        "BA": (
            "Kwiaciarka zaprasza was na zadziwiający pokaz. Czapla cierpliwie przygląda się otwieraniu skrzynek u sąsiada z rybami. "
            "Robisz zdjęcie i cofasz się przed wózkiem dziadka od tortu. — Szary z obrazka chodził tam, za magazynem — mówi. — Myślałem, że po niego idziecie. "
            "Za halą Kluska miesza dziobem w kałuży. W lusterku wagonu po drugiej stronie bramy miga czapka Haliny."
        ),
        "BB": (
            "Halina zasłania dłonią kolejno każdą szybę. Ptak znika dopiero przy otwartych drzwiach. Patrzycie wprost na bramę hali targowej po drugiej stronie ulicy. "
            "Za nią, w kałuży, weterynarka rozpoznaje Kluskę. Z bazaru dzwoni dziadek. Jego wnuczka zaczęła już rysować telegram: „Wasza czapla odleciała sama”. "
            "Musisz go poprosić, żeby mimo wszystko wysłali rysunek."
        ),
    },
    endings={
        "AAA": ("Giełda pod chmurką",
                "Kwiaciarka odstępuje handlarzom boczną alejkę przy straganach. Miejsca starcza dla połowy chętnych, więc druga połowa rozkłada się w niedzielę. "
                "Na używanym leżaku znajdujesz wiadro, którego wtedy nie zdołała zabrać. Niesiesz je, zanim ktokolwiek zdąży poprosić. W hali Kluska śpi wśród siedmiu sąsiadów z głową schowaną pod skrzydłem."),
        "AAB": ("Widok od wody",
                "Na giełdzie kupujesz używaną lornetkę. Pierwszą osobą, której ją pożyczasz, jest kwiaciarka. Pokazuje ci czaplę przy rzece; sąsiad od ryb uznał ją za stałą klientkę. "
                "Gdy po tygodniu obie grupy flamingów wracają do jednej woliery, zapraszasz kwiaciarkę na poranny obchód. Tym razem razem przyjeżdżacie pierwszym tramwajem."),
        "ABA": ("Lusterko od motorniczej",
                "Giełda na tydzień przenosi się na rozległy peron nieczynnego dworca. Halina podarowuje organizatorce stare lusterko, żeby z kasy widziała też ostatnie stoisko. "
                "Kwiaciarka sprzedaje jej pierwsze róże za pół ceny; dwa przystanki piechotą pamięta do dziś. Kiedy ptaki opuszczają halę, zostajesz z nią, żeby przenieść z powrotem wszystkie składane stoły."),
        "ABB": ("Przedmiot z historią",
                "Na giełdzie Halina wypatruje takie samo lusterko jak w swoim wagonie. Wręcza je kwiaciarce, która od tamtej nocy mówi, że chciałaby mieć oczy także z tyłu stoiska. "
                "Z drugiego zoo dostajesz film. Po otwarciu przejścia między grupami pierwszy przechodzi dorosły ptak. Kluska zostaje po swojej stronie jeszcze kilka minut. Ma tam wyjątkowo porządną kałużę."),
        "BAA": ("Stolik przy rybach",
                "Dziadek od tortu zwołuje targowych sąsiadów. W sobotę między chlebem a kwiatami wyrasta kilka stoisk ze starociami, reszta czeka do przyszłego tygodnia. "
                "Najwięcej osób gromadzi się przy starych aparatach, z których widać czaplę na dachu hali. Ty i dziadek składacie pusty wózek, kiedy słyszycie zza ściany osiem ptasich głosów. — Górne piętro stawia zoo — mówisz."),
        "BAB": ("Figurka z lukru",
                "Przez tydzień jeździsz z ekipą do sąsiedniego zoo. Dziadek zostawia wam na drogę po jednym kawałku ciasta. W sobotę rozstawia na giełdzie osiem cukrowych ptaków, siedem różowych i jednego szarego. "
                "Dziewczynka kupuje szarego. — Wiem, gdzie go szukać — mówi, wskazując zdjęcie kałuży za halą. Dziadek chowa ostatnie ciastko dla kierowcy transportu."),
        "BBA": ("Telegram",
                "Giełda odbywa się tydzień później. Organizatorzy tracą kilku sprzedawców, lecz zyskują małą kronikarkę. Wnuczka dziadka rysuje całą drogę Kluski, łącznie z ogromnym lusterkiem i bardzo małym tramwajem. "
                "Na otwarcie oddajesz jej honorowe miejsce za ladą. Pierwszy sprzedany rysunek wieszasz w pokoju opiekunów, przy telefonie. Od tej pory zawiadomienia z pętli zaczynacie od pytania o kolor ptaka."),
        "BBB": ("Kapcie Haliny",
                "Przy wejściu na giełdę wisi rysunek Kluski widzianego w lusterku. Poniżej ktoś stawia kapcie Haliny z kartką „Rzeczy znalezione”. Motornicza odbiera je dopiero po zmianie. "
                "Kiedy wypada kurs po ptaki z sąsiedniego zoo, bierzesz do samochodu dwa termosy z herbatą. Jeden zostaje w zajezdni dla kobiety, która wybiegła tamtego ranka z domu, zanim zdążyła się ubrać."),
    },
)
