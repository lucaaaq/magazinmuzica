# Note pentru documentație (de copiat în Google Docs)

## Structura codului (pe scurt, pentru prezentare)

| Fișier | Ce conține |
|---|---|
| `magazinmuzica/settings.py` | toate constantele din laboratoare (STOC_MIN, K1, K2, N_MAX_403, K, T, Z, O, V, D, NZL ...), e-mail, logging |
| `magazin_muzica/models.py` | modelele (Lab 3, 5, 6, 7) + modelul `Accesare` (Lab 1 → Lab 9) |
| `magazin_muzica/middleware.py` | IP-ul clientului, salvarea accesărilor, notificarea de profil incomplet |
| `magazin_muzica/views.py` | paginile site-ului, produse, contact, 403, ofertă, promoții |
| `magazin_muzica/views_utilizatori.py` | înregistrare, confirmare e-mail, login (logări eșuate, suspendare), profil |
| `magazin_muzica/forms.py` / `validators.py` | formularele și funcțiile de validare |
| `magazin_muzica/utils.py` | funcții folosite în mai multe locuri (e-mail, 403, vârstă, cod cerere) |
| `magazin_muzica/admin.py` | interfața de administrare (Lab 4, Lab 8) |
| `magazin_muzica/signals.py` | grupurile și permisiunea `vizualizeaza_oferta` (Lab 8) |
| `magazin_muzica/sitemaps.py` | sitemap-ul (Lab 9) |
| `magazin_muzica/tasks.py` + `ruleaza_taskuri.py` | taskurile programate și programarea lor (Lab 9) |

## Lab 5 Task 1 – Unde sunt folosite mesajele (framework-ul `messages`)

| Tip | Locuri | Justificare |
|---|---|---|
| debug | listarea produselor (numărul de rezultate); pagina produsului (vizualizarea a fost salvată) | informații tehnice utile la dezvoltare (`MESSAGE_LEVEL = DEBUG`) |
| info | filtrare fără rezultate; e-mail deja confirmat; delogare; „nu ai modificat nimic” la actualizarea datelor | informări neutre, fără acțiune necesară |
| success | mesaj de contact trimis; cont creat; e-mail confirmat / retrimis; login; produs adăugat; parolă schimbată; date actualizate; promoție trimisă; cont deblocat | confirmarea unei acțiuni reușite |
| warning | schimbarea paginării; notificarea de profil incomplet; e-mail neconfirmat la login; mesaj de contact urgent; cont suspendat | acțiunea a mers, dar utilizatorul trebuie să știe ceva |
| error | categorie manipulată în filtre; formular de contact / înregistrare invalid; mesaj de contact nesalvat; username sau parolă greșită; câmpuri opționale necompletate (Lab 9); link de deblocare invalid; promoție netrimisă | operația a eșuat sau lipsesc date |

Fiecare tip are stil propriu în `static/css/nav.css`.

## Lab 5 Task 3 – Codul cererii (algoritm propriu)

Format `LLL-CCCCCC-KK`: 3 litere mari, 6 cifre aleatoare, iar KK = (suma codurilor ASCII ale literelor × 7 + suma cifrelor) mod 97, scris pe 2 cifre. Serverul recalculează KK la primire (`utils.cod_cerere_valid`).

## Lab 5 Task 4 – ModelForm pentru produse (`ProdusForm`)

- **Inputuri pentru coloane din tabel:** nume, descriere, categorie, brand, furnizor, stoc, nivel_recomandat, material_principal, greutate_kg, acustic, garantie_luni, taguri, imagine.
- **Coloane fără input:** `pret` (se calculează), `slug` (generat din nume), `data_adaugare` (automat), `servicii_aditionale`.
- **Inputuri adiționale:** `pret_achizitie` și `procent_adaos` → `pret = pret_achizitie × (1 + procent_adaos/100)`.
- **Validare pe tot formularul:** `pret_achizitie`, `procent_adaos`, `nivel_recomandat` (un instrument pentru începători nu poate costa peste 5000 RON).
- **Câmp cu 2 validatori externi:** `nume` → `valideaza_incepe_cu_majuscula`, apoi `valideaza_caractere_produs` (primul e folosit și pentru `material_principal`).
- **Validări proprii pe câmp:** `clean_nume`, `clean_stoc`, `clean_pret_achizitie`, `clean_procent_adaos`.

## Lab 7 Task 3 – try/except cu e-mail către administratori

Zona aleasă: **salvarea pe disc a mesajului de contact** (`views.contact`). Dacă scrierea fișierului JSON eșuează (disc plin, permisiuni, folder șters), mesajul clientului se pierde definitiv. Poate fi o reclamație sau o cerere cu termen, deci administratorii trebuie anunțați imediat ca să repare problema și să contacteze clientul (adresa lui e inclusă în e-mail).

## Lab 7 Task 4 – Logging (cel puțin 2 locuri pentru fiecare nivel)

