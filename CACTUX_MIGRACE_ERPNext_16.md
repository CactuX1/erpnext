# Migrace úprav CactuX na ERPNext 16

## Stav a rozsah

Pracovní větev `codex/cactux-v16-migration-wip` vychází ze stabilního ERPNext **v16.62.0**, commit `76df2a3f07707d8741862b28f2dfa18078763580`. Porovnávaná produkční aplikace odpovídala zdrojovému základu `v16.0.0-rc.2`; konfigurovaný produkční Docker image měl stejné označení. Kód aplikace se hlásil jako `16.0.0-dev` a neměl vlastní Git historii.

Oproti tomuto základu bylo nalezeno 14 změněných zdrojových souborů a nový modul **BOM Update V2**. Přenos zachovává vlastní úpravy výroby a skladu, především:

- BOM Update V2 pro vytváření nových verzí nadřazených kusovníků při výměně podřazeného BOM.
- Nastavení phantom BOM včetně zobrazení a editace po potvrzení. Změna příznaku ve formuláři nemaže existující položky. Rozbalení zohledňuje příznak podřazeného BOM i skladové množství.
- Pole vazeb výrobního příkazu na materiálový požadavek a prodejní objednávku; vybraná pole zůstávají viditelná a editovatelná po potvrzení.
- Filtr skupiny položek při načtení položek inventury a červené zvýraznění nedostatečně převedeného nebo nadměrně spotřebovaného materiálu v reportu výrobních příkazů.
- Filtrování řádků plánování materiálu podle data dodání, plánu, položky a skladu. Odpovídající funkčnost nová verze již obsahuje.
- Původní odkazy výroby, které nová pracovní plocha neobsahovala, doplňuje karta **Additional Manufacturing**. Postranní nabídka zůstala na testované kopii stejná.

## Záměrné změny chování

Po porovnání s původním provozem byly odsouhlaseny následující standardní výpočty nového ERPNext:

- Průběžná doba výroby se počítá podle nejdelší návazné cesty kusovníkem, místo dřívějšího použití počtu směn jako počtu dní.
- Pojistná zásoba se započítává jednou pro položku, nikoli opakovaně na každém řádku potřeby.
- Dostupná zásoba zohledňuje rezervace pro výrobu, subdodávky a výrobní plán. To může změnit plánovanou výrobu a potřebu komponent oproti původnímu reportu.

Nový plánovací report u některých výrobních řádků navíc doplňuje interní údaj o výchozím dodavateli. Na ověřovaných datech šlo o řádky typu výroba; při vytváření nákupních objednávek se používají řádky typu nákup.

## Ověření

Testy běžely v izolovaném Docker prostředí bez připojení k produkční databázi, produkčním službám nebo produkčnímu kódu. Z dodaného ZIPu byly obnoveny samostatné kopie databáze; jedna sloužila pro původní aplikaci a druhá pro upgrade. Na druhé kopii doběhl upgrade na Frappe **16.62.1** a ERPNext **16.62.0**. Počet kusovníků, výrobních příkazů, položek, skladových záznamů a všech 12 vlastních polí se v prověřovaných počtech nezměnil.

Přímé automatické porovnání původní a migrované verze na datech z archivu:

- Všech **192 aktivních kusovníků s položkami** poskytlo při výchozím způsobu rozbalení stejné výsledky; včetně samostatných kontrol phantom podkusovníků šlo o 232 porovnání.
- Všech **19 nalezených kombinací skladu a skupiny položek** vrátilo stejné výsledky skladového filtru.
- Všech **40 ověřených scénářů filtrů plánování** podle data, plánu, skladu a položky vrátilo stejné řádky a množství. Nová verze navíc předává číslo BOM z řádku plánu.
- Po vypnutí pojistné zásoby a dočasném vynulování rezervací v obou izolovaných testovacích transakcích se u porovnaného reportu neprojevily další rozdíly v množství; u výrobních řádků přibyl interní údaj o výchozím dodavateli.
- BOM Update V2 vytvořil na stejné reálné struktuře shodných **8 nových nadřazených verzí** včetně položek a cen. Pro tento scénář byl jeden neaktivní podřazený BOM dočasně aktivován pouze v testovacích transakcích, které byly následně vráceny. Bez toho obě verze shodně hlásily neaktivní BOM.
- Původní a nová verze se shodují v testovaných scénářích skladového dialogu, zvýrazňování materiálů a zachování obsahu BOM při změně phantom příznaku.

Další kontroly:

- Prošlo **287/287** standardních testů výrobních příkazů, **79/79** testů inventury, **50/50** testů plánovacího reportu a **16/16** testů hlavního výrobního plánu.
- Prošlo **91/93** testů BOM. Dvě selhání ocenění se opakovala i na čistém upstreamu `v16.62.0` ve stejném testovacím prostředí.
- Prošlo 13 doplněných integračních testů skladových skupin, phantom BOM a validací BOM Update V2. Integrační testy samotné výměny BOM rovněž prošly.
- Prošlo 20 JavaScriptových testů, včetně čtyř doplněných testů vlastního chování, a čtyři kontroly pracovní plochy a metadat polí.

## Omezení

Archiv databázových souborů pravděpodobně vznikl za běhu MariaDB. Obnovená kopie prošla obnovou a umožnila vytvořit SQL dump, ale databázový protokol hlásil problém s vyhledávacím indexem a tabulkou chybových záznamů. Výsledky proto platí pro tuto obnovenou kopii a uvedené testovací scénáře; neprokazují úplnou konzistenci původního archivu ani shodu všech možných stavů.

Před produkčním nasazením je nutná samostatná zkouška upgradu z aktuální **konzistentní databázové zálohy** a ověření výsledků v odpovídajícím izolovaném prostředí. Produkční upgrade ani nasazení touto prací neproběhly.
