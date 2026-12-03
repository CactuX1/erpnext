# Sestavení Docker image CactuX ERPNext

Workflow [Publish CactuX ERPNext image](.github/workflows/cactux-docker-image.yml) sestaví a odešle jediný aplikační image na Docker Hub. Jeden multi-platformní tag obsahuje `linux/amd64` a `linux/arm64`. Aplikační image lze použít pro backend, front-end, workery a další Frappe procesy; MariaDB a Redis nejsou součástí tohoto image.

## První nastavení

1. Sloučit změny workflow do `version-16`. Výchozí větev repozitáře není nutné měnit: vydání lze spustit Git tagem na commitu obsaženém ve `version-16`.
2. V Docker Hubu vytvořit nebo zpřístupnit repozitář `cactuxcz/erpnext`. Účet a token musejí mít právo tento repozitář číst a zapisovat do něj.
3. V Docker Hubu v nastavení repozitáře zapnout **immutable tags** pro release tagy. Pro volbu „Specific tags are immutable“ použít pravidlo:

   ```text
   ^[0-9]+\.[0-9]+\.[0-9]+-cactux\.[1-9][0-9]*$
   ```

   Workflow kontroluje, že pravidlo odpovídá vydávanému tagu. Serverová neměnnost je důležitá i pro souběžné pokusy o push mimo tento workflow. Podrobnosti jsou v [dokumentaci Docker Hubu](https://docs.docker.com/docker-hub/repos/manage/hub-images/immutable-tags/).
4. Ve forku v **Settings → Secrets and variables → Actions** vytvořit repository secrets:
   - `DOCKERHUB_USERNAME` – Docker Hub uživatelské jméno.
   - `DOCKERHUB_TOKEN` – Docker Hub osobní přístupový token s oprávněním číst a zapisovat `cactuxcz/erpnext` a číst nastavení repozitáře a tagů.

Token nevkládat do kódu ani do vstupního pole workflow. Repo musí povolit GitHub Actions a výchozí `GITHUB_TOKEN` musí mít oprávnění k zápisu obsahu pro vytvoření release Git tagu.

## Vydání

1. Na GitHubu otevřít **Releases → Draft a new release → Choose a tag**, zadat nový tag `cactux-image/16.62.0-cactux.1`, jako cíl zvolit `version-16` a vydání publikovat. Vytvoření tagu spustí workflow; výchozí větev není třeba měnit. Alternativně vytvořit a odeslat tentýž tag příkazem Git.
2. Image tag bude `16.62.0-cactux.1`. Další vlastní vydání na stejném základu mohou být `16.62.0-cactux.2`, `16.62.0-cactux.3` atd. Základ před `-cactux.` musí odpovídat `__version__` v ERPNext; interní verze aplikace se nemění.
3. Workflow ověří oprávnění, neměnnost a dostupnost Docker tagu a vytvoří Git tag `cactux-image/16.62.0-cactux.1` na vybraném commitu. Použije [oficiální Frappe Docker layered Containerfile](https://github.com/frappe/frappe_docker/blob/main/images/layered/Containerfile) a `apps.json` předané jako BuildKit secret.
4. Po buildu publikuje `cactuxcz/erpnext:16.62.0-cactux.1`, ověří obě architektury i digest a uvede image, digest a zdrojový commit v souhrnu běhu. Tag `latest` nemění.

Workflow používá Frappe `v16.62.1` a ověřený commit `frappe_docker` uvedený v jeho konfiguraci. Při změně základu ERPNext je nutné samostatně ověřit a aktualizovat kompatibilní verzi Frappe a image `frappe/base` a `frappe/build`.

Pokud build selže před publikací, může Git tag již existovat. Opakování stejného vydání je povoleno pouze pro stejný commit a pokud Docker tag ještě neexistuje. Jestliže push proběhl a selhalo až následné ověření, nejprve zkontrolujte výstup na Docker Hubu; existující neměnný tag se nepřepisuje.

Ruční spuštění přes **Actions → Run workflow** funguje pouze tehdy, když workflow existuje také ve výchozí větvi repozitáře; při něm se vybírá `version-16`.

Workflow nyní nespouští testovací sady, nenasazuje image a neprovádí databázovou migraci. Produkční upgrade vyžaduje samostatný postup a ověření.