- **DEBUG:** fiecare accesare (middleware), listarea produselor.
- **INFO:** produs adăugat, utilizator nou, login, delogare, rularea taskurilor programate.
- **WARNING:** logare eșuată, acces interzis (403), utilizator blocat/deblocat în admin, utilizator șters de task.
- **ERROR:** categorie manipulată în filtre, e-mail care nu a putut fi trimis, promoție netrimisă, task programat eșuat.
- **CRITICAL:** cont suspendat, înregistrare cu username-ul „admin”, mesaj de contact nesalvat, e-mail către administratori netrimis.

## Lab 6 – Capitolul „Utilizatori” (entitățile noi)

- **Utilizator** (extinde `AbstractUser`): telefon, tara, judet, oras, strada; cod, email_confirmat, cod_generat_la (Lab 7); suspendat_pana_la, cod_deblocare (Lab 7); blocat, data_blocarii (Lab 8); notificare_profil, data_ultimei_notificari (Lab 9).
- **Profil** (one-to-one cu Utilizator, toate opționale): data_nasterii, instrument_preferat, nivel_experienta, despre_mine.
- **Comanda**: utilizator (FK), data_inregistrare, livrare_curier (bool), status (plasată / în procesare / expediată / livrată / anulată), adresa_livrare. Relația many-to-many cu Produs trece prin **ProdusComanda** (cantitate, pret_unitar – prețul de la momentul comenzii).
- **Angajat** (one-to-one cu Utilizator): departament (FK), functie, data_angajare, salariu. **Departament** are câmpul `sef` → Angajat (poate fi null).
- **Review** (utilizator, produs, rating 1–5, comentariu, data), **ListaFavorite** (utilizator, nume, produse M2M, data_creare), **Voucher** (cod, procent_reducere, data_expirare, folosit, utilizator).
- Lab 7: **Vizualizare** (utilizator, produs, data), **Promotie** (nume, subiect, mesaj, data_creare, data_expirare, procent_reducere, cod_promotional, categorii M2M), **IncercareLogare** (username, ip, data – logările eșuate sunt în BD ca să nu se piardă la repornirea serverului).
- Lab 9: **Accesare** – vezi mai jos.

## Lab 8 – Grupuri (create automat la `migrate`, în `signals.py`)

- `Administratori_produse` – toate permisiunile pe Produs
- `Administratori_site` – toate permisiunile; doar membrii lui văd /info și /log
- `Moderatori` – view/change utilizator; în admin pot edita doar numele, prenumele, e-mailul și câmpul blocat

Permisiunea `vizualizeaza_oferta` e creată prin program (`Permission.objects.get_or_create` cu `ContentType`), tot în `signals.py`.
Utilizatorii puși în aceste grupuri trebuie să aibă bifat „Staff status” ca să poată intra în admin.

---

## Lab 9 Task 1 – Sitemap (`/sitemap.xml`)

- `ProdusSitemap` (clasă `Sitemap`, cu `lastmod` = data adăugării) → paginile `/produs/<id>/`
- `PaginiStaticeSitemap` → paginile care nu depind de login: index, despre, istoric, produse, contact, coș virtual
- **GenericSitemap** pentru `Categorie` (`/categorii/<nume>/`), `Brand` (`/brand/<id>/`) și `MagazinFizic` (`/magazin/<id>/`) – pentru branduri și magazine au fost create pagini proprii.

## Lab 9 Task 2 – Taskuri programate

Programarea e în `ruleaza_taskuri.py` (pornește automat cu serverul, din `apps.py`), iar funcțiile în `magazin_muzica/tasks.py`. Toate variabilele sunt în `settings.py`.

| Task | Când | Variabile |
|---|---|---|
| ștergerea conturilor neconfirmate (cu mesaj în logger pentru fiecare utilizator șters) | la fiecare K minute | `K_MINUTE_STERGERE = 2`, `T_MINUTE_NECONFIRMAT = 1440` |
| newsletter | în ziua Z la ora O | `ZI_NEWSLETTER = 'tuesday'`, `ORA_NEWSLETTER = '10:00'`, `X_MINUTE_NEWSLETTER = 30` |
| curățarea logărilor eșuate (task propriu 1) | la fiecare M minute | `M_MINUTE_CURATARE_LOGARI = 10` |
| raport de stoc către administratori (task propriu 2) | în ziua Z2 la ora O2 | `ZI_RAPORT_STOC = 'friday'`, `ORA_RAPORT_STOC = '18:00'` |
| arhivarea accesărilor (Task 3) | în ultima zi a lunii, la fiecare K luni | `K_LUNI_ARHIVARE = 1`, `ORA_ARHIVARE = '23:00'`, `V_ZILE_ARHIVARE = 30`, `D_MAX_ARHIVA_KB = 100` |
| notificare de profil incomplet (Task 4) | zilnic | `ORA_NOTIFICARE_PROFIL = '09:00'`, `NZL_ZILE = 3` |

