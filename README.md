<p align="center">
  <img src="custom_components/posti_jakopaivat/brand/icon@2x.png" alt="Postin jakopäivät" width="128">
</p>

<h1 align="center">Postin jakopäivät</h1>

<p align="center">
📬 Home Assistant -integraatio: näet postinumerosi perusteella, minä päivinä posti jaetaan seuraavan noin kahden viikon aikana.<br>
<em>Upcoming Posti mail delivery days for a Finnish postal code.</em>
</p>

<p align="center">
  <a href="https://github.com/PilcQ/ha-posti-jakopaivat/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/PilcQ/ha-posti-jakopaivat/validate.yml?branch=main&label=Validate&logo=github" alt="Validate"></a>
  <a href="https://github.com/PilcQ/ha-posti-jakopaivat/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/PilcQ/ha-posti-jakopaivat/tests.yml?branch=main&label=Tests&logo=pytest" alt="Tests"></a>
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=PilcQ&repository=ha-posti-jakopaivat&category=integration"><img src="https://img.shields.io/badge/Marketplace-Default-41BDF5.svg?logo=home-assistant" alt="Marketplace"></a>
  <a href="https://github.com/PilcQ/ha-posti-jakopaivat/releases"><img src="https://img.shields.io/github/v/release/PilcQ/ha-posti-jakopaivat?include_prereleases&label=release" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/PilcQ/ha-posti-jakopaivat" alt="License"></a>
  <a href="https://www.home-assistant.io/"><img src="https://img.shields.io/badge/Home%20Assistant-2025.2%2B-41BDF5?logo=home-assistant" alt="Home Assistant"></a>
  <a href="https://analytics.home-assistant.io/custom_integrations.json"><img src="https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&label=installations&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=$.posti_jakopaivat.total" alt="Installations"></a>
  <a href="https://github.com/PilcQ/ha-posti-jakopaivat/commits/main"><img src="https://img.shields.io/github/last-commit/PilcQ/ha-posti-jakopaivat" alt="Last commit"></a>
  <a href="https://github.com/PilcQ/ha-posti-jakopaivat/issues"><img src="https://img.shields.io/github/issues/PilcQ/ha-posti-jakopaivat" alt="Issues"></a>
  <a href="https://github.com/PilcQ/ha-posti-jakopaivat/stargazers"><img src="https://img.shields.io/github/stars/PilcQ/ha-posti-jakopaivat?style=flat" alt="Stars"></a>
  <a href="https://www.buymeacoffee.com/pilcq"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-pilcq-FFDD00?logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>
</p>

> [!NOTE]
> Tämä on epävirallinen harrasteprojekti. Posti ei ole tehnyt, hyväksynyt eikä tue integraatiota. Jakopäivien ja pakettien tiedot tulevat kuitenkin Postin tekemästä rajapinnasta. Kiitos siitä Postille!

