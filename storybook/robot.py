from .format import Choice, Story


STORY = Story(
    title="Dzwon spod jeziora",
    description="Jesteś robotem nurkowym. Pani Pola zleca ci wydobycie szkolnego dzwonu z zatopionej wsi. Zapłatę przynosi w słoiku po musztardzie.",
    titles=(
        "Zlecenie w drobnych", "Miejsce na pokładzie", "Ulica bez powietrza",
        "Pięć minut w szkole", "Grzechotka", "Jeden kosz", "Co zostało na brzegu",
    ),
    opening=(
        "Zwykle wyławiasz z jeziora hulajnogi. Masz szerokie ramiona, dwie kamery i głos spikera kolejowego. "
        "Dziś drobna kobieta stawia ci na ramieniu słoik monet. – Na prąd – mówi. – I proszę mi nie mówić, że to za mało. "
        "Już trzech panów od koparek powiedziało.\n\n"
        "Pani Pola chce jeszcze raz usłyszeć szkolny dzwon. Jej szkoła od czterdziestu lat stoi na dnie jeziora zaporowego. "
        "Na czas remontu woda opadła. Teraz łódź z wyciągarką może na dzień podpłynąć nad samą wieś. "
        "Kiedy się schylasz, hełmem prawie strącasz jej słoik. Pola czyta nazwę na obudowie: {helmet}. "
        "– Jak na kogoś w takim kapeluszu, strasznie długo się pan zastanawia."
    ),
    decisions=(
        Choice(
            "Maszynista zmieści na pokładzie jeszcze jedną osobę. Pola pamięta drogę do szkoły po kolei od każdej furtki. "
            "Witek, przewoźnik, mierzył głębokość przy starych zabudowaniach i umie czytać obraz z sonaru. "
            "Z lądu będą cię słyszeć oboje. Tylko na pokładzie widać to, co przekazują twoje oczy.",
            "Kogo prosisz na pokład?",
            ("Zapraszasz Polę", "Dostaniesz przewodniczkę po dawnej wsi. Mapę dna trzeba będzie czytać samodzielnie.",
             "Pola siada na twojej skrzyni i wkłada lakierki do pustego wiadra, żeby ich nie pochlapać. "
             "Spod płaszcza wystają kalosze w żółte kaczki. – Przewidziałam stanowisko pana w tej kwestii."),
            ("Zapraszasz Witka", "Łatwiej wam będzie znaleźć bezpieczne przejście. Pola po raz kolejny zostanie na brzegu.",
             "Witek odpina od radia długi przewód. Drugi koniec daje Poli. – Jak mnie pani będzie poprawiać, "
             "to prosto do ucha, bo przy ludziach się czerwienię. – Po chwili z brzegu płynie pierwsza poprawka. Witek czerwienieje."),
        ),
        Choice(
            "Dzwon wisi przy wejściu na metalowym wysięgniku. Wtykasz pod klosz dwa palce. Głucho. Brak serca. "
            "– Jest w popielniku – mówi przez radio Pola. – Schowałam je, jak kazali nam się wyprowadzić. "
            "Myślałam, że bez dzwonka nie skończą lekcji.\n\n"
            "Z brzegu odzywa się jeszcze ktoś. To jej dawny kolega Janek. Prosi o zdjęcie ściany ich klasy, "
            "zanim znowu podniosą wodę. Maszynista daje ci pięć minut, a potem trzeba już szykować kosz do wyciągania.",
            "Gdzie spędzisz te pięć minut?",
            ("Poszukasz serca w popielniku", "Spróbujesz wydobyć rzecz schowaną przez Polę. Janek nie dostanie zdjęcia.",
             "Popiół dawno wypłukało. Na dnie wygarniasz owalny kawał żelaza na haku. "
             "Jest nieduży, mieści ci się w pojemniku na znaleziska. – Czyli jednak zrobiłam to naprawdę – mówi Pola cicho."),
            ("Sfotografujesz klasę Janka", "Janek zobaczy swoją salę. Dzwon, jeśli go wyciągniesz, będzie wymagał nowego serca.",
             "Przesuwasz snop światła po kaflach. Na jednym została zielona ryba o sześciu płetwach. "
             "Janek, gdy opisujesz mu ją przez radio, z oburzeniem prostuje: – To jest kogut. – Robisz drugie zdjęcie, z bliska."),
        ),
        Choice(
            "Pod wysięgnikiem leżą płasko drewniane drzwi. Kiedy omiatasz je lampą, widzisz karby z imionami i datami. "
            "Tu dzieci mierzyły wzrost. Najwyższa kreska podpisana jest „pani woźna, bez koka”. Nawet maszynista się śmieje.\n\n"
            "Dzwon waży tyle co ty. Drzwi trzeba podnieść płasko, inaczej się rozpadną. W jednym koszu dzwon zmiażdżyłby drewno. "
            "Dziś zdążycie wyciągnąć tylko jedno. Pola zamawiała u ciebie po prostu dzwon. Teraz długo milczy. "
            "– Nie wiedziałam o drzwiach. Proszę wybrać. Ja bym wybierała do jutra.",
            "Co zabierasz na brzeg?",
            ("Wracasz po dzwon", "Dotrzymasz pierwszej obietnicy. Karby z imionami zostaną pod wodą.",
             "Ustawiasz kosz pod wysięgnikiem. Kiedy dzwon rusza ku powierzchni, mały okoń płynie za nim aż do światła. "
             "Po raz pierwszy od czterdziestu lat na szkolnym korytarzu zmienia się cień."),
            ("Podnosisz drzwi", "Wracają imiona ludzi z obu brzegów. Dzwon pozostanie we wsi.",
             "Chwytasz ramę kosza. Drzwi są czarne, dopóki nie dotyka ich powietrze. "
             "W świetle dnia z ciemnych rys wychodzą kolejno litery. Na nabrzeżu ludzie podają sobie okulary."),
        ),
    ),
    first={
        "A": "– Po lewej będzie pies. – Widzisz kamienne uszy wystające z mułu. – Tutaj w prawo. "
             "Za następną furtką twoja mapa kończy się białą plamą. Pola każe policzyć schodki. Po szóstym się zatrzymujesz. "
             "Na monitorze przed nią pokazuje się szkolna wycieraczka. Pola starannie wyciera o pokład oba kalosze.",
        "B": "Na ekranie sonaru Witek odróżnia sklep od szkoły po rowie od strony boiska. Przechodzisz rowem prosto pod okno. "
             "– Tam była ławka dla niegrzecznych – podpowiada z lądu Pola. – A na niej mój ojciec – dodaje Witek. "
             "Okazuje się, że jego długie uszy, z których śmiała się Pola, nadal ktoś w tej wsi dziedziczy.",
    },
    second={
        "AA": "Wychodząc ze szkoły, obijasz pojemnik o framugę. Serce brzęczy ci w boku jak klucze w tornistrze. "
              "Pola na pokładzie przykłada słuchawkę do ucha maszynisty. – Słyszy pan? Kazałam mu przynieść dzwon, zrobiłam z niego cały tornister. "
              "Gdy się obracasz, na progu błyska jasna rysa.",
        "AB": "W drodze do wyjścia Pola prosi o jeszcze jedno ujęcie dla Janka. Przesuwasz kamerę niżej. "
              "Zielony kogut rzeczywiście ma dziób, a pod spodem napisano koślawym pismem „ryba”. Pola trzęsie się ze śmiechu aż na pokładzie "
              "dzwonią jej buty w wiadrze. Przy progu coś jaśnieje w świetle.",
        "BA": "Na powrocie zaczepiasz pojemnikiem o gałąź i żelazo dzwoni ci w boku. Z brzegu natychmiast odzywa się Pola: "
              "– Moje! Witek włącza nagrywanie w telefonie. Jego ojciec nie bardzo już słyszy przez radio, ale w domu można podkręcić głośność. "
              "Gałąź osuwa się z progu, odsłaniając jasną kreskę.",
        "BB": "Witek patrzy w monitor i blednie. W rogu zdjęcia jest jeszcze fryz małych niebieskich łodzi. Jedna ma uszy zamiast żagla. "
              "Robisz zbliżenie dla jego ojca. Witek odruchowo zbliża radio do monitora, jakby Pola mogła zobaczyć zdjęcie na słuch. "
              "Zawracasz do wejścia. Na progu świeci drobna rysa.",
    },
    endings={
        "AAA": ("Jedna długa przerwa", "Na pokładzie Pola sama zawiesza wyłowione serce. Pierwsze uderzenie wyrywa się jej przy poprawianiu haka. "
                "Po drugiej stronie jeziora ktoś natychmiast gwiżdże jak na koniec lekcji. Pola wyjmuje lakierki z wiadra. "
                "W jednej ma drugą garść drobnych. Wykupuje u Witka całą łódź, żeby przewiózł gwiżdżącego Janka na kawę."),
        "AAB": ("Serce w kieszeni", "Pola znajduje swój karb na drzwiach. Sięga ci ledwie do łokcia. Janek dostaje pod palec swoją kreskę, "
                "chociaż nie przynosisz mu zdjęcia. Kiedy już wszyscy idą do domu, dajesz Poli wyłowione serce. "
                "Wrzuca je do słoika po drobnych i potrząsa. – Inaczej brzmi – przyznaje. Potrząsa jeszcze raz."),
        "ABA": ("Kogut wybija dwunastą", "Dzwon wychodzi cały, tylko niemy. Janek na pokładzie długo ogląda zdjęcia swojej klasy. "
                "Obiecuje odlać nowe serce; po szkole przepracował czterdzieści lat w odlewni. Kiedy wraca z gotową częścią, "
                "na jej boku tkwi krzywy kogut. Pola pokazuje go dzieciom, zanim po raz pierwszy pozwala zadzwonić."),
        "ABB": ("Jeszcze centymetr", "Przy drzwiach gromadzą się dawni uczniowie. Janek próbuje rozpoznać się po wzroście, ale z pomocą przychodzi zdjęcie z klasy. "
                "Pod rybą, którą uparcie nazywa kogutem, Janek podpisał się tak samo jak przy jednym z karbów. W obu podpisach J ma ogon zawinięty dwa razy. Pola staje dziś boso przy swojej kresce. "
                "– Urosłam – mówi ze zdumieniem. Na brzegu ktoś już prosi o ołówek dla wnuczki."),
        "BAA": ("Prom na głos", "Gdy zawieszasz serce, Witek prosi, żebyście zaczekali. Przewozi Polę z brzegu na pokład. "
                "Dopiero z jej ręką na haku rusza dzwon. Z drugiego brzegu odpowiada ktoś garnkiem. To ojciec Witka, który nie wsiada już do łodzi. "
                "Odtąd Witek, zamiast trąbić pod jego domem, raz na trasę ciągnie za sznur. Garnek odpowiada zawsze."),
        "BAB": ("Bez koka", "Witek odnajduje na drzwiach imię ojca, dużo niżej, niż się spodziewał. Jankowi brakuje zdjęcia klasy, "
                "ale kreskę woźnej pamięta jak własny nos. Przejeżdża po niej palcem i zaczyna opowiadać, jak do mierzenia rozpuściła włosy. "
                "Pola słucha z żelaznym sercem w ręku. Nikt jej nie pogania, kiedy długo nie chce go puścić."),
        "BBA": ("Blaszany kubek", "Na brzegu wyjaśniasz Poli, że wracasz z pustym kloszem. Witek pokazuje jej klasę na monitorze. "
                "Ojciec Witka rozpoznaje swoją łódkę z uszami i zamiast przemowy podaje Poli blaszany kubek. "
                "Stuka nim z zewnątrz w dzwon. Wychodzi dźwięk zupełnie inny niż kiedyś. Pola oddaje kubek następnej osobie. – A twój jaki będzie?"),
        "BBB": ("Dwie strony jeziora", "Witek zawozi ojca do pracowni, gdzie powoli zabezpiecza się mokre drzwi. Obok karbu taty wisi zdjęcie klasy z oślimi uszami. "
                "Janek rozpoznaje winowajcę i po czterdziestu latach musi przestać oskarżać Polę. Widujesz ich potem na promie "
                "przy jednym stoliku. Słoik po musztardzie stoi między nimi pełen ołówków. Rysunki są daleko bardziej złośliwe niż tamten pierwszy."),
    },
)