**Conținutul newsletter-ului** (diferit pentru fiecare utilizator și de la o săptămână la alta):
- 3 recomandări alese aleator din categoriile în care utilizatorul a vizualizat produse (tabelul Vizualizare); dacă nu a vizualizat nimic, din tot catalogul;
- ultimele 3 instrumente adăugate în magazin;
- un sfat de întreținere a instrumentelor, ales aleator dintr-o listă.

De ce e relevant: recomandările personalizate îl readuc pe client la produsele care chiar îl interesează, noutățile îl țin la curent cu catalogul, iar sfaturile de întreținere sunt utile oricărui muzician și se leagă de serviciile de lutierie ale magazinului.

**Task propriu 1 – curățarea logărilor eșuate (la fiecare M minute).** Lab 7 cere să nu păstrăm logările eșuate care nu mai sunt relevante, dar ele se ștergeau doar când același utilizator încerca din nou să se logheze. Taskul șterge toate încercările mai vechi de MIN minute (tabelul nu crește la nesfârșit, de exemplu la atacuri cu multe username-uri inventate) și ridică suspendările expirate, astfel încât linkurile vechi de deblocare devin invalide chiar dacă utilizatorul nu mai revine pe site.

**Task propriu 2 – raport de stoc (vineri la 18:00).** Administratorii primesc pe e-mail (`mail_admins`) lista produselor cu stoc sub `STOC_MIN`, ca să poată comanda la furnizori înainte de weekend, când magazinul vinde cel mai mult. Altfel ar trebui să verifice manual stocul în admin.

## Lab 9 Task 3 – Modelul Accesare și arhivarea

**În diagrama a doua (cu utilizatorii):** entitatea **Accesare** (id, ip_client, url, parametri – JSON, data) cu relație **many-to-one cu Utilizator** (o accesare aparține cel mult unui utilizator – null pentru vizitatorii anonimi; un utilizator are multe accesări). Accesările sunt salvate de middleware pentru fiecare pagină din aplicație.

**Extinderea lui `schedule`:** pe lângă `month` și `on()` din curs, au fost adăugate proprietățile `ultima_zi` și `penultima_zi`. Ele memorează ziua ca număr negativ (-1, -2), iar `schedule_next_run_custom` o transformă în ziua reală a lunii cu `calendar.monthrange` (28, 29, 30 sau 31 de zile). Numărul din `every(K)` este intervalul în luni:

```python
schedule.every().ultima_zi.at("23:00").do(task)        # în fiecare lună, în ultima zi
schedule.every(3).penultima_zi.at("08:00").do(task)    # la fiecare 3 luni, în penultima zi
```

**Convenția de denumire a arhivelor** (folderul `arhive_accesari/`):
- arhivele se numesc `accesari_001.zip`, `accesari_002.zip`, `accesari_003.zip` … (numărul crește, pe 3 cifre);
- la fiecare rulare se adaugă în **ultima** arhivă un fișier `accesari_AAAA-LL-ZZ_HH-MM-SS.json` (data și ora arhivării) cu toate accesările mai vechi de V zile, care apoi sunt șterse din tabel;
- dacă ultima arhivă a depășit D KB, la rularea următoare se creează arhiva cu numărul următor.

## Lab 9 Task 4 – Actualizarea datelor și notificarea de profil incomplet

Modificări în clasele existente:
- **Utilizator** – două câmpuri noi: `notificare_profil` (bool, implicit False) și `data_ultimei_notificari` (datetime, poate fi null).
- **Middleware-ul** (`AccesareMiddleware`) – dacă utilizatorul logat are `notificare_profil = True`, adaugă un mesaj `warning` și pune câmpul înapoi pe False, deci mesajul apare doar la prima pagină vizitată după rularea taskului.
- **Pagina de profil** – are linkul „Actualizează date”.
- **View-ul `editeaza_profil`** – formularele sunt pre-populate (`instance=`); dacă nu s-a schimbat nimic (`has_changed()`) se afișează un mesaj `info`; la GET se afișează un singur mesaj `error` (roșu) cu lista `<ul>` a câmpurilor opționale din Profil care sunt goale.

Câmpurile „importante” (`CAMPURI_PROFIL_IMPORTANTE` din settings): **data nașterii** și **instrumentul preferat**, pentru că pe baza lor se fac recomandările de produse. Taskul zilnic verifică toți utilizatorii; dacă unul are câmpurile goale și au trecut NZL zile de la ultima notificare (sau de la înregistrare), îi setează notificarea și actualizează data ultimei notificări.

## Demonstrație la prezentare (rularea manuală a unui task)

```bash
python manage.py shell -c "from magazin_muzica import tasks; tasks.notifica_profil_incomplet()"
python manage.py shell -c "from magazin_muzica import tasks; tasks.newsletter()"
python manage.py shell -c "from magazin_muzica import tasks; tasks.arhiveaza_accesari()"
```