> 🌐 **Esittely kuvien kanssa:** [mitä integraatio tekee ja miten saat sen käyttöön](https://www.kulppalabs.fi/home-assistant/postin-jakopaivat/) (Kulppa Labs)

## Mitä integraatio tekee

<p align="center"><img src="docs/images/card-calendar.png" alt="Postin jakopäivät -kortti kalenterinäkymässä" width="400"></p>

- Hakee jakopäivät yhdelle tai useammalle postinumerolle
- Näyttää seuraavan jakopäivän ja sen, montako päivää siihen on
- Kertoo, jaetaanko posti tänään tai huomenna
- Lisää jakopäivät Home Assistantin kalenteriin
- Sisältää oman kojelautakortin, joka asentuu integraation mukana
- Sisältää automaatiopohjan jakopäivän muistutukselle
- Seuraa halutessasi Postin paketteja seurantakoodilla

## Asennus

### Marketplace (suositeltu)

[![Avaa Home Assistantissa](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=PilcQ&repository=ha-posti-jakopaivat&category=integration)

1. Avaa **Asetukset → Marketplace**.
2. Hae nimellä **Postin jakopäivät**. Integraatio on oletusluettelossa, joten omaa repositoriota ei tarvitse lisätä.
3. Asenna **Postin jakopäivät** ja käynnistä Home Assistant uudelleen.

**Jos haku ei löydä integraatiota**, lisää se omana repona: **Asetukset → Marketplace → ⋮ → Omat repositoriot** (*Custom repositories*), osoite `https://github.com/PilcQ/ha-posti-jakopaivat` ja tyyppi Integraatio. Asenna se sitten samalla tavalla.

### Käsin

1. Lataa `posti_jakopaivat.zip` [uusimmasta julkaisusta](https://github.com/PilcQ/ha-posti-jakopaivat/releases/latest).
2. Pura se kansioon `config/custom_components/posti_jakopaivat`.
3. Käynnistä Home Assistant uudelleen.

## Käyttöönotto

[![Lisää integraatio](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=posti_jakopaivat)

**Asetukset → Laitteet ja palvelut → Lisää integraatio → Postin jakopäivät**

| Kenttä | Pakollinen | Selitys |
|---|---|---|
| Postinumero | Kyllä | Viisinumeroinen postinumero, esimerkiksi `00100`. Se tarkistetaan heti Postin palvelusta. |

Lisää integraatio uudelleen, jos haluat seurata useaa postinumeroa. Postinumeron voi vaihtaa myöhemmin valikosta (⋮) → **Määritä uudelleen**. Entiteettien tunnukset pysyvät silloin samoina.

## Pakettien seuranta (valinnainen)

<img src="docs/images/card-parcels.png" alt="Kortti, jonka yläosassa on kolme seurattavaa pakettia" width="400">

Pakettien seuranta on oletuksena pois päältä. Se on vielä kokeellinen: Posti ei dokumentoi pakettien tiloja, joten jokin tila voi näkyä kortissa vain Postin omana tekstinä. [Kerro](https://github.com/PilcQ/ha-posti-jakopaivat/issues), jos tila näyttää väärältä.

1. Avaa **Asetukset → Laitteet ja palvelut → Postin jakopäivät** ja valitse **Asetukset** (⚙️).
2. Laita päälle **Seuraa paketteja**.
3. Paina kortin oikeassa yläkulmassa olevaa pakettikuvaketta, kirjoita seurantakoodi ja paina **Seuraa**. Voit antaa paketille myös nimen.

Paketteja voi olla enintään 20. Ne näkyvät kortin yläosassa, noudettavat ensimmäisenä. Paketin rivi avaa Postin seurantasivun. Rasti lopettaa seurannan, kun painat sitä kahdesti.

Tilat päivittyvät puolen tunnin välein. Toimitettu tai palautettu paketti poistuu listalta itsestään viikon kuluttua. Jos otat seurannan käyttöön, ota se käyttöön vain yhdelle postinumerolle, koska paketit eivät riipu postinumerosta.

Paketteja voi lisätä ja poistaa myös automaatiossa:

```yaml
action: posti_jakopaivat.track_parcel     # poisto: posti_jakopaivat.untrack_parcel
target:
  entity_id: sensor.posti_11710_paketit
data:
  tracking_code: JJFI00000000000000001
  name: Kengät
```

Seurantakoodit tallennetaan Home Assistantiin, ja ne näkyvät kaikille, jotka näkevät kortin. Integraatio ei hae noutokoodeja eikä vastaanottajan tietoja.

## Entiteetit

Tunnukset ovat esimerkkejä postinumerolla 11710. Ne riippuvat Home Assistantin kielestä.

| Entiteetti | Tila |
|---|---|
| `sensor.posti_11710_seuraava_jakopaiva` | Seuraava jakopäivä. Tämä päivä lasketaan mukaan. Attribuutti `delivery_dates` sisältää kaikki tiedossa olevat jakopäivät. |
| `sensor.posti_11710_paivia_seuraavaan_jakoon` | Päivien määrä, `0` = tänään |
| `binary_sensor.posti_11710_posti_jaetaan_tanaan` | `on` jakopäivänä |
| `binary_sensor.posti_11710_posti_jaetaan_huomenna` | `on` jakopäivää edeltävänä päivänä |
| `calendar.posti_11710_jakopaivat` | Koko päivän tapahtuma jokaisena jakopäivänä |
| `sensor.posti_11710_paketit` | Matkalla ja noudettavana olevien pakettien määrä. Attribuutissa `parcels` ovat pakettien tiedot. Vain, jos pakettien seuranta on päällä. |

Jos Postin palvelu ei vastaa, jakopäivien entiteetit käyttävät viimeksi haettuja päiviä niin kauan kuin niitä riittää. Sen jälkeen tila on `ei saatavilla`. Jos Posti ei ilmoita jakopäiviä, tila on `tuntematon`.

## Kojelautakortti

Kortti asentuu integraation mukana, eikä sitä tarvitse lisätä resursseihin. Valitse kojelaudalla **Lisää kortti → Postin jakopäivät** tai käytä YAML:ia:

```yaml
type: custom:postin-jakopaivat-card
view: calendar
```

| `view: calendar` | `view: list` |
|---|---|
| <img src="docs/images/card-calendar.png" alt="Kalenterinäkymä" width="360"> | <img src="docs/images/card-list.png" alt="Listanäkymä" width="360"> |

| Asetus | Oletus | Selitys |
|---|---|---|
| `view` | `calendar` | `calendar` = seuraava jakopäivä ja kalenteri, `list` = päivät listana, `both` = molemmat |
| `entity` | löydetään itse | Seuraavan jakopäivän sensori. Valitse se, jos käytössä on useita postinumeroita. |
| `title` | Postin jakopäivät | Otsikko. Tyhjä `""` piilottaa sen. |
| `max_days` | kaikki | Montako päivää listassa näytetään enintään |
| `date_format` | `profile` | Päivämäärän muoto: `profile` = Home Assistant -profiilin mukaan, `D.M.YYYY` = 4.1.2027, `DD.MM.YYYY` = 04.01.2027, `DD/MM/YYYY` = 04/01/2027 tai `YYYY-MM-DD` = 2027-01-04 |
| `show_weekday` | `true` | Näyttää viikonpäivän päivämäärän yhteydessä. Kalenterin sarakkeiden otsikot näkyvät aina. |
| `parcels` | `true` | Näyttää paketit, jos pakettien seuranta on päällä integraation asetuksissa |
| `show_delivered` | `true` | Näyttää myös toimitetut paketit |

Kaikki asetukset löytyvät myös kortin muokkausnäkymästä. Kortti on suomeksi, ruotsiksi tai englanniksi. Päivämäärän muoto ja viikon ensimmäinen päivä tulevat Home Assistant -profiilistasi. Jos käytät Home Assistantia englanniksi mutta haluat päivät muodossa 23.12.2026, valitse kortin asetuksista **Päivämäärän muoto** (Date format).

## Lista Markdown-kortilla

Jos haluat tavallisen listan ilman omaa korttia, lisää kojelaudalle **Markdown**-kortti. Vaihda ensimmäiselle riville oman sensorisi tunnus.

<img src="docs/images/markdown.png" alt="Jakopäivät Markdown-kortissa" width="400">

```yaml
type: markdown
title: 📬 Postinjakopäivät
content: |
  {%- set paivat = state_attr('sensor.posti_11710_seuraava_jakopaiva', 'delivery_dates') or [] -%}
  {%- set viikonpaivat = ['Maanantai', 'Tiistai', 'Keskiviikko', 'Torstai', 'Perjantai', 'Lauantai', 'Sunnuntai'] -%}
  {%- for paiva in paivat if paiva >= now().date().isoformat() %}
  {{ as_datetime(paiva).strftime('%d.%m.%Y') }} - {{ viikonpaivat[as_datetime(paiva).weekday()] }}
  {%- else %}
  Jakopäiviä ei ole tiedossa.
  {%- endfor %}
```

### Ilman integraatiota

Saman listan saa myös pelkällä YAML:lla. Tällöin et saa kalenteria, binäärisensoreita, omaa korttia etkä automaatiopohjaa.

1. Lisää `configuration.yaml`-tiedostoon alla oleva sensori ja vaihda osoitteen loppuun oma postinumerosi.
2. Käynnistä Home Assistant uudelleen.
3. Lisää kojelaudalle yllä oleva Markdown-kortti, mutta vaihda sen ensimmäinen rivi tähän:
   `{%- set paivat = state_attr('sensor.postin_jakeluaikataulu', 'deliveryDates') or [] -%}`

```yaml
rest:
  - resource: "https://www.posti.fi/maildelivery-api-proxy/?q=11710"
    scan_interval: 21600
    sensor:
      - name: "Postin Jakeluaikataulu"
        unique_id: postin_jakeluaikataulu
        icon: mdi:mailbox
        # Ensimmäinen jakopäivä
        value_template: >
          {% if value_json and value_json[0].deliveryDates %}
            {{ value_json[0].deliveryDates[0] }}
          {% else %}
            Ei tiedossa
          {% endif %}
        # Kaikki jakopäivät attribuutiksi
        json_attributes_path: "$.[0]"
        json_attributes:
          - deliveryDates
```

## Automaatiot

### Muistutus jakopäivästä

[![Tuo blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-posti-jakopaivat%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fposti_jakopaivat%2Fdelivery_day_reminder.yaml)

[Automaatiopohja](blueprints/automation/posti_jakopaivat/delivery_day_reminder.yaml) lähettää puhelimeen ilmoituksen joko jakopäivänä tai edellisenä päivänä.

1. Tuo pohja yllä olevasta napista.
2. Valitse **Luo automaatio**.
3. Valitse sensori, muistutuksen päivä, kellonaika ja puhelin. Puhelimessa pitää olla Home Assistant -sovellus.

Sama YAML:na, jos haluat muokata sitä itse:

```yaml
automation:
  - alias: Postin jakopäivä huomenna
    triggers:
      - trigger: time
        at: "19:00:00"
    conditions:
      - condition: state
        entity_id: binary_sensor.posti_11710_posti_jaetaan_huomenna
        state: "on"
    actions:
      - action: notify.notify
        data:
          title: Posti
          message: Posti jaetaan huomenna.
```

## Tietolähde

Tiedot tulevat Postin [jakopäivähausta](https://posti.fi/deliverydays) ja [lähetysten seurannasta](https://www.posti.fi/seuranta). Integraatio käyttää samoja osoitteita kuin Postin omat sivut. Ne eivät ole dokumentoituja avoimia rajapintoja, joten Posti voi muuttaa niitä tai sulkea ne ilman ennakkoilmoitusta. Tiedot kuuluvat Postille.

Jakopäivät haetaan kuuden tunnin välein ja paketit puolen tunnin välein. Viimeksi haetut jakopäivät tallennetaan Home Assistantiin, joten ne näkyvät heti käynnistyksen jälkeen ja myös silloin, kun Posti ei vastaa. Postille lähetetään vain postinumero ja seurattavien pakettien koodit.

Joillakin alueilla Posti jakaa postimerkillä varustettuja kirjeitä myös muina päivinä. Postin rajapinta ei kerro näitä päiviä integraatiolle.

## Vianetsintä

| Ongelma | Mitä tehdä |
|---|---|
| "Posti ei ilmoita jakopäiviä tälle postinumerolle" | Tarkista numero [Postin haussa](https://posti.fi/deliverydays). Esimerkiksi Ahvenanmaan postinumeroille tietoja ei ole. |
| "Postin palveluun ei saatu yhteyttä" | Yritä hetken päästä uudelleen. |
| Paketilla lukee "Ei vielä seurantatietoja" | Posti ei löydä koodia. Tarkista koodi. Lähetystä ei ehkä ole vielä rekisteröity, tai se on lähetetty yli 2,5 kuukautta sitten. |
| Kortti ei näy | Päivitä selain tyhjentäen välimuisti (Ctrl+F5) tai käynnistä mobiilisovellus uudelleen. |

Virheilmoitukseen voi liittää diagnostiikan: valikko (⋮) → **Lataa diagnostiikka**. Postinumero ja seurantakoodit eivät ole siinä mukana.

## Poistaminen

1. Poista Postin jakopäivät -kortit kojelaudoilta.
2. **Asetukset → Laitteet ja palvelut → Postin jakopäivät**: valikko (⋮) → **Poista**.
3. Poista integraatio Marketplacesta. Jos asensit sen käsin, poista kansio `config/custom_components/posti_jakopaivat`.
4. Käynnistä Home Assistant uudelleen.

## In English

Shows the mail delivery days that Posti gives for a Finnish postal code, about two weeks ahead: the next delivery day, days until it, delivery today and tomorrow, and a calendar. A dashboard card (`custom:postin-jakopaivat-card`) and a reminder blueprint are included. Optional parcel tracking by tracking code can be turned on in the options; parcels are then added from the button in the corner of the card. Add it under **Settings → Devices & services → Add integration → Postin jakopäivät** and enter the postal code. This is an unofficial project, not affiliated with Posti. The data comes from an interface made by Posti, so thank you, Posti! The integration uses the undocumented addresses behind Posti's own delivery day and parcel searches, which may change without notice.

## Kehitys

```bash
pip install -r requirements_test.txt
pytest
```

## Tuki

Lisää integraatioita ja puhelinsovelluksia: [Kulppa Labs](https://www.kulppalabs.fi/home-assistant/).

Jos löydät virheen tai sinulla on idea, avaa [issue](https://github.com/PilcQ/ha-posti-jakopaivat/issues). Jos integraatio on sinulle hyödyllinen, voit tarjota kahvit:

<a href="https://www.buymeacoffee.com/pilcq"><img src="https://img.shields.io/badge/Buy%20me%20a%20coffee-pilcq-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>

## Lisenssi

Koodi: [MIT](LICENSE). Jakopäivien tiedot kuuluvat Postille.
